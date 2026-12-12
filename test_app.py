import os
import tempfile
import unittest
from unittest.mock import patch

import database
import app as app_module
from werkzeug.security import generate_password_hash


class PlacementSystemTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        database.DATABASE = os.path.join(self.temp_directory.name, "test.db")
        database.init_db()
        app_module.get_db_connection = database.get_db_connection
        app_module.app.config.update(TESTING=True, SECRET_KEY="test-secret")
        self.client = app_module.app.test_client()
        self.csrf_token = "test-csrf-token"
        with self.client.session_transaction() as session:
            session["_csrf_token"] = "test-csrf-token"

        connection = database.get_db_connection()
        connection.execute(
            "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
            ("admin", generate_password_hash("password123")),
        )
        connection.commit()
        connection.close()

    def tearDown(self):
        self.temp_directory.cleanup()

    def login(self):
        return self.post(
            "/login",
            data={"username": "admin", "password": "password123"},
            follow_redirects=False,
        )

    def post(self, path, data=None, **kwargs):
        data = dict(data or {})
        data["_csrf_token"] = getattr(self, "csrf_token", "test-csrf-token")
        headers = dict(kwargs.pop("headers", {}) or {})
        headers["X-CSRF-Token"] = getattr(self, "csrf_token", "test-csrf-token")
        response = self.client.post(path, data=data, headers=headers, **kwargs)
        with self.client.session_transaction() as session:
            if "_csrf_token" in session:
                self.csrf_token = session["_csrf_token"]
        return response

    def student_data(self, email="student@example.com", cgpa="8.2", backlogs="0"):
        return {
            "full_name": "Test Student",
            "email": email,
            "phone": "9876543210",
            "branch": "CSE",
            "cgpa": cgpa,
            "active_backlogs": backlogs,
            "graduation_year": "2027",
        }

    def test_login_logout_and_protected_page(self):
        unauthorized = self.client.get("/dashboard")
        self.assertEqual(unauthorized.status_code, 302)

        login = self.login()
        self.assertEqual(login.status_code, 302)
        dashboard = self.client.get("/dashboard")
        self.assertEqual(dashboard.status_code, 200)

        logout = self.post("/logout", follow_redirects=False)
        self.assertEqual(logout.status_code, 302)
        self.assertEqual(self.client.get("/dashboard").status_code, 302)

    def test_csrf_and_csv_formula_protection(self):
        rejected = self.client.post(
            "/login",
            data={"username": "admin", "password": "password123"},
        )
        self.assertEqual(rejected.status_code, 403)

        self.assertEqual(app_module.sanitize_csv_value("=HYPERLINK(\"x\")"), "'=HYPERLINK(\"x\")")
        self.assertEqual(app_module.sanitize_csv_value("Normal Name"), "Normal Name")

    def test_first_admin_registration_duplicate_and_public_disable(self):
        connection = database.get_db_connection()
        connection.execute("DELETE FROM admins")
        connection.commit()
        connection.close()

        registered = self.post(
            "/register",
            data={
                "full_name": "First Admin",
                "username": "firstadmin",
                "email": "first@example.com",
                "password": "strongpass123",
                "confirm_password": "strongpass123",
            },
            follow_redirects=False,
        )
        self.assertEqual(registered.status_code, 302)
        self.assertEqual(registered.location, "/login")

        login = self.post(
            "/login",
            data={"username": "firstadmin", "password": "strongpass123"},
            follow_redirects=False,
        )
        self.assertEqual(login.location, "/dashboard")

        duplicate = self.post(
            "/register",
            data={
                "full_name": "Duplicate Admin",
                "username": "FIRSTADMIN",
                "email": "other@example.com",
                "password": "strongpass123",
                "confirm_password": "strongpass123",
            },
            follow_redirects=True,
        )
        self.assertIn(b"already exists", duplicate.data)

        self.post("/logout")
        disabled = self.client.get("/register")
        self.assertEqual(disabled.status_code, 302)
        self.assertEqual(disabled.location, "/login")

    def test_create_admin_cli_hashes_password_and_prevents_duplicates(self):
        runner = app_module.app.test_cli_runner()

        result = runner.invoke(
            app_module.app.cli.commands["create-admin"],
            input="firstadmin\nFirst Admin\nfirst@example.com\nstrongpass123\nstrongpass123\n",
        )

        self.assertEqual(result.exit_code, 0)
        connection = database.get_db_connection()
        admin = connection.execute(
            "SELECT * FROM admins WHERE username = ?", ("firstadmin",)
        ).fetchone()
        self.assertIsNotNone(admin)
        self.assertEqual(admin["full_name"], "First Admin")
        self.assertEqual(admin["username"], "firstadmin")
        self.assertNotEqual(admin["password_hash"], "strongpass123")
        self.assertTrue(
            app_module.check_password_hash(admin["password_hash"], "strongpass123")
        )
        connection.close()

        login = self.post(
            "/login",
            data={"username": "FIRSTADMIN", "password": "strongpass123"},
            follow_redirects=False,
        )
        self.assertEqual(login.status_code, 302)
        self.assertEqual(login.location, "/dashboard")
        dashboard = self.client.get("/dashboard")
        self.assertEqual(dashboard.status_code, 200)
        with self.client.session_transaction() as session:
            self.assertIn("admin_id", session)
            self.assertEqual(session["admin_username"], "firstadmin")

        result = runner.invoke(
            app_module.app.cli.commands["create-admin"],
            input="FIRSTADMIN\nSecond Admin\nsecond@example.com\nanotherpass123\nanotherpass123\n",
        )

        self.assertIn("already exists", result.output)
        connection = database.get_db_connection()
        count = connection.execute(
            "SELECT COUNT(*) AS count FROM admins",
        ).fetchone()
        connection.close()
        self.assertEqual(count["count"], 2)

    def test_add_duplicate_edit_delete_and_eligibility(self):
        self.login()
        added = self.post("/students/add", data=self.student_data(), follow_redirects=False)
        self.assertEqual(added.status_code, 302)

        connection = database.get_db_connection()
        student = connection.execute(
            "SELECT * FROM students WHERE email = ?", ("student@example.com",)
        ).fetchone()
        self.assertIsNotNone(student)
        self.assertTrue(app_module.is_eligible(student))
        connection.close()

        duplicate = self.post(
            "/students/add",
            data=self.student_data(email="STUDENT@example.com"),
        )
        self.assertIn(b"already exists", duplicate.data)

        edited = self.post(
            "/students/1/edit",
            data=self.student_data(email="updated@example.com", cgpa="6.5", backlogs="1"),
            follow_redirects=False,
        )
        self.assertEqual(edited.status_code, 302)
        connection = database.get_db_connection()
        student = connection.execute("SELECT * FROM students WHERE id = 1").fetchone()
        self.assertFalse(app_module.is_eligible(student))
        self.assertIn("below", app_module.eligibility_reason(student))
        connection.close()

        deleted = self.post("/students/1/delete", follow_redirects=False)
        self.assertEqual(deleted.status_code, 302)

    def test_search_filter_report_csv_and_export(self):
        self.login()
        self.post("/students/add", data=self.student_data())
        self.post(
            "/students/add",
            data=self.student_data(email="second@example.com", cgpa="6.0", backlogs="1"),
        )

        search = self.client.get("/students?search=second")
        self.assertEqual(search.status_code, 200)
        self.assertIn(b"second@example.com", search.data)

        report = self.client.get("/reports?branch=CSE&graduation_year=2027")
        self.assertEqual(report.status_code, 200)
        self.assertIn(b"Eligible", report.data)
        self.assertIn(b"Not Eligible", report.data)

        export = self.client.get("/reports/export?branch=CSE&graduation_year=2027")
        self.assertEqual(export.status_code, 200)
        self.assertEqual(export.mimetype, "text/csv")
        self.assertIn(b"student@example.com", export.data)


if __name__ == "__main__":
    unittest.main()
