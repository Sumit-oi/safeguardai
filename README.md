# SafeGuard AI

Local Flask prototype with SQLite, simulated sensor readings, and a simple OpenCV PPE heuristic.

## Run locally

Use Python 3.11 or newer. From the project folder on macOS/Linux:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

On Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. For a fresh local database, demo login is `admin` / `admin123`. SQLite data and uploaded PPE images are stored under `data/`.

## Deploy on PythonAnywhere

Use a PythonAnywhere **Manual configuration** Flask web app. Do not upload `.venv/`, `__pycache__/`, or the local `data/` folder. The hosted database will be created automatically on first startup. PythonAnywhere's Flask guide recommends a virtualenv and WSGI file; `app.run()` is only for local use.

1. Upload the project source, including `app.py`, the other `.py` files, `requirements.txt`, and the `templates/` and `static/` folders, into `/home/YOURUSERNAME/SAFEGUARDAI/` (replace `YOURUSERNAME` with your PythonAnywhere username).
2. In a PythonAnywhere Bash console, create the environment and install dependencies. Use a Python version available in your account and choose the same version in the Web tab:

   ```sh
   cd ~/SAFEGUARDAI
   mkvirtualenv --python=/usr/bin/python3.13 safeguardai-venv
   pip install -r requirements.txt
   ```

3. In the **Web** tab, add a **Manual configuration** web app. Select Python 3.13 (or the version used above), then enter the virtualenv path:
   `/home/YOURUSERNAME/.virtualenvs/safeguardai-venv`
4. Open the WSGI configuration file linked near the top of the Web tab. Replace its Flask section with the following, editing the username and both secret values:

   ```python
   import os
   import sys

   project_home = "/home/YOURUSERNAME/SAFEGUARDAI"
   if project_home not in sys.path:
       sys.path.insert(0, project_home)

   # Generate strong random values in a Bash console with:
   # python -c 'import secrets; print(secrets.token_urlsafe(32))'
   os.environ["SECRET_KEY"] = "PASTE_A_LONG_RANDOM_SECRET_HERE"
   os.environ["SAFEGUARDAI_ADMIN_PASSWORD"] = "SET_A_DIFFERENT_STRONG_ADMIN_PASSWORD"

   from app import app as application
   ```

   Generate a random secret in a Bash console and paste it into the WSGI file. Set a different strong admin password before the first reload. The database seeds the `admin` account only when the users table is empty; if a database already exists, changing this setting will not change its existing password.
5. In the Web tab's **Static files** section, map URL `/static/` to `/home/YOURUSERNAME/SAFEGUARDAI/static`, then press **Reload**. The uploaded PPE images are stored outside the public static folder.
6. Open your PythonAnywhere site URL and sign in as `admin` with the password you set above.

If the site shows an error, check the error log link on the Web tab first. The PPE feature depends on OpenCV and NumPy being installable in the selected Python environment. This is a demo: sensor values are simulated and PPE checks use color heuristics, not a production detector.
