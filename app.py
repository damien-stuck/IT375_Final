"""
IT375 Final Project - Track B: Hardened
SecureNotes
A Flask-based notes application supporting user registration,
authentication, private notes, search, and administrative access.

Security controls:
    - Salted scrypt password hashing
    - Role-based access control
    - Note ownership enforcement
    - Parameterized SQL queries
    - Server-side input validation
    - HTML output escaping
    - CSRF protection
    - Secure session configuration
    - Authenticated encryption of note contents
    - Data minimization
    - Safe error handling and security event logging

Run it only on your own computer (localhost). Never deploy it or put real data in it.
"""
import os
import re
import sqlite3
import logging

from flask import Flask, request, session, redirect, render_template_string, g, abort
from werkzeug.security import generate_password_hash, check_password_hash
from markupsafe import escape
from flask_wtf.csrf import CSRFProtect, generate_csrf, CSRFError
from cryptography.fernet import Fernet, InvalidToken

app = Flask(__name__)
app.logger.setLevel(logging.INFO)
# Suppress routine access logs to avoid logging potentially sensitive queries.
logging.getLogger("werkzeug").setLevel(logging.WARNING)
app.secret_key = os.environ["SECURENOTES_SECRET_KEY"]
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
csrf = CSRFProtect(app)
DB = "securenotes.db"
with open("securenotes.key", "rb") as key_file:
    cipher = Fernet(key_file.read())

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def encrypt_note(body):
    return cipher.encrypt(body.encode("utf-8")).decode("utf-8")

def decrypt_note(body):
    return cipher.decrypt(body.encode("utf-8")).decode("utf-8")

def init_db():
    db = sqlite3.connect(DB)
    db.executescript(
        """
        CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE, password TEXT,
                            role TEXT);
        CREATE TABLE notes (id INTEGER PRIMARY KEY, owner_id INTEGER, title TEXT, body TEXT);
        """
    )
    # Demonstration accounts for local testing use only.
    db.execute(
        "INSERT INTO users (username, password, role) VALUES (?,?,?)",
        ("admin", generate_password_hash("admin123", method="scrypt"),
         "admin")
    )
    db.execute(
        "INSERT INTO users (username, password, role) VALUES (?,?,?)",
        ("alice", generate_password_hash("password1", method="scrypt"),
         "user")
    )

    db.execute(
        "INSERT INTO notes (owner_id, title, body) VALUES (?,?,?)",
        (2, "Welcome", encrypt_note("My first note"))
    )
    db.execute(
        "INSERT INTO notes (owner_id, title, body) VALUES (?,?,?)",
        (1, "Admin only", encrypt_note("Backup code: 7731"))
    )
    db.commit()
    db.close()

# Retain the baseline HTML rendering.
# Dynamic content must be escaped before being passed to page().
PAGE = """
<!doctype html><title>SecureNotes</title>
<h1>SecureNotes</h1>
<div>{% if session.get('user') %}Logged in as {{ session['user'] }} |
<a href="/notes">My notes</a> | <a href="/search">Search</a> |
{% if session.get('role') == 'admin' %}
<a href="/admin">Admin</a> |
{% endif %}
<form action="/logout" method="post" style="display:inline;">
    <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
    <button>Logout</button>
</form>
{% else %}<a href="/login">Login</a> | <a href="/register">Register</a>{% endif %}</div><hr>
{{ body|safe }}
"""

def page(body):
    return render_template_string(PAGE, body=body)

def csrf_field():
    return f'<input type="hidden" name="csrf_token" value="{escape(generate_csrf())}">'

@app.errorhandler(CSRFError)
def handle_csrf_error(error):
    app.logger.warning("Request rejected: CSRF validation failed.")
    return "Invalid or expired request.", 400

@app.errorhandler(500)
def internal_server_error(error):
    return "An unexpected error occurred.", 500

