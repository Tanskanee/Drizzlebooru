# DrizzleBooru

DrizzleBooru is a lightweight image gallery and tagging application built with Flask. It allows users to register, sign in, upload posts, browse images, and filter posts by tags.

## Features

- User registration, login, and logout
- Image post uploads
- Post titles and comma-separated tags
- Tag-based gallery search
- Individual post pages
- SQLite database storage
- Password hashing with Werkzeug

## Technology

- Python
- Flask
- Flask-SQLAlchemy
- Flask-Login
- SQLite
- HTML and Jinja templates

## Getting Started

### 1. Clone the repository

```powershell
git clone https://github.com/<your-username>/Drizzlebooru.git
cd Drizzlebooru
```

### 2. Create and activate a virtual environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure the secret key

Generate a secret key:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Set the generated value for the current PowerShell session:

```powershell
$env:SECRET_KEY = "replace-with-your-generated-secret"
```

The application will not start without `SECRET_KEY`.

### 5. Start the application

```powershell
python app.py
```

The app is normally available at `http://127.0.0.1:5000`.

## Project Structure

```text
app.py                 Flask application and database models
instance/booru.db      SQLite database
static/uploads/        Uploaded image files
templates/             Jinja HTML templates
venv/                  Local Python virtual environment
```

