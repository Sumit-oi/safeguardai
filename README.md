# SafeGuard AI - Local Working Version

This version is configured for **SQLite**, so you do not need PostgreSQL, Render, or a separate database server.

## Requirements
- Python 3.11 (your current version is suitable)
- PowerShell or Command Prompt

## Run on Windows PowerShell

From this folder:

```powershell
python -m venv venv
.env\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open:

http://127.0.0.1:5000

## Demo login
- Username: `admin`
- Password: `admin123`

The SQLite database is created automatically at:
`data/safeguard.db`

## Main pages
- Login: `/login`
- Dashboard: `/dashboard`
- Workers: `/workers`
- Zones: `/zones`
- Alerts: `/alerts`
- PPE Check: `/ppe-check/<worker_id>`

The monitoring cycle simulates environmental sensor values and calculates a transparent safety risk score.

## PPE detection
The prototype uses OpenCV-based offline PPE color heuristics. It does not require training a model from scratch. For a production system, this module can later be replaced by a pre-trained PPE-specific detector.
