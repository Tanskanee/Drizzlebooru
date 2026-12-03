from flask import Flask, abort, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from flask_wtf import CSRFProtect
from werkzeug.utils import secure_filename
from pathlib import Path
from uuid import uuid4
import os
import argparse
from dotenv import load_dotenv
from core.models import db, Post, Tag, User
from core.services import (
    PermissionDeniedError,
    PostNotFoundError,
    get_tag_counts,
    replace_post_tags,
)

# Load SECRET_KEY from a local .env file (if present) into the environment
load_dotenv()

# Initialize the Flask application
app = Flask(__name__)

secret_key = os.environ.get("SECRET_KEY")
if not secret_key:
    raise RuntimeError("SECRET_KEY environment variable is not set. Please set it before running the application.") 
app.config['SECRET_KEY'] = secret_key
# Largest allowed upload. Videos are much bigger than images, so the default is 100 MB;
# override it with the MAX_UPLOAD_MB environment variable.
MAX_UPLOAD_MB = int(os.environ.get("MAX_UPLOAD_MB", "100"))
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get(
    "DATABASE_URL", "sqlite:///booru.db"
)

# Security hardening for the session cookie.
app.config["SESSION_COOKIE_SECURE"] = os.environ.get(
    "SESSION_COOKIE_SECURE", "true"
).strip().lower() in ("1", "true", "yes")
app.config["SESSION_COOKIE_SAMESITE"] = "Strict"

# CSRF protection for all form POSTs (requires {{ csrf_token() }} in templates).
csrf_protect = CSRFProtect(app)

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login' # Set the login view for unauthorized users

with app.app_context():
    db.create_all()  # Create the database tables if they don't exist

    # Admin bootstrap: the app requires an admin account.
    # If none does, create the 'admin' account with
    # ADMIN_INITIAL_PASSWORD as the password.
    if not User.query.filter_by(is_admin=True).first():
        admin_password = os.environ.get("ADMIN_INITIAL_PASSWORD")
        if not admin_password:
            raise RuntimeError(
                "No admin account exists and ADMIN_INITIAL_PASSWORD is not set. "
                "Set the variable and restart to create the initial admin."
            )
        admin = User(username="admin")
        admin.set_password(admin_password)
        admin.is_admin = True
        db.session.add(admin)
        db.session.commit()
        print("Created initial admin account 'admin'.")

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif', '.webp'}
VIDEO_EXTENSIONS = {'.mp4', '.webm'}  # formats every major browser can play
ALLOWED_EXTENSIONS = IMAGE_EXTENSIONS | VIDEO_EXTENSIONS
UPLOAD_FOLDER = Path(app.static_folder) / "uploads"


@app.template_global()
def is_video(filename):
    """Templates call is_video(post.image_url) to pick <video> or <img>."""
    return Path(filename).suffix.lower() in VIDEO_EXTENSIONS


@app.errorhandler(413)
def file_too_large(error):
    flash(f"File is too large! Maximum size is {MAX_UPLOAD_MB} MB.")
    return redirect(url_for("upload"))

# Define a route for the homepage
@app.route("/")
def home():
    search = request.args.get("search", "").strip()
    query = Post.query.order_by(Post.id.desc())

    if search:
        for term in search.replace(",", " ").split():
            query = query.filter(Post.tags.any(Tag.name.ilike(f"%{term}%")))

    posts = query.all()
    tag_counts = get_tag_counts(posts)

    return render_template(
        "index.html", user=current_user, posts=posts, tag_counts=tag_counts
    )

@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        uploaded_file = request.files.get("file")
        # Tags are separated by spaces and/or commas
        tags = request.form.get("tags", "").replace(",", " ").split()

        if not uploaded_file or not title:
            flash("Title and file are required!")
            return redirect(request.url)

        filename = secure_filename(uploaded_file.filename)
        file_ext = Path(filename).suffix.lower()

        if not filename or file_ext not in ALLOWED_EXTENSIONS:
            flash("Invalid file type! Allowed types are: " + ", ".join(sorted(ALLOWED_EXTENSIONS)))
            return redirect(request.url)

        unique_filename = f"{uuid4().hex}{file_ext}"
        upload_path = UPLOAD_FOLDER / unique_filename
        upload_path.parent.mkdir(parents=True, exist_ok=True)  # Ensure the upload directory exists
        uploaded_file.save(upload_path)

        post = Post(
            title=title,
            image_url=unique_filename,
            user_id=current_user.id
        )
        db.session.add(post)
        db.session.commit()

        for tag_name in tags:
            tag_name = tag_name.strip()
            if tag_name:
                tag = Tag.query.filter_by(name=tag_name).first()

                if not tag_name:
                    continue

                if len(tag_name) > 50:
                    flash(f"Tag '{tag_name}' is too long! Maximum length is 50 characters.")
                    continue

                if tag is None:
                    tag = Tag(name=tag_name)
                    db.session.add(tag)

                post.tags.append(tag)

        db.session.commit()
        return redirect(url_for("home"))

    return render_template("upload.html", user=current_user)