@app.route("/")
def index():
    return page("<p>Welcome to SecureNotes.</p>")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        u = request.form.get("username", "").lower()
        if not re.fullmatch(r"[a-z0-9_-]{3,32}", u):
            return page("Invalid username."), 400

        p = request.form.get("password", "")
        if not 8 <= len(p) <= 128:
            return page("Password must contain between 8 and 128 characters."), 400

        role = "user"
        h = generate_password_hash(p, method="scrypt")
        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (username, password, role) VALUES (?,?,?)",
                (u, h, role)
            )
            db.commit()
        except sqlite3.IntegrityError:
            db.rollback()
            return page("Unable to register username."), 409

        return redirect("/login")
    return page('<form method="post">' + csrf_field() +
                'User <input name="username"> Password '
                '<input type="password" name="password"> '
                '<button>Register</button></form>')


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form.get("username", "").lower()
        if not re.fullmatch(r"[a-z0-9_-]{3,32}", u):
            app.logger.warning("Invalid username")
            return page("Invalid username or password."), 400
        p = request.form.get("password", "")
        if not 8 <= len(p) <= 128:
            app.logger.warning("Invalid password length")
            return page("Invalid username or password."), 400
        db = get_db()
        user = db.execute(
            "SELECT id, username, password, role FROM users WHERE username = ?", (u,)
        ).fetchone()

        if user and check_password_hash(user["password"], p):
            session.clear()
            session["user"] = user["username"]
            session["uid"] = user["id"]
            session["role"] = user["role"]
            app.logger.info("Successful login: user_id=%s", user["id"])
            return redirect("/notes")

        app.logger.warning("Failed login attempt: Invalid credentials")
        return page("Invalid username or password.")
    return page('<form method="post">' + csrf_field() +
                'User <input name="username"> Password '
                '<input type="password" name="password"> <button>Login</button></form>')


@app.route("/logout", methods=["POST"])
def logout():
    if "uid" in session:
        app.logger.info("Logout: user_id=%s", session["uid"])
    session.clear()
    return redirect("/")


@app.route("/notes", methods=["GET", "POST"])
def notes():
    if "uid" not in session:
        return redirect("/login")
    db = get_db()
    if request.method == "POST":
        title = request.form.get("title", "")
        body = request.form.get("body", "")
        if not title.strip() or len(title) > 100:
            return page("Invalid note title."), 400

        if not body.strip() or len(body) > 5000:
            return page("Invalid note body."), 400

        db.execute("INSERT INTO notes (owner_id, title, body) VALUES (?,?,?)",
                   (session["uid"], title, encrypt_note(body)))
        db.commit()
    rows = db.execute("SELECT id, title FROM notes WHERE owner_id = ?", (session["uid"],)).fetchall()
    items = "".join(f"<li><a href='/note/{r['id']}'>{escape(r['title'])}</a></li>" for r in rows)
    form = ('<form method="post">' + csrf_field() +
            'Title <input name="title"> Body <input name="body">'
            '<button>Add note</button></form>')
    return page(f"<h2>My notes</h2><ul>{items}</ul>{form}")


@app.route("/note/<int:note_id>")
def note(note_id):
    if "uid" not in session:
        return redirect("/login")
    r = get_db().execute("SELECT title, body FROM notes WHERE id = ? AND owner_id = ?", (note_id, session["uid"])).fetchone()
    if r is None:
        app.logger.warning("Note unavailable: user_id=%s", session["uid"])
        abort(404)

    try:
        body = decrypt_note(r["body"])
    except InvalidToken:
        app.logger.error("Note decryption failed: note_id=%s", note_id)
        abort(500)
    return page(f"<h2>{escape(r['title'])}</h2><p>{escape(body)}</p>")


@app.route("/search")
def search():
    if "uid" not in session:
        return redirect ("/login")
    # Search note titles only; note bodies remain encrypted at rest.
    q = request.args.get("q", "")
    if len(q) > 100:
        return page("Search query is too long."), 400
    results = ""
    if q:
        rows = get_db().execute(
            "SELECT title FROM notes WHERE owner_id = ? AND title LIKE ?",(session["uid"], f"%{q}%")).fetchall()
        results = "".join(f"<li>{escape(r['title'])}</li>" for r in rows)
        results = f"<p>Results for {escape(q)}:</p><ul>{results}</ul>"
    return page('<form>Search <input name="q"><button>Go</button></form>' + results)


@app.route("/admin")
def admin():
    if "uid" not in session:
        return redirect("/login")

    db = get_db()

    user = db.execute(
        "SELECT role FROM users WHERE id = ?", (session["uid"],)
    ).fetchone()

    if not user or user["role"] != "admin":
        app.logger.warning("Admin access denied: user_id=%s", session["uid"])
        abort(403)

    users = db.execute(
        "SELECT id, username, role FROM users"
    ).fetchall()

    rows = "".join(
        f"<tr><td>{u['id']}</td><td>{escape(u['username'])}</td>"
        f"<td>{escape(u['role'])}</td></tr>" for u in users
    )

    return page(f"<h2>Admin: all users</h2><table border=1>{rows}</table>")

if __name__ == "__main__":
    # Initialize the database only on first launch to preserve data.
    if not os.path.exists(DB):
        init_db()
    app.run(host="127.0.0.1", port=5000, debug=False)
