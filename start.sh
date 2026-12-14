#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")"

# Create the virtual environment if necessary.
if [ ! -f .venv/bin/python ]; then
    python3 -m venv .venv
fi

PYTHON=".venv/bin/python"

# Install required dependencies.
"$PYTHON" -m pip install -r requirements.txt

# Restrict permissions on newly created application files.
umask 077

# Generate the persistent encryption key if necessary.
if [ ! -f securenotes.key ]; then
    if [ -e securenotes.db ]; then
        echo "Error: Database exists but encryption key is missing." >&2
        exit 1
    fi

    "$PYTHON" -c "from cryptography.fernet import Fernet; open('securenotes.key', 'xb').write(Fernet.generate_key())"
    echo "Encryption key generated."
fi

# Generate a session signing key if necessary.
if [ -z "${SECURENOTES_SECRET_KEY:-}" ]; then
    export SECURENOTES_SECRET_KEY=$("$PYTHON" -c "import secrets; print(secrets.token_hex(32))")
fi

# Start SecureNotes.
echo ""
echo "Starting SecureNotes at http://127.0.0.1:5000 (Ctrl+Click to open)"
echo "Press Ctrl+C to stop the application."
echo ""

exec "$PYTHON" app.py
