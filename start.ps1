$ErrorActionPreference = "Stop"

Push-Location $PSScriptRoot

$GeneratedSessionKey = $false

try {
    # Create the virtual environment if necessary.
    if (-not (Test-Path ".venv\Scripts\python.exe")) {
        python -m venv .venv

        if ($LASTEXITCODE -ne 0) {
            throw "Failed to create virtual environment."
        }
    }

    $Python = ".\.venv\Scripts\python.exe"

    # Install required dependencies.
    & $Python -m pip install -r requirements.txt

    if ($LASTEXITCODE -ne 0) {
        throw "Failed to install dependencies."
    }

    # Generate the persistent encryption key if necessary.
    if (-not (Test-Path "securenotes.key")) {
        if (Test-Path "securenotes.db") {
            throw "Database exists but encryption key is missing."
        }

        & $Python -c "from cryptography.fernet import Fernet; open('securenotes.key', 'xb').write(Fernet.generate_key())"

        if ($LASTEXITCODE -ne 0) {
            throw "Failed to generate encryption key."
        }

        Write-Host "Encryption key generated."
    }

    # Generate a session signing key if necessary.
    if (-not $env:SECURENOTES_SECRET_KEY) {
        $SessionKey = & $Python -c "import secrets; print(secrets.token_hex(32))"

        if ($LASTEXITCODE -ne 0) {
            throw "Failed to generate session signing key."
        }

        $env:SECURENOTES_SECRET_KEY = $SessionKey
        $GeneratedSessionKey = $true
    }

    # Start SecureNotes.
    Write-Host ""
    Write-Host "Starting SecureNotes at http://127.0.0.1:5000 (Ctrl+Click to open link)"
    Write-Host "Press Ctrl+C to stop the application."
    Write-Host ""

    & $Python app.py

    if ($LASTEXITCODE -ne 0) {
        throw "SecureNotes exited with an error."
    }
}
finally {
    if ($GeneratedSessionKey) {
        Remove-Item Env:SECURENOTES_SECRET_KEY
    }

    Pop-Location
}
