# Student Placement Management System

A beginner-friendly web application for managing student academic records and
checking placement eligibility. The system allows college administrators to
register, log in, manage student records, and generate placement reports from a
single dashboard.

Students are stored as records only. They do not receive accounts, passwords,
login access, or dashboards.

---

## Project Objectives

- Help administrators maintain student academic records digitally.
- Automatically determine placement eligibility using CGPA and active backlog criteria.
- Provide clear branch-wise and graduation-year reports.
- Make student search, filtering, editing, and deletion quick and simple.
- Demonstrate a complete Flask, SQLite, HTML, CSS, and JavaScript project.

---

## Features

### Admin Features

- First-admin web registration
- Secure admin login and logout
- Password hashing with Werkzeug
- Protected administrator pages
- Authenticated admins can create additional admin accounts
- Public registration is disabled after the first admin is created
- Session and CSRF protection

### Student Management

- Add student records
- Edit student records
- Delete student records with confirmation
- View all student records
- Search by student name or email
- Filter by branch and graduation year
- Students are records only and do not have login accounts

### Placement Eligibility

- Eligible when CGPA is at least `7.0`
- Eligible when active backlogs are `0`
- Clear eligible/not-eligible status
- Ineligibility reasons are displayed in reports
- Eligibility values are easy to modify in `app.py`

### Dashboard and Reports

- Total registered students
- Total eligible students
- Total not-eligible students
- Average CGPA
- Branch-wise student statistics
- Recent student registrations
- Placement eligibility reports
- Branch-wise and graduation-year reports
- CSV report download

---

## Technologies Used

| Area | Technology |
|---|---|
| Backend | Python, Flask |
| Database | SQLite using Python `sqlite3` |
| Frontend | HTML5, CSS3, JavaScript |
| Templates | Flask Jinja2 |
| Password Security | Werkzeug password hashing |
| Development Platform | Windows PowerShell |

No React, Node.js, MongoDB, paid service, or external database service is used.

---

## Screenshots

Place screenshots in a `screenshots/` folder and replace the placeholders below.

### Login Page

![Login Page](screenshots/login-page.png)

### Admin Registration

![Admin Registration](screenshots/admin-registration.png)

### Dashboard

![Dashboard](screenshots/dashboard.png)

### Student Management

![Student Management](screenshots/students-page.png)

### Placement Reports

![Placement Reports](screenshots/reports-page.png)

---

## Project Folder Structure

```text
Student-Placement-Management-System/
|-- app.py
|-- database.py
|-- placement.db
|-- requirements.txt
|-- test_app.py
|-- README.md
|-- .gitignore
|-- venv/
|-- templates/
|   |-- base.html
|   |-- login.html
|   |-- register.html
|   |-- dashboard.html
|   |-- students.html
|   |-- add_student.html
|   |-- edit_student.html
|   |-- _student_form.html
|   |-- eligible_students.html
|   `-- reports.html
`-- static/
    |-- css/
    |   `-- style.css
    `-- js/
        `-- script.js
```

---

## Installation on Windows

### 1. Open PowerShell

Open PowerShell and move to the project directory:

```powershell
cd "C:\Users\sudha\OneDrive\Desktop\Student-Placement-Management-System"
```

### 2. Create a Virtual Environment

```powershell
py -m venv venv
```

### 3. Activate the Virtual Environment

```powershell
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks script activation, allow scripts for the current PowerShell
window only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

After activation, the terminal will normally display `(venv)` at the beginning
of the prompt.

### 4. Install Dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

---

## Admin Account Creation

The application does not contain a hardcoded admin password.

### Option 1: Register through the browser

Start the application and open:

```text
http://127.0.0.1:5000/register
```

Enter:

- Full name
- Username
- Email
- Password
- Confirm password

Public registration is available only until the first admin account is created.
An existing admin can open `/register` to create additional administrators.

### Option 2: Create an admin from the terminal

Activate the virtual environment and run:

```powershell
cd "C:\Users\sudha\OneDrive\Desktop\Student-Placement-Management-System"
.\venv\Scripts\Activate.ps1
flask --app app create-admin
```

The command asks for:

1. Admin username
2. Admin full name
3. Admin email
4. Password
5. Password confirmation

Duplicate usernames and email addresses are not allowed. Passwords are stored
as secure Werkzeug password hashes, not plain text.

---

## Run the Application

Activate the environment and run Flask:

```powershell
cd "C:\Users\sudha\OneDrive\Desktop\Student-Placement-Management-System"
.\venv\Scripts\Activate.ps1
flask --app app run --debug
```

Open the application in a browser:

```text
http://127.0.0.1:5000
```

Login URL:

```text
http://127.0.0.1:5000/login
```

Use the username and password created for the administrator.

Stop the server with `Ctrl+C` in the PowerShell terminal.

---

## Database Description

The application uses `placement.db`, a local SQLite database.

It is created automatically when Flask starts if it does not already exist.
Restarting the application does not reset or delete existing database records.

### `admins` Table

Stores administrator information:

- Admin ID
- Full name
- Username
- Email
- Werkzeug password hash
- Creation date

### `students` Table

Stores student records:

- Student ID
- Full name
- Email
- Phone number
- Branch
- CGPA
- Active backlogs
- Graduation year
- Registration date

Do not commit real student information or a database containing sensitive data
to a public repository. Add `placement.db` to `.gitignore` if the database should
remain private.

---

## Run Automated Tests

From the project directory:

```powershell
python -m unittest -v test_app.py
```

The tests cover admin authentication, registration, protected routes, password
hashing, student CRUD operations, eligibility, duplicate records, filtering,
CSV export, and CSRF protection.

---

## Project Security

- SQL queries use parameterized values
- Admin passwords use Werkzeug secure hashing
- Admin pages require login
- POST forms use per-session CSRF tokens
- Session cookies use HTTP-only and strict same-site settings
- CSV values beginning with spreadsheet formula characters are neutralized
- Student accounts and student passwords are not created

---

## Future Enhancements

- Password reset and forgot-password support
- Admin profile and password update
- Pagination for large student lists
- Advanced eligibility criteria
- Placement company and job-opening management
- Interview and selection scheduling
- Excel and PDF report export
- Role-based administrator permissions
- Email notifications
- Student resume document uploads
- Audit logs for administrator actions
- Database backup and restore
- Deployment configuration with HTTPS

---

## Troubleshooting

### Virtual Environment Will Not Activate

Run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

### Invalid Username or Password

Confirm that an admin account exists in `placement.db`. If none exists, register
the first admin at `/register` or create one with `flask --app app create-admin`.

### Module Not Found

Activate the virtual environment, then install the dependencies:

```powershell
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Port Already in Use

Stop the existing Flask process or run Flask on another port:

```powershell
flask --app app run --debug --port 5001
```
