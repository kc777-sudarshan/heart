import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import app as app_module
import database as db_module
from werkzeug.security import check_password_hash, generate_password_hash


class PasswordResetFlowTests(unittest.TestCase):
    def setUp(self):
        self.client = app_module.app.test_client()
        self.email = "flow-user@example.com"
        self.user_id = db_module.create_user(
            "Flow User",
            self.email,
            generate_password_hash("oldpass123"),
            age=30,
            gender="Female",
        )

    def tearDown(self):
        db_module.delete_user(self.user_id)

    def test_forgot_password_resets_password_without_otp(self):
        response = self.client.post(
            "/forgot-password",
            data={
                "email": self.email,
                "password": "newpass456",
                "confirm": "newpass456",
            },
            follow_redirects=False,
        )

        self.assertEqual(response.status_code, 302)

        user = db_module.get_user_by_email(self.email)
        self.assertTrue(check_password_hash(user["password_hash"], "newpass456"))


if __name__ == "__main__":
    unittest.main()
