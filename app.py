import os
from datetime import datetime
from functools import wraps

import mysql.connector
from flask import Flask, flash, redirect, render_template, request, send_from_directory, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from config import DB_CONFIG, MAX_CONTENT_LENGTH, SECRET_KEY, UPLOAD_FOLDER

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "doc", "docx"}


def get_db():
    return mysql.connector.connect(**DB_CONFIG)


def query_one(sql, params=()):
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, params)
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row


def query_all(sql, params=()):
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, params)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def run_sql(sql, params=()):
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, params)
    conn.commit()
    last_id = cur.lastrowid
    cur.close()
    conn.close()
    return last_id


def user_now():
    if "user_id" not in session:
        return None
    return query_one("SELECT id,name,email,role,course,student_no,contact FROM users WHERE id=%s", (session["user_id"],))


@app.context_processor
def context():
    return {"user": user_now(), "year": datetime.now().year}


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


def role_required(role):
    def outer(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = user_now()
            if not user or user["role"] != role:
                flash("You do not have permission to access that page.", "danger")
                return redirect(url_for("dashboard"))
            return fn(*args, **kwargs)
        return wrapper
    return outer


def ensure_admin():
    try:
        admin = query_one("SELECT id FROM users WHERE role='admin' LIMIT 1")
        if not admin:
            run_sql(
                "INSERT INTO users (name,email,password_hash,role) VALUES (%s,%s,%s,'admin')",
                ("System Administrator", "admin@grc.edu.ph", generate_password_hash("admin123")),
            )
    except mysql.connector.Error:
        pass


def allowed(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def index():
    scholarships = query_all("SELECT * FROM scholarships WHERE status='Open' ORDER BY deadline ASC LIMIT 3")
    return render_template("home.html", scholarships=scholarships)


@app.route("/login", methods=["GET", "POST"])
def login():
    ensure_admin()
    if request.method == "POST":
        user = query_one("SELECT * FROM users WHERE email=%s", (request.form["email"].strip().lower(),))
        if not user or not check_password_hash(user["password_hash"], request.form["password"]):
            flash("Invalid email or password.", "danger")
            return render_template("login.html")
        session["user_id"] = user["id"]
        flash("Welcome back, " + user["name"] + ".", "success")
        return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        student_no = request.form["student_no"].strip()
        course = request.form["course"].strip()
        contact = request.form["contact"].strip()
        if query_one("SELECT id FROM users WHERE email=%s OR student_no=%s", (email, student_no)):
            flash("Email or student number already exists.", "danger")
            return render_template("register.html")
        uid = run_sql(
            "INSERT INTO users (name,email,password_hash,role,course,student_no,contact) VALUES (%s,%s,%s,'student',%s,%s,%s)",
            (name, email, generate_password_hash(password), course, student_no, contact),
        )
        session["user_id"] = uid
        flash("Account created successfully.", "success")
        return redirect(url_for("dashboard"))
    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    user = user_now()
    if user["role"] == "admin":
        stats = {
            "students": query_one("SELECT COUNT(*) total FROM users WHERE role='student'")["total"],
            "scholarships": query_one("SELECT COUNT(*) total FROM scholarships")["total"],
            "pending": query_one("SELECT COUNT(*) total FROM applications WHERE status='Pending'")["total"],
            "approved": query_one("SELECT COUNT(*) total FROM applications WHERE status='Approved'")["total"],
        }
        recent = query_all("""
            SELECT a.*, s.title, u.name FROM applications a
            JOIN scholarships s ON s.id=a.scholarship_id
            JOIN users u ON u.id=a.student_id
            ORDER BY a.created_at DESC LIMIT 6
        """)
        return render_template("admin_dashboard.html", stats=stats, recent=recent)
    apps = query_all("""
        SELECT a.*, s.title, s.amount FROM applications a
        JOIN scholarships s ON s.id=a.scholarship_id
        WHERE a.student_id=%s ORDER BY a.created_at DESC
    """, (user["id"],))
    open_scholarships = query_all("SELECT * FROM scholarships WHERE status='Open' ORDER BY deadline ASC LIMIT 4")
    return render_template("student_dashboard.html", applications=apps, open_scholarships=open_scholarships)


@app.route("/scholarships")
@login_required
def scholarships():
    return render_template("scholarships.html", scholarships=query_all("SELECT * FROM scholarships ORDER BY created_at DESC"))


@app.route("/admin/scholarships/new", methods=["GET", "POST"])
@login_required
@role_required("admin")
def scholarship_new():
    if request.method == "POST":
        run_sql(
            "INSERT INTO scholarships (title,description,amount,slots,deadline,requirements,status) VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (request.form["title"], request.form["description"], request.form["amount"], request.form["slots"], request.form["deadline"], request.form["requirements"], request.form["status"]),
        )
        flash("Scholarship saved.", "success")
        return redirect(url_for("scholarships"))
    return render_template("scholarship_form.html", scholarship=None)


@app.route("/admin/scholarships/<int:sid>/edit", methods=["GET", "POST"])
@login_required
@role_required("admin")
def scholarship_edit(sid):
    scholarship = query_one("SELECT * FROM scholarships WHERE id=%s", (sid,))
    if not scholarship:
        flash("Scholarship not found.", "danger")
        return redirect(url_for("scholarships"))
    if request.method == "POST":
        run_sql(
            "UPDATE scholarships SET title=%s,description=%s,amount=%s,slots=%s,deadline=%s,requirements=%s,status=%s WHERE id=%s",
            (request.form["title"], request.form["description"], request.form["amount"], request.form["slots"], request.form["deadline"], request.form["requirements"], request.form["status"], sid),
        )
        flash("Scholarship updated.", "success")
        return redirect(url_for("scholarships"))
    return render_template("scholarship_form.html", scholarship=scholarship)


@app.route("/admin/scholarships/<int:sid>/delete", methods=["POST"])
@login_required
@role_required("admin")
def scholarship_delete(sid):
    run_sql("DELETE FROM scholarships WHERE id=%s", (sid,))
    flash("Scholarship deleted.", "info")
    return redirect(url_for("scholarships"))


@app.route("/apply/<int:sid>", methods=["GET", "POST"])
@login_required
@role_required("student")
def apply(sid):
    user = user_now()
    scholarship = query_one("SELECT * FROM scholarships WHERE id=%s AND status='Open'", (sid,))
    if not scholarship:
        flash("Scholarship is not available.", "danger")
        return redirect(url_for("scholarships"))
    if query_one("SELECT id FROM applications WHERE student_id=%s AND scholarship_id=%s", (user["id"], sid)):
        flash("You already applied for this scholarship.", "warning")
        return redirect(url_for("my_applications"))
    if request.method == "POST":
        filename = ""
        upload = request.files.get("document")
        if upload and upload.filename:
            if not allowed(upload.filename):
                flash("Upload PDF, image, DOC, or DOCX files only.", "danger")
                return render_template("application_form.html", scholarship=scholarship)
            filename = datetime.now().strftime("%Y%m%d%H%M%S") + "_" + str(user["id"]) + "_" + secure_filename(upload.filename)
            os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
            upload.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
        run_sql("""
            INSERT INTO applications
            (student_id,scholarship_id,full_name,student_no,course,year_level,gwa,household_income,address,contact,guardian_name,statement,document_path)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (user["id"], sid, request.form["full_name"], request.form["student_no"], request.form["course"], request.form["year_level"], request.form["gwa"], request.form["household_income"], request.form["address"], request.form["contact"], request.form["guardian_name"], request.form["statement"], filename))
        flash("Application submitted successfully.", "success")
        return redirect(url_for("my_applications"))
    return render_template("application_form.html", scholarship=scholarship)


@app.route("/my-applications")
@login_required
@role_required("student")
def my_applications():
    rows = query_all("""
        SELECT a.*, s.title, s.amount FROM applications a
        JOIN scholarships s ON s.id=a.scholarship_id
        WHERE a.student_id=%s ORDER BY a.created_at DESC
    """, (user_now()["id"],))
    return render_template("applications.html", applications=rows, mode="student", status="")


@app.route("/admin/applications")
@login_required
@role_required("admin")
def admin_applications():
    status = request.args.get("status", "")
    if status:
        rows = query_all("""
            SELECT a.*, s.title, u.name, u.email FROM applications a
            JOIN scholarships s ON s.id=a.scholarship_id
            JOIN users u ON u.id=a.student_id
            WHERE a.status=%s ORDER BY a.created_at DESC
        """, (status,))
    else:
        rows = query_all("""
            SELECT a.*, s.title, u.name, u.email FROM applications a
            JOIN scholarships s ON s.id=a.scholarship_id
            JOIN users u ON u.id=a.student_id
            ORDER BY a.created_at DESC
        """)
    return render_template("applications.html", applications=rows, mode="admin", status=status)


@app.route("/applications/<int:aid>", methods=["GET", "POST"])
@login_required
def application_view(aid):
    user = user_now()
    if user["role"] == "admin":
        app_row = query_one("""
            SELECT a.*, s.title, s.amount, s.requirements, u.email FROM applications a
            JOIN scholarships s ON s.id=a.scholarship_id
            JOIN users u ON u.id=a.student_id WHERE a.id=%s
        """, (aid,))
    else:
        app_row = query_one("""
            SELECT a.*, s.title, s.amount, s.requirements, u.email FROM applications a
            JOIN scholarships s ON s.id=a.scholarship_id
            JOIN users u ON u.id=a.student_id WHERE a.id=%s AND a.student_id=%s
        """, (aid, user["id"]))
    if not app_row:
        flash("Application not found.", "danger")
        return redirect(url_for("dashboard"))
    if request.method == "POST" and user["role"] == "admin":
        run_sql("UPDATE applications SET status=%s, remarks=%s WHERE id=%s", (request.form["status"], request.form.get("remarks", ""), aid))
        flash("Application status updated.", "success")
        return redirect(url_for("application_view", aid=aid))
    return render_template("application_view.html", application=app_row)


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user = user_now()
    if request.method == "POST":
        run_sql("UPDATE users SET name=%s,course=%s,student_no=%s,contact=%s WHERE id=%s", (request.form["name"], request.form.get("course", ""), request.form.get("student_no", ""), request.form.get("contact", ""), user["id"]))
        if request.form.get("password"):
            run_sql("UPDATE users SET password_hash=%s WHERE id=%s", (generate_password_hash(request.form["password"]), user["id"]))
        flash("Profile updated.", "success")
        return redirect(url_for("profile"))
    return render_template("profile.html")


@app.route("/uploads/<path:filename>")
@login_required
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


if __name__ == "__main__":
    ensure_admin()
    app.run(debug=True)
