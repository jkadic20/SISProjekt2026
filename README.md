# SISProjekt2026
Hands-On API Security Testing

# Postavljanje okruženja
Potrebno je kreirati venv s naredbom

Windows
`py -3.13 -m venv .venv`

Linux/macOS
`python3.10 -m venv .venv`

# Pokretanje okruženja
Za PowerShell
`.venv\Scripts\Activate.ps1`

Za CMD
`.\.venv\Scripts\activate.bat`

Za Git Bash
`source .venv/Scripts/activate`

Linux/macOS
`source .venv/bin/activate`

# Preuzimanje biblioteka
Windows
`.\.venv\Scripts\python.exe -m pip install -r requirements.txt`

Linux/macOS
`python -m pip install -r requirements.txt`

# Seedanje baze
`python backend/database/seed.py`

# Pokretanje backend-a
`python backend/app.py`
