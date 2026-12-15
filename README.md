# IT375 Track B: Insecure Baseline (SecureNotes)

SecureNotes is a small Python (Flask) notes app with regular users and an admin.

>**Warning** Run this only on your own computer. Do not deploy it, expose it to the internet, or put real data in it.

## Prerequisites

Python 3.10 or newer with `pip` and virtual environment support, a web browser, and Bash (Linux) or PowerShell (Windows). Run all commands from the project directory.

## Quick Start

The startup scripts create the virtual environment, install dependencies, configure keys as needed, and launch SecureNotes. Review the scripts before running them. No administrator privileges are required.

**Linux**

```bash
bash start.sh
```

**Windows**

```powershell
.\start.ps1
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). Press `Ctrl+C` to stop the application.

## Manual Setup

Use these instructions if you prefer not to run the startup scripts. On Windows, use a private directory within your user profile.

**Key generation:** If `securenotes.key` already exists, skip the encryption key generation command. If `securenotes.db` exists but the key is missing, restore the original key or delete the database to start fresh. Deleting the database removes all existing accounts and notes.

### Linux (Bash)

First-time setup:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
umask 077
.venv/bin/python -c "from cryptography.fernet import Fernet; open('securenotes.key', 'xb').write(Fernet.generate_key())"
```

First and subsequent launches:

```bash
umask 077
if [ -z "${SECURENOTES_SECRET_KEY:-}" ]; then
    export SECURENOTES_SECRET_KEY=$(.venv/bin/python -c "import secrets; print(secrets.token_hex(32))")
fi
.venv/bin/python app.py
```

### Windows (PowerShell)

First-time setup:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "from cryptography.fernet import Fernet; open('securenotes.key', 'xb').write(Fernet.generate_key())"
```

First and subsequent launches:

```powershell
if (-not $env:SECURENOTES_SECRET_KEY) {
    $env:SECURENOTES_SECRET_KEY = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
}
.\.venv\Scripts\python.exe app.py
```

When restarting from the same configured terminal, only the final Python command is needed. A new session signing key invalidates existing sessions but does not affect stored notes.

The database and demonstration accounts are created on first launch. Subsequent launches preserve existing data. Use a fresh database if upgrading from the insecure baseline.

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

## Security Notes

- Passwords are hashed using scrypt; note bodies are encrypted using Fernet.
- Note titles remain unencrypted to support search.
- The database, encryption key, and session signing key must not be committed to Git.
- HTTP, demonstration credentials, and console logging are intended for local testing only.
- See the security assessment report for remaining limitations and implementation details.

## Uninstallation

Stop SecureNotes with `Ctrl+C`, close terminals using the project directory, and delete the directory. This removes the application, virtual environment, database, and encryption key. Back up the database and its matching key beforehand if you wish to retain your notes.
