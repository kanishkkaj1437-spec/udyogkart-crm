# Udyogkart CRM Starter

A local Streamlit CRM layered over the existing Udyogkart SQLite database.

## 1. Place the database
Copy your existing `udyogkart.db` into this folder, or point the app to it with `UDYOGKART_DB`.

Windows PowerShell:
```powershell
$env:UDYOGKART_DB="C:\path\to\udyogkart.db"
```

WSL/Linux:
```bash
export UDYOGKART_DB="/path/to/udyogkart.db"
```

## 2. Install
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# WSL/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## 3. Back up, then launch
Make a copy of the DB before first launch. The app runs the additive `migration.sql` automatically.

```bash
streamlit run app.py
```

## Notes
- Existing directory tables are not rewritten.
- The app supports company exploration, lead creation/status updates, tasks, activity logging and opportunities.
- This is a local MVP, not yet a hardened multi-user deployment. Add login/roles, backups, audit policy and PostgreSQL before exposing it publicly.