@app.route("/post/<int:post_id>")
def view_post(post_id):
    post = db.get_or_404(Post, post_id)
    return render_template(
        "post.html",
        post=post,
        user=current_user,
        tags=post.tags
    )

@app.route("/post/<int:post_id>/edit-tags", methods=["POST"])
@login_required
def edit_tags(post_id):
    try:
        skipped_tags = replace_post_tags(
            post_id,
            request.form.get("tags", ""),
            current_user.id,
            current_user.is_admin,
        )
    except PostNotFoundError:
        abort(404)
    except PermissionDeniedError:
        flash("Only the uploader or an admin can edit this post.")
        return redirect(url_for("view_post", post_id=post_id)), 403

    for tag_name in skipped_tags:
        flash(f"Tag '{tag_name}' is too long! Maximum length is 50 characters.")

    flash("Tags updated!")
    return redirect(url_for("view_post", post_id=post_id))

@app.route("/post/<int:post_id>/delete", methods=["POST"])
@login_required
def delete_post(post_id):
    post = db.get_or_404(Post, post_id)

    if post.user_id != current_user.id and not current_user.is_admin:
        flash("Only the uploader or an admin can delete this post.")
        return redirect(url_for("view_post", post_id=post.id)), 403

    # Remove the image file from disk
    image_path = UPLOAD_FOLDER / post.image_url
    if image_path.exists():
        image_path.unlink()

    db.session.delete(post)
    db.session.commit()
    return redirect(url_for("home"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            return "Username and password are required.", 400
        if len(username) < 3 or len(username) > 20:
            return "Username must be between 3 and 20 characters.", 400
        if len(password) < 6:
            return "Password must be at least 6 characters long.", 400
        
        if User.query.filter_by(username=username).first():
            return "Username already exists!"
        new_user = User(username=username)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            return "Username and password are required!", 400
        if len(username) < 3 or len(username) > 20:
            return "Username must be between 3 and 20 characters!", 400
        if len(password) < 6:
            return "Password must be at least 6 characters long!", 400
        
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("home"))
        else:
            return "Invalid username or password!"
    return render_template("login.html")

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return redirect(url_for("home"))

@app.route("/user-management", methods=["GET", "POST"])
@login_required
def user_management():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "change_password":
            current_password = request.form.get("current_password")
            new_password = request.form.get("new_password")
            confirm_password = request.form.get("confirm_password")

            if not current_password or not new_password or not confirm_password:
                return "All fields are required.", 400

            if new_password != confirm_password:
                return "New password and confirmation do not match.", 400

            if not current_user.check_password(current_password):
                return "Current password is incorrect.", 400

            current_user.set_password(new_password)
            db.session.commit()
            return redirect(url_for("user_management"))

        elif action == "change_username":
            new_username = request.form.get("new_username")

            if not new_username:
                return "Username is required.", 400

            if len(new_username) < 3 or len(new_username) > 20:
                return "Username must be between 3 and 20 characters.", 400

            if User.query.filter_by(username=new_username).first():
                return "Username already exists!", 400

            current_user.username = new_username
            db.session.commit()
            return redirect(url_for("user_management"))

        elif action == "delete":
            password = request.form.get("current_password")

            if not password:
                return "Password is required.", 400

            if not current_user.check_password(password):
                return "Password is incorrect.", 400

            db.session.delete(current_user)
            db.session.commit()
            logout_user()
            return redirect(url_for("home"))

        # Handle user management actions here (e.g., delete user, change password)
        pass
    return render_template("userManagement.html", user=current_user)

# Run the app
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the Drizzlebooru Flask app.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=5000, help="Port to listen on (default: 5000)")
    args = parser.parse_args()
    app.run(host=args.host, port=args.port)
