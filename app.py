import csv
import io
import os
import re
import secrets
import hmac
from datetime import datetime
from functools import wraps
from pathlib import Path

import click
from flask import (
    Flask,
    Response,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db_connection, init_db


app = Flask(__name__)


def load_secret_key():
    environment_key = os.environ.get("SECRET_KEY")
    if environment_key:
        return environment_key

    secret_file = Path(__file__).resolve().parent / ".secret-key"
    if secret_file.exists():
        saved_key = secret_file.read_text(encoding="utf-8").strip()
        if saved_key:
            return saved_key

    saved_key = secrets.token_hex(32)
    secret_file.write_text(saved_key, encoding="utf-8")
    return saved_key


app.config["SECRET_KEY"] = load_secret_key()
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Strict"

MINIMUM_CGPA = 7.0
MAXIMUM_BACKLOGS = 0
BRANCHES = ["CSE", "IT", "ECE", "EEE", "Mechanical", "Civil", "Other"]

init_db()


def get_csrf_token():
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_hex(32)
    return session["_csrf_token"]


app.jinja_env.globals["csrf_token"] = get_csrf_token


@app.before_request
def validate_post_request():
    if request.method != "POST":
        return None

    submitted_token = request.form.get("_csrf_token") or request.headers.get("X-CSRF-Token")
    session_token = session.get("_csrf_token")
    if not session_token or not submitted_token:
        return ("Invalid or missing CSRF token.", 403)
    if not hmac.compare_digest(str(submitted_token), str(session_token)):
        return ("Invalid or missing CSRF token.", 403)

    origin = request.headers.get("Origin")
    if origin:
        if origin.rstrip("/") != request.host_url.rstrip("/"):
            return ("Cross-origin request rejected.", 403)
    return None


def login_required(view):
    @wraps(view)
    def protected_view(*args, **kwargs):
        if "admin_id" not in session:
            flash("Please log in to access this page.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return protected_view


def is_eligible(student):
    return float(student["cgpa"]) >= MINIMUM_CGPA and int(student["active_backlogs"]) <= MAXIMUM_BACKLOGS


def eligibility_reason(student):
    reasons = []
    if float(student["cgpa"]) < MINIMUM_CGPA:
        reasons.append(f"CGPA is below {MINIMUM_CGPA:.1f}")
    if int(student["active_backlogs"]) > MAXIMUM_BACKLOGS:
        reasons.append(f"{student['active_backlogs']} active backlog(s)")
    return "; ".join(reasons) if reasons else "Meets all placement eligibility criteria"


def validate_admin(full_name, username, email, password, confirm_password):
    errors = []
    if len(full_name.strip()) < 2:
        errors.append("Full name must be at least 2 characters.")
    if len(username.strip()) < 3:
        errors.append("Username must be at least 3 characters.")
    if not re.match(r"^[A-Za-z0-9_.-]+$", username.strip()):
        errors.append("Username may contain only letters, numbers, dots, underscores, and hyphens.")
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()):
        errors.append("Enter a valid email address.")
    if len(password) < 8:
        errors.append("Password must be at least 8 characters.")
    if password != confirm_password:
        errors.append("Passwords do not match.")
    return errors


def sanitize_csv_value(value):
    text = "" if value is None else str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text


def admin_account_exists(connection, username, email):
    return connection.execute(
        """
        SELECT id FROM admins
        WHERE LOWER(username) = LOWER(?)
           OR (email IS NOT NULL AND LOWER(email) = LOWER(?))
        """,
        (username, email),
    ).fetchone()


def validate_student(form):
    full_name = form.get("full_name", "").strip()
    email = form.get("email", "").strip().lower()
    phone = form.get("phone", "").strip()
    branch = form.get("branch", "").strip()
    graduation_year_text = form.get("graduation_year", "").strip()
    cgpa_text = form.get("cgpa", "").strip()
    backlogs_text = form.get("active_backlogs", "").strip()

    errors = []
    if len(full_name) < 2:
        errors.append("Full name must be at least 2 characters.")
    if "@" not in email or "." not in email:
        errors.append("Enter a valid email address.")
    if not phone.isdigit() or len(phone) < 7:
        errors.append("Phone number must contain at least 7 digits.")
    if branch not in BRANCHES:
        errors.append("Select a valid branch.")

    try:
        cgpa = float(cgpa_text)
        if cgpa < 0 or cgpa > 10:
            errors.append("CGPA must be between 0 and 10.")
    except ValueError:
        cgpa = None
        errors.append("CGPA is required and must be a number.")

    try:
        active_backlogs = int(backlogs_text)
        if active_backlogs < 0:
            errors.append("Active backlogs cannot be negative.")
    except ValueError:
        active_backlogs = None
        errors.append("Active backlogs must be a whole number.")

    try:
        graduation_year = int(graduation_year_text)
        current_year = datetime.now().year
        if graduation_year < current_year - 10 or graduation_year > current_year + 10:
            errors.append("Enter a valid graduation year.")
    except ValueError:
        graduation_year = None
        errors.append("Graduation year must be a whole number.")

    data = {
        "full_name": full_name,
        "email": email,
        "phone": phone,
        "branch": branch,
        "cgpa": cgpa,
        "active_backlogs": active_backlogs,
        "graduation_year": graduation_year,
    }
    return data, errors


def build_student_filters():
    search = request.args.get("search", "").strip()
    branch = request.args.get("branch", "").strip()
    graduation_year = request.args.get("graduation_year", "").strip()
    return search, branch, graduation_year


def fetch_filtered_students(search="", branch="", graduation_year=""):
    conditions = []
    parameters = []
    if search:
        conditions.append("(LOWER(full_name) LIKE ? OR LOWER(email) LIKE ?)")
        pattern = f"%{search.lower()}%"
        parameters.extend([pattern, pattern])
    if branch:
        conditions.append("branch = ?")
        parameters.append(branch)
    if graduation_year:
        conditions.append("graduation_year = ?")
        parameters.append(graduation_year)

    query = "SELECT * FROM students"
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY registration_date DESC, id DESC"

    connection = get_db_connection()
    rows = connection.execute(query, parameters).fetchall()
    connection.close()
    return rows


@app.route("/")
def index():
    if "admin_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "admin_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        connection = get_db_connection()
        admin = connection.execute(
            "SELECT * FROM admins WHERE LOWER(username) = LOWER(?)",
            (username,),
        ).fetchone()
        connection.close()

        if admin and check_password_hash(admin["password_hash"], password):
            session.clear()
            session["admin_id"] = admin["id"]
            session["admin_username"] = admin["username"]
            get_csrf_token()
            flash("Welcome back!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "error")

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    connection = get_db_connection()
    admin_count = connection.execute(
        "SELECT COUNT(*) AS count FROM admins"
    ).fetchone()["count"]
    connection.close()

    if admin_count > 0 and "admin_id" not in session:
        flash("Public admin registration is disabled.", "error")
        return redirect(url_for("login"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        errors = validate_admin(
            full_name,
            username,
            email,
            password,
            confirm_password,
        )
        for error in errors:
            flash(error, "error")

        if not errors:
            connection = get_db_connection()
            existing = admin_account_exists(connection, username, email)
            if existing:
                flash(
                    "An admin account with that username or email already exists.",
                    "error",
                )
                connection.close()
            else:
                connection.execute(
                    """
                    INSERT INTO admins
                    (username, email, full_name, password_hash)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        username,
                        email,
                        full_name,
                        generate_password_hash(password),
                    ),
                )
                connection.commit()
                connection.close()
                flash("Admin account created successfully.", "success")

                if "admin_id" in session:
                    return redirect(url_for("dashboard"))
                return redirect(url_for("login"))

    return render_template("register.html")


@app.cli.command("create-admin")
def create_admin_command():
    """Create an administrator interactively."""
    username = click.prompt("Admin username").strip()
    full_name = click.prompt("Admin name").strip()
    email = click.prompt("Admin email").strip().lower()
    password = click.prompt(
        "Admin password",
        hide_input=True,
        confirmation_prompt=True,
    )

    errors = validate_admin(full_name, username, email, password, password)
    if errors:
        for error in errors:
            print(error)
        return

    connection = get_db_connection()
    existing = admin_account_exists(connection, username, email)
    if existing:
        connection.close()
        print("An admin account with that username or email already exists.")
        return
    connection.execute(
        """
        INSERT INTO admins (username, email, full_name, password_hash)
        VALUES (?, ?, ?, ?)
        """,
        (username, email, full_name, generate_password_hash(password)),
    )
    connection.commit()
    connection.close()
    print(f"Admin '{full_name}' (username: '{username}') created successfully.")


@app.route("/dashboard")
@login_required
def dashboard():
    connection = get_db_connection()
    students = connection.execute("SELECT * FROM students").fetchall()
    branch_rows = connection.execute(
        "SELECT branch, COUNT(*) AS count FROM students GROUP BY branch ORDER BY branch"
    ).fetchall()
    recent = connection.execute(
        "SELECT * FROM students ORDER BY registration_date DESC, id DESC LIMIT 5"
    ).fetchall()
    average = connection.execute("SELECT AVG(cgpa) AS average FROM students").fetchone()
    connection.close()

    eligible_count = sum(1 for student in students if is_eligible(student))
    return render_template(
        "dashboard.html",
        total_students=len(students),
        eligible_count=eligible_count,
        non_eligible_count=len(students) - eligible_count,
        branch_rows=branch_rows,
        average_cgpa=average["average"] or 0,
        recent_students=recent,
        is_eligible=is_eligible,
    )


@app.route("/students")
@login_required
def students():
    search, branch, graduation_year = build_student_filters()
    student_rows = fetch_filtered_students(search, branch, graduation_year)
    connection = get_db_connection()
    years = connection.execute(
        "SELECT DISTINCT graduation_year FROM students ORDER BY graduation_year DESC"
    ).fetchall()
    connection.close()
    return render_template(
        "students.html",
        students=student_rows,
        branches=BRANCHES,
        years=years,
        search=search,
        selected_branch=branch,
        selected_year=graduation_year,
        is_eligible=is_eligible,
        eligibility_reason=eligibility_reason,
    )


@app.route("/students/add", methods=["GET", "POST"])
@login_required
def add_student():
    if request.method == "POST":
        data, errors = validate_student(request.form)
        if errors:
            for error in errors:
                flash(error, "error")
        else:
            connection = get_db_connection()
            duplicate = connection.execute(
                "SELECT id FROM students WHERE email = ?", (data["email"],)
            ).fetchone()
            if duplicate:
                connection.close()
                flash("A student with this email already exists.", "error")
            else:
                connection.execute(
                    """
                    INSERT INTO students
                    (full_name, email, phone, branch, cgpa, active_backlogs, graduation_year)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        data["full_name"],
                        data["email"],
                        data["phone"],
                        data["branch"],
                        data["cgpa"],
                        data["active_backlogs"],
                        data["graduation_year"],
                    ),
                )
                connection.commit()
                connection.close()
                flash("Student added successfully.", "success")
                return redirect(url_for("students"))
    else:
        data = {}
    return render_template("add_student.html", branches=BRANCHES, student=data)


@app.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
def edit_student(student_id):
    connection = get_db_connection()
    student = connection.execute(
        "SELECT * FROM students WHERE id = ?", (student_id,)
    ).fetchone()
    if not student:
        connection.close()
        flash("Student not found.", "error")
        return redirect(url_for("students"))

    if request.method == "POST":
        data, errors = validate_student(request.form)
        if errors:
            for error in errors:
                flash(error, "error")
        else:
            duplicate = connection.execute(
                "SELECT id FROM students WHERE email = ? AND id != ?",
                (data["email"], student_id),
            ).fetchone()
            if duplicate:
                flash("A student with this email already exists.", "error")
            else:
                connection.execute(
                    """
                    UPDATE students SET full_name=?, email=?, phone=?, branch=?,
                    cgpa=?, active_backlogs=?, graduation_year=? WHERE id=?
                    """,
                    (
                        data["full_name"],
                        data["email"],
                        data["phone"],
                        data["branch"],
                        data["cgpa"],
                        data["active_backlogs"],
                        data["graduation_year"],
                        student_id,
                    ),
                )
                connection.commit()
                connection.close()
                flash("Student updated successfully.", "success")
                return redirect(url_for("students"))
    else:
        data = student
    connection.close()
    return render_template("edit_student.html", branches=BRANCHES, student=data)


@app.route("/students/<int:student_id>/delete", methods=["POST"])
@login_required
def delete_student(student_id):
    connection = get_db_connection()
    student = connection.execute(
        "SELECT id FROM students WHERE id = ?", (student_id,)
    ).fetchone()
    if student:
        connection.execute("DELETE FROM students WHERE id = ?", (student_id,))
        connection.commit()
        flash("Student deleted successfully.", "success")
    else:
        flash("Student not found.", "error")
    connection.close()
    return redirect(url_for("students"))


@app.route("/eligible")
@login_required
def eligible_students():
    students = fetch_filtered_students()
    eligible = [student for student in students if is_eligible(student)]
    return render_template("eligible_students.html", students=eligible)


@app.route("/reports")
@login_required
def reports():
    search, branch, graduation_year = build_student_filters()
    student_rows = fetch_filtered_students(search, branch, graduation_year)
    connection = get_db_connection()
    years = connection.execute(
        "SELECT DISTINCT graduation_year FROM students ORDER BY graduation_year DESC"
    ).fetchall()
    connection.close()
    eligible_count = sum(1 for student in student_rows if is_eligible(student))
    return render_template(
        "reports.html",
        students=student_rows,
        branches=BRANCHES,
        years=years,
        selected_branch=branch,
        selected_year=graduation_year,
        eligible_count=eligible_count,
        non_eligible_count=len(student_rows) - eligible_count,
        is_eligible=is_eligible,
        eligibility_reason=eligibility_reason,
    )


@app.route("/reports/export")
@login_required
def export_reports():
    search, branch, graduation_year = build_student_filters()
    students = fetch_filtered_students(search, branch, graduation_year)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Student ID",
            "Full Name",
            "Email",
            "Phone",
            "Branch",
            "CGPA",
            "Active Backlogs",
            "Graduation Year",
            "Registration Date",
            "Eligibility Status",
            "Reason",
        ]
    )
    for student in students:
        eligible = is_eligible(student)
        writer.writerow(
            [
                student["id"],
                sanitize_csv_value(student["full_name"]),
                sanitize_csv_value(student["email"]),
                sanitize_csv_value(student["phone"]),
                sanitize_csv_value(student["branch"]),
                student["cgpa"],
                student["active_backlogs"],
                student["graduation_year"],
                student["registration_date"],
                "Eligible" if eligible else "Not Eligible",
                "Meets all criteria" if eligible else eligibility_reason(student),
            ]
        )

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=student_report.csv"},
    )


@app.errorhandler(404)
def not_found(error):
    return render_template("login.html"), 404


if __name__ == "__main__":
    app.run(debug=True)