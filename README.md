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
- Flask-WTF (CSRF protection)
- SQLite
- HTML and Jinja templates

## Security

See: SECURITY.md

## Getting Started

### Clone the repository

```bash
git clone https://github.com/<your-username>/Drizzlebooru.git
cd Drizzlebooru
```

### Container

The container will automatically generate the secret key on each invocation, so
you won't need to generate it yourself.

The app creates an `admin` user from the `ADMIN_INITIAL_PASSWORD` value in
`compose.yml` and refuses to start if it is missing. The sample value
(`change-me`) is there for convenience. Replace it with a password you will
remember.

`compose.yml` sets `SESSION_COOKIE_SECURE=false` because the container is served
over plain HTTP for development purposes. If you put TLS in front of the app
(e.g., reverse proxy), remove that line so the session cookie is only sent over
HTTPS.

#### Run the container

```bash
docker compose up
```

Replace "docker" with "podman" depending on which one you have installed or want
to use.

### Traditional

If you use Nix, you can skip venv creation and drop into a development shell
with the required dependencies with:

```bash
nix develop .
```

#### Create and activate a virtual environment

```bash
python -m venv venv

# Linux
source ./venv/bin/activate

# Windows (PowerShell)
.\venv\Scripts\Activate.ps1
```

#### Install dependencies

```bash
python -m pip install -r requirements.txt
```

#### Configure the secret key

The application will not start without `SECRET_KEY`.

Generate a secret key:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Set the generated value for the current session:

```bash
# Linux
SECRET_KEY="replace-with-your-generated-secret"

# Windows
$env:SECRET_KEY = "replace-with-your-generated-secret"
```

Or set it in the .env file:
```.env
SECRET_KEY="replace-with-your-generated-secret"
ADMIN_INITIAL_PASSWORD="change-me"
```

`ADMIN_INITIAL_PASSWORD` is mandatory: the app creates an `admin` user with that
password and fails to start if the variable is missing and no admin account
exists yet.

The database defaults to SQLite at `instance/booru.db`. You can optionally set
`DATABASE_URL` to a SQLAlchemy database URL; using a different database may
require installing its Python driver.

`SESSION_COOKIE_SECURE` (optional, default `true`) controls the `Secure` flag on
the session cookie. Leave it on when the app is served over HTTPS. set it to
`false` only for local development over plain HTTP (e.g., for development
purposes), otherwise the browser will not send the session cookie and you cannot
log in.

#### Start the application

```bash
python app.py
```

The app is normally available at `http://127.0.0.1:5000`.

## Project Structure

```text
app.py                 Flask application and routes
core/                  Application package
  models.py              SQLAlchemy database and models
  repository.py          Database queries
  services.py            Rules for post tag editing and tag counting
instance/booru.db      SQLite database
static/                Static files
  style.css            Site stylesheet
  uploads/             Uploaded image files
templates/             Jinja HTML templates
  base.html            Base layout template
  index.html           Gallery homepage
  login.html           Login form
  post.html            Individual post page
  register.html        Registration form
  upload.html          Upload form
  userManagement.html  Account settings
```
