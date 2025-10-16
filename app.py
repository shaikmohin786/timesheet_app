import os
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
import firebase_admin
from firebase_admin import credentials, db
import bcrypt
from dotenv import load_dotenv

# Load environment variables from .env if present
load_dotenv()

# Flask setup
app = Flask(__name__, static_folder='static', template_folder='templates')
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-key")

# Firebase setup
sa_path = os.environ.get("FIREBASE_SERVICE_ACCOUNT", "serviceAccountKey.json")
firebase_db_url = os.environ.get("FIREBASE_DB_URL", "https://timesheet-e811c-default-rtdb.firebaseio.com/")

cred = credentials.Certificate(sa_path)
firebase_admin.initialize_app(cred, {
    'databaseURL': firebase_db_url
})

employees_ref = db.reference("/employees")
timesheets_ref = db.reference("/timesheets")

# Admin password
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

# --- Helpers ---
def admin_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return wrapped

def employee_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not session.get("employee_id"):
            return redirect(url_for("employee_login"))
        return f(*args, **kwargs)
    return wrapped

# --- Routes ---
@app.route("/")
def index():
    return render_template("index.html")

# ---------- Admin routes ----------
@app.route("/admin/login", methods=["GET","POST"])
def admin_login():
    if request.method == "POST":
        pw = request.form.get("password", "").strip()
        if pw == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            flash("Admin logged in", "success")
            return redirect(url_for("admin_dashboard"))
        flash("Wrong admin password", "danger")
    return render_template("admin_login.html")

@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_logged_in", None)
    flash("Logged out", "info")
    return redirect(url_for("index"))

@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    return render_template("admin_dashboard.html")

@app.route("/admin/employees", methods=["GET"])
@admin_required
def admin_get_employees():
    employees = employees_ref.get() or {}
    return jsonify(employees)

@app.route("/admin/add_employee", methods=["POST"])
@admin_required
def admin_add_employee():
    emp_id = request.form.get("employee_id","").strip()
    name = request.form.get("name","").strip()
    email = request.form.get("email","").strip()
    password = request.form.get("password","changeme").strip()
    if not emp_id or not name:
        flash("Employee ID and Name required", "danger")
        return redirect(url_for("admin_dashboard"))
    pw_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    employees_ref.child(emp_id).set({
        "name": name,
        "email": email,
        "password_hash": pw_hash
    })
    flash(f"Employee {emp_id} added successfully", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/delete_employee/<emp_id>", methods=["POST"])
@admin_required
def admin_delete_employee(emp_id):
    employees_ref.child(emp_id).delete()
    timesheets_ref.child(emp_id).delete()
    flash(f"Employee {emp_id} deleted", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/timesheets_json")
@admin_required
def admin_timesheets_json():
    ts = timesheets_ref.get() or {}
    return jsonify(ts)

# ---------- Employee routes ----------
@app.route("/employee/login", methods=["GET","POST"])
def employee_login():
    if request.method == "POST":
        emp_id = request.form.get("employee_id","").strip()
        password = request.form.get("password","").strip()
        emp = employees_ref.child(emp_id).get()
        if not emp:
            flash("Employee ID not found", "danger")
            return redirect(url_for("employee_login"))
        pw_hash = emp.get("password_hash","")
        if not pw_hash or not bcrypt.checkpw(password.encode('utf-8'), pw_hash.encode('utf-8')):
            flash("Invalid credentials", "danger")
            return redirect(url_for("employee_login"))
        session["employee_id"] = emp_id
        session["employee_name"] = emp.get("name", "")
        flash("Logged in successfully", "success")
        return redirect(url_for("employee_dashboard", emp_id=emp_id))
    return render_template("employee_login.html")

@app.route("/employee/logout")
def employee_logout():
    session.pop("employee_id", None)
    session.pop("employee_name", None)
    flash("Logged out", "info")
    return redirect(url_for("index"))

@app.route("/employee/<emp_id>/dashboard")
@employee_required
def employee_dashboard(emp_id):
    emp = employees_ref.child(emp_id).get() or {}
    return render_template("employee_dashboard.html", emp_id=emp_id, emp_name=emp.get("name",""))

@app.route("/employee/<emp_id>/submit_timesheet", methods=["POST"])
@employee_required
def submit_timesheet(emp_id):
    emp = employees_ref.child(emp_id).get() or {}
    if not emp:
        flash("Employee not found", "danger")
        return redirect(url_for("employee_login"))
    work_status = request.form.get("work_status","").strip()
    start_time = request.form.get("start_time") or datetime.utcnow().isoformat()
    end_time = request.form.get("end_time") or ""
    date = datetime.utcnow().strftime("%Y-%m-%d")
    payload = {
        "date": date,
        "work_status": work_status,
        "start_time": start_time,
        "end_time": end_time,
        "timestamp": datetime.utcnow().isoformat(),
        "employee_name": emp.get("name",""),
        "employee_id": emp_id
    }
    timesheets_ref.child(emp_id).push(payload)
    flash("Timesheet submitted successfully", "success")
    return redirect(url_for("employee_dashboard", emp_id=emp_id))

# Health check
@app.route("/ping")
def ping():
    return "pong", 200

# Run server
if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0', port=int(os.environ.get("PORT", 5000)))
