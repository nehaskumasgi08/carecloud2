from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, Response, session
import sqlite3, csv, io, os
from pathlib import Path
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "carecloud-demo-change-me")
DB_PATH = Path(os.environ.get("DATABASE_PATH", Path(__file__).with_name("carecloud.db")))

def connect():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS patients(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, age INTEGER NOT NULL,
          gender TEXT NOT NULL, phone TEXT DEFAULT '', email TEXT DEFAULT '',
          condition_note TEXT DEFAULT '', status TEXT DEFAULT 'Active', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS readings(
          id INTEGER PRIMARY KEY AUTOINCREMENT, patient_id INTEGER NOT NULL,
          heart_rate REAL NOT NULL, systolic REAL NOT NULL, diastolic REAL NOT NULL,
          temperature REAL NOT NULL, spo2 REAL NOT NULL, glucose REAL,
          notes TEXT DEFAULT '', recorded_at TEXT NOT NULL,
          FOREIGN KEY(patient_id) REFERENCES patients(id)
        );
        """)
        if c.execute("SELECT COUNT(*) FROM patients").fetchone()[0] == 0:
            now = datetime.now()
            people = [
              ("Aarav Sharma",32,"Male","9876543210","aarav@example.test","Routine wellness monitoring"),
              ("Priya Nair",45,"Female","9876501234","priya@example.test","Blood pressure monitoring"),
              ("Rahul Kumar",58,"Male","9876512345","rahul@example.test","General health follow-up"),
              ("Ananya Rao",27,"Female","9876523456","ananya@example.test","Post-checkup observation"),
              ("Kabir Mehta",66,"Male","9876534567","kabir@example.test","Cardiac wellness observation"),
            ]
            for person in people:
                cur = c.execute("""INSERT INTO patients(name,age,gender,phone,email,condition_note,created_at)
                VALUES(?,?,?,?,?,?,?)""", (*person, now.isoformat(timespec="minutes")))
                pid = cur.lastrowid
                for i in range(12):
                    t = now - timedelta(hours=(11-i)*2)
                    hr = [72,74,71,76,78,75,73,77,79,76,74,75][i]
                    sys = [118,119,117,120,121,119,118,122,120,119,118,120][i]
                    spo = [98,98,99,98,97,98,98,97,98,99,98,98][i]
                    if pid == 3 and i == 11: hr,sys,spo = 108,148,93
                    if pid == 5 and i == 11: hr,sys,spo = 104,142,94
                    c.execute("""INSERT INTO readings(patient_id,heart_rate,systolic,diastolic,temperature,spo2,glucose,notes,recorded_at)
                    VALUES(?,?,?,?,?,?,?,?,?)""",
                    (pid,hr,sys,78+i%4,36.6+(i%3)*0.1,spo,95+i%8,"Demo monitoring sample",t.isoformat(timespec="minutes")))

def flags(r):
    f=[]
    if r["heart_rate"] < 60 or r["heart_rate"] > 100: f.append("Heart rate")
    if r["systolic"] >= 140 or r["diastolic"] >= 90: f.append("Blood pressure")
    if r["temperature"] >= 38: f.append("Temperature")
    if r["spo2"] < 95: f.append("Oxygen saturation")
    return f

def latest_rows(c):
    return c.execute("""SELECT r.*,p.name patient_name,p.age,p.gender,p.status patient_status
    FROM readings r JOIN patients p ON p.id=r.patient_id
    WHERE r.id=(SELECT MAX(r2.id) FROM readings r2 WHERE r2.patient_id=r.patient_id)
    ORDER BY r.recorded_at DESC""").fetchall()

@app.context_processor
def common():
    return {"current_year": datetime.now().year}

@app.route("/")
def dashboard():
    with connect() as c:
        patients=c.execute("SELECT * FROM patients ORDER BY name").fetchall()
        latest=latest_rows(c)
        total_readings=c.execute("SELECT COUNT(*) FROM readings").fetchone()[0]
        alerts=[(r,flags(r)) for r in latest if flags(r)]
        activity=c.execute("""SELECT r.*,p.name patient_name FROM readings r JOIN patients p ON p.id=r.patient_id
        ORDER BY r.id DESC LIMIT 5""").fetchall()
    return render_template("dashboard.html",patients=patients,latest=latest,total=len(patients),
      total_readings=total_readings,alerts=alerts,activity=activity)

@app.route("/patients")
def patients():
    q=request.args.get("q","").strip()
    status=request.args.get("status","")
    with connect() as c:
        rows=c.execute("""SELECT p.*, (SELECT COUNT(*) FROM readings r WHERE r.patient_id=p.id) reading_count
        FROM patients p WHERE p.name LIKE ? AND (?='' OR p.status=?) ORDER BY p.name""",
        (f"%{q}%",status,status)).fetchall()
    return render_template("patients.html",patients=rows,q=q,status=status)

@app.route("/patients/add",methods=["POST"])
def add_patient():
    name=request.form.get("name","").strip()
    try: age=int(request.form.get("age","0"))
    except ValueError: age=0
    gender=request.form.get("gender","")
    if not name or not 1<=age<=120 or gender not in ("Female","Male","Other"):
        flash("Please enter valid patient information.","error")
        return redirect(url_for("patients"))
    with connect() as c:
        c.execute("""INSERT INTO patients(name,age,gender,phone,email,condition_note,created_at)
        VALUES(?,?,?,?,?,?,?)""",(name,age,gender,request.form.get("phone",""),request.form.get("email",""),
        request.form.get("condition_note",""),datetime.now().isoformat(timespec="minutes")))
    flash("Patient profile created successfully.","success")
    return redirect(url_for("patients"))

@app.route("/patients/<int:pid>")
def patient_detail(pid):
    with connect() as c:
        p=c.execute("SELECT * FROM patients WHERE id=?",(pid,)).fetchone()
        rows=c.execute("SELECT * FROM readings WHERE patient_id=? ORDER BY id DESC LIMIT 50",(pid,)).fetchall()
    if not p:
        flash("Patient not found.","error")
        return redirect(url_for("patients"))
    return render_template("patient_detail.html",patient=p,readings=rows,reading_flags=[(r,flags(r)) for r in rows])

@app.route("/patients/<int:pid>/reading",methods=["POST"])
def add_reading(pid):
    try:
        hr=float(request.form["heart_rate"]); sy=float(request.form["systolic"]); di=float(request.form["diastolic"])
        temp=float(request.form["temperature"]); spo=float(request.form["spo2"])
        glucose=float(request.form.get("glucose") or 0)
        if not (20<=hr<=250 and 50<=sy<=280 and 30<=di<=180 and 30<=temp<=45 and 50<=spo<=100 and (glucose==0 or 20<=glucose<=600)):
            raise ValueError()
    except (ValueError,KeyError):
        flash("Check the entered values and try again.","error")
        return redirect(url_for("patient_detail",pid=pid))
    with connect() as c:
        if not c.execute("SELECT id FROM patients WHERE id=?",(pid,)).fetchone():
            flash("Patient not found.","error"); return redirect(url_for("patients"))
        c.execute("""INSERT INTO readings(patient_id,heart_rate,systolic,diastolic,temperature,spo2,glucose,notes,recorded_at)
        VALUES(?,?,?,?,?,?,?,?,?)""",(pid,hr,sy,di,temp,spo,glucose or None,request.form.get("notes",""),datetime.now().isoformat(timespec="minutes")))
    flash("New health reading saved.","success")
    return redirect(url_for("patient_detail",pid=pid))

@app.route("/patients/<int:pid>/status",methods=["POST"])
def toggle_status(pid):
    with connect() as c:
        p=c.execute("SELECT status FROM patients WHERE id=?",(pid,)).fetchone()
        if p:
            new="Inactive" if p["status"]=="Active" else "Active"
            c.execute("UPDATE patients SET status=? WHERE id=?",(new,pid))
    flash("Patient status updated.","success")
    return redirect(url_for("patient_detail",pid=pid))

@app.route("/api/patients/<int:pid>/readings")
def api_readings(pid):
    with connect() as c:
        rows=c.execute("""SELECT recorded_at,heart_rate,systolic,diastolic,temperature,spo2,glucose
        FROM readings WHERE patient_id=? ORDER BY id DESC LIMIT 30""",(pid,)).fetchall()
    return jsonify([dict(x) for x in reversed(rows)])

@app.route("/export/patients.csv")
def export_csv():
    out=io.StringIO()
    w=csv.writer(out)
    w.writerow(["Patient ID","Name","Age","Gender","Phone","Email","Status"])
    with connect() as c:
        for p in c.execute("SELECT * FROM patients ORDER BY name"):
            w.writerow([p["id"],p["name"],p["age"],p["gender"],p["phone"],p["email"],p["status"]])
    return Response("\ufeff"+out.getvalue(),mimetype="text/csv",
      headers={"Content-Disposition":"attachment; filename=carecloud_patients.csv"})

@app.route("/health")
def health():
    return jsonify({"status":"ok","service":"CareCloud","timestamp":datetime.now().isoformat()})

@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        session["demo_user"]=request.form.get("role","Care coordinator")
        flash("Demo session started. No real authentication is enabled.","success")
        return redirect(url_for("dashboard"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Demo session ended.","success")
    return redirect(url_for("login"))

init_db()
if __name__=="__main__":
    app.run(host="127.0.0.1",port=int(os.environ.get("PORT",5001)),debug=True)
