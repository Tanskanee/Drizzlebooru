from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from pathlib import Path
from uuid import uuid4
import os
import argparse
from dotenv import load_dotenv

# Load SECRET_KEY from a local .env file (if present) into the environment
load_dotenv()

# Initialize the Flask application
app = Flask(__name__)

secret_key = os.environ.get("SECRET_KEY")
if not secret_key:
    raise RuntimeError("SECRET_KEY environment variable is not set. Please set it before running the application.") 
app.config['SECRET_KEY'] = secret_key
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # Limit upload size to 16MB    
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///booru.db'

db = SQLAlchemy(app)
post_tags = db.Table('post_tags',
    db.Column('post_id', db.Integer, db.ForeignKey('post.id'), primary_key=True),
    db.Column('tag_id', db.Integer, db.ForeignKey('tag.id'), primary_key=True)
)
login_manager = LoginManager(app)
login_manager.login_view = 'login' # Set the login view for unauthorized users

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, nullable=False, default=False)
    posts = db.relationship('Post', backref='uploader', lazy=True)

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password, password)

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    image_url = db.Column(db.String(200), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

class Tag(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    posts = db.relationship('Post', secondary='post_tags', backref='tags')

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

ALLOWED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif', '.webp'}
UPLOAD_FOLDER = Path(app.static_folder) / "uploads"

# Define a route for the homepage
@app.route("/")
def home():
    search = request.args.get("search", "").strip()
    query = Post.query

    if search:
        query = query.filter(Post.tags.any(Tag.name.ilike(f"%{search}%")))

    posts = query.all()

    return render_template("index.html", user=current_user, posts=posts)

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
            flash("Invalid file type! Allowed types are: " + ", ".join(ALLOWED_EXTENSIONS))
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
    post = db.get_or_404(Post, post_id)

    if post.user_id != current_user.id and not current_user.is_admin:
        flash("Only the uploader or an admin can edit this post.")
        return redirect(url_for("view_post", post_id=post.id)), 403

    tags_input = request.form.get("tags", "")

    # Replace the post's tags with the new set
    post.tags.clear()

    for tag_name in tags_input.replace(",", " ").split():
        tag_name = tag_name.strip()
        if not tag_name:
            continue

        if len(tag_name) > 50:
            flash(f"Tag '{tag_name}' is too long! Maximum length is 50 characters.")
            continue

        tag = Tag.query.filter_by(name=tag_name).first()
        if tag is None:
            tag = Tag(name=tag_name)
            db.session.add(tag)

        post.tags.append(tag)

    db.session.commit()
    flash("Tags updated!")
    return redirect(url_for("view_post", post_id=post.id))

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
