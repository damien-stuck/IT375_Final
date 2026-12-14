# IT375 Track B: Insecure Baseline (SecureNotes)

SecureNotes is a small Python (Flask) notes app with regular users and an admin.
**It is intentionally insecure.** It contains vulnerabilities from several categories we covered in Weeks 1 to 9.
Your Track B job is to find them, fix them, and document what you found and fixed in your report.

> Run this only on your own computer. Do not deploy it, expose it to the internet, or put real data in it.

## Run it

1. Install Python 3.10 or newer.
2. In this folder, run:
   ```
   pip install -r requirements.txt
   python app.py
   ```
3. Open http://127.0.0.1:5000

The database (`securenotes.db`) is created automatically on first run.

## Test accounts (made up)

| Username | Password   | Role  |
|----------|------------|-------|
| admin    | admin123   | admin |
| alice    | password1  | user  |

## What the app does

- Register and log in
- Add and view your own notes
- Search note titles
- Admin page listing all users

## What you must keep in your final version

Your hardened app still has to meet the Final Project minimum requirements: two user roles, a login flow with hashed and salted passwords, sensitive data protected at rest, at least two pages or endpoints that take user input, server-side input validation, and safe error handling.

## What to hand in

Follow the Final Project document (Modules > Final Week > Final Project). Put your fixed code in your own GitHub repository, and list every vulnerability you found, how you found it, and how you fixed it in your report. Run a SAST or DAST scan (Week 9) and include the results. Do not upload `securenotes.db` or any real secrets to GitHub.

You are not given a list of the vulnerabilities. Finding them is part of the assignment.

## Configuration

### Session Signing Key

A randomly generated session signing key is required before starting
the application.

**Linux (Bash):**
```bash
export SECURENOTES_SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
```

**Windows (PowerShell):**
```powershell
$env:SECURENOTES_SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"
```

Start the application from the same terminal:

```bash
python app.py
```

The environment variable must be configured for each new terminal
session. Generating a new key invalidates existing session cookies.

### Encryption Key

Generate an encryption key before starting the application for the
first time:

```bash
python -c "from cryptography.fernet import Fernet; open('securenotes.key', 'xb').write(Fernet.generate_key())"
```

On Linux, restrict access to the key file:

```bash
chmod 600 securenotes.key
```

On Windows, restrict access through the file's security permissions.

The encryption key must be retained between application restarts.
Deleting or replacing the key will prevent decryption of existing
encrypted notes.
