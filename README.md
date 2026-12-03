# CareCloud 2.0 – Cloud-Based Patient Health Monitoring

A polished Flask-based academic cloud computing project. Includes patient directory, demo role selection, patient health records, vital-sign charts, illustrative threshold flags, CSV export, health endpoint and Docker deployment files.

## Run on macOS (VS Code)
1. Extract the ZIP.
2. Open the `CareCloud_2` folder in VS Code.
3. Open Terminal → New Terminal.
4. Run:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   python3 app.py
   ```
5. Open http://127.0.0.1:5001

## Run on Windows
```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5001

## If port 5001 is busy
The app reads the `PORT` environment variable. On macOS:
```bash
PORT=5002 python3 app.py
```
Then open http://127.0.0.1:5002

## Demo flow
- Overview: dashboard metrics, chart, patient snapshot, attention list and recent activity.
- Patients: search/filter, add profiles, export patient CSV.
- Patient profile: view history, add vitals, see trend chart, toggle active/inactive status.
- Demo role: click the workspace user name or visit `/login`. Role selection is not real authentication.

## Cloud implementation
- Docker packages the application.
- Render can host the container as a PaaS deployment.
- `/health` is the service health-check endpoint.
- SQLite is used for local demonstration. For persistent cloud use, migrate to managed PostgreSQL and configure a database URL. Free container filesystems may be ephemeral.

## Important scope and safety
Use fictional sample data only. This is an academic prototype, not a medical device or a clinical decision-support system. Alert thresholds are illustrative and are not diagnostic. Do not enter real patient information. A production health platform requires secure authentication, authorization, encryption, audit logging, consent, backups, privacy/legal compliance, clinical validation and managed database infrastructure.
