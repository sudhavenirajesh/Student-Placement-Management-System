# Student Placement Management System

A beginner-friendly Flask web application for managing college students and checking placement eligibility.

## Features

- First-admin web registration or terminal setup
- Additional admin creation only by authenticated admins
- Admin login, logout, hashed passwords, and protected routes
- Session and CSRF protection
- Student record add, edit, delete, search, and filtering
- Branch and graduation-year reports
- Automatic eligible/not-eligible calculation
- CSV export with spreadsheet formula protection
- Responsive HTML, CSS, and JavaScript interface
- No student accounts or student login

## Technology Stack

- Python 3
- Flask
- SQLite (`sqlite3`)
- HTML5, CSS3, and JavaScript
- Jinja2 templates

## Folder Structure

```text
Student-Placement-Management-System/
|-- app.py
|-- database.py
|-- placement.db
|-- requirements.txt
|-- test_app.py
|-- README.md
|-- .gitignore
|-- .secret-key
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
    |-- css/style.css
    `-- js/script.js
```

## Installation on Windows PowerShell

Open PowerShell and run:

```powershell
cd "C:\Users\sudha\OneDrive\Desktop\Student-Placement-Management-System"
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, allow scripts only for this PowerShell session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

## Create the Initial Admin Account

You can register the first admin directly at
<http://127.0.0.1:5000/register>. Public registration becomes disabled after the
first admin account exists.

You can also create an admin through the terminal:

```powershell
cd "C:\Users\sudha\OneDrive\Desktop\Student-Placement-Management-System"
.\venv\Scripts\Activate.ps1
flask --app app create-admin
```

Enter:

1. Admin username
2. Admin name
3. Admin email
4. Password
5. Password confirmation

The username must be at least 3 characters and the password must be at least 8
characters. Password input is hidden while typing, and the confirmation prompt
prevents mismatched passwords. Passwords are stored only as Werkzeug password
hashes. Duplicate usernames and email addresses are rejected.

To log in, open <http://127.0.0.1:5000/login>, enter the exact admin username in the
**Username** field, and enter the password.

## Run Locally

```powershell
cd "C:\Users\sudha\OneDrive\Desktop\Student-Placement-Management-System"
.\venv\Scripts\Activate.ps1
flask --app app run --debug
```

Open <http://127.0.0.1:5000> in a browser.

## Database

`placement.db` is created automatically at first startup. Restarting the application does not delete existing data. The database contains:

- `admins`: administrator names, usernames, emails, and Werkzeug password hashes
- `students`: student records

Do not edit or commit `placement.db` unless you intentionally need to distribute a database snapshot.

The application creates additive `full_name` and `email` columns in the existing admin
table when needed. It does not recreate or reset tables.

## Eligibility Criteria

The initial criteria are defined near the top of `app.py`:

- CGPA must be at least `7.0`
- Active backlogs must be `0`

Change `MINIMUM_CGPA` or `MAXIMUM_BACKLOGS` when the college policy changes.

## Run Tests

```powershell
python -m unittest -v test_app.py
```

## Security and Data Notes

- Student passwords and student accounts are not created.
- Passwords are stored with Werkzeug secure password hashes.
- POST forms use per-session CSRF tokens.
- Database operations use parameterized SQL.
- Admin usernames and emails are checked case-insensitively.
- CSV values that begin with spreadsheet formula characters are neutralized.
- `.secret-key` keeps sessions valid across local restarts and is ignored by Git.

For a real public deployment, set `SECRET_KEY` to a strong environment variable and
enable HTTPS. This project is intended for local use only until deployed.

## Quality Audit Summary

The final audit verified:

- Python source compilation
- Login, logout, registration, and protected routes
- Werkzeug password hashing and password verification
- Student add, edit, delete, search, and filter operations
- Eligible/not-eligible calculations
- Branch and graduation-year CSV reports
- CSRF rejection for missing or invalid tokens
- Spreadsheet formula neutralization in CSV exports
- SQLite preservation and case-insensitive admin uniqueness indexes
- HTML forms and responsive CSS navigation

No database or existing record reset was performed.

## Screenshots

Add project screenshots here:

1. Login page
2. Dashboard
3. Student list
4. Add/edit student form
5. Placement report
