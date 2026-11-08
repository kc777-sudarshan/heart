import sys
import unittest
from pathlib import Path

from werkzeug.security import generate_password_hash

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import app as app_module
import database as db_module


class NotificationIsolationTests(unittest.TestCase):
    def setUp(self):
        self.client = app_module.app.test_client()
        self.first_id = db_module.create_user(
            "Notification One",
            "notification-one-check@gmail.com",
            generate_password_hash("pass1234"),
        )
        self.second_id = db_module.create_user(
            "Notification Two",
            "notification-two-check@gmail.com",
            generate_password_hash("pass1234"),
        )

    def tearDown(self):
        db_module.delete_user(self.first_id)
        db_module.delete_user(self.second_id)

    def test_users_only_see_their_own_notifications(self):
        db_module.create_notification(self.first_id, "FIRST ONLY", "Private", "/history")
        db_module.create_notification(self.second_id, "SECOND ONLY", "Private", "/history")

        self.client.post(
            "/login",
            data={"email": "notification-one-check@gmail.com", "password": "pass1234"},
        )
        first_page = self.client.get("/").get_data(as_text=True)
        self.assertIn("FIRST ONLY", first_page)
        self.assertNotIn("SECOND ONLY", first_page)

        self.client.get("/logout")
        self.client.post(
            "/login",
            data={"email": "notification-two-check@gmail.com", "password": "pass1234"},
        )
        second_page = self.client.get("/").get_data(as_text=True)
        self.assertIn("SECOND ONLY", second_page)
        self.assertNotIn("FIRST ONLY", second_page)

    def test_notification_opens_saved_prediction_result(self):
        payload = {
            "age": 55, "sex": 1, "cp": 0, "trestbps": 140, "chol": 240,
            "fbs": 0, "restecg": 1, "thalach": 150, "exang": 0,
            "oldpeak": 1.2, "slope": 1, "ca": 0, "thal": 2,
        }
        prediction_id = db_module.create_prediction(
            self.first_id, payload, prediction=0, confidence=88.5,
            model_used="Random Forest",
        )
        notification_id = db_module.create_notification(
            self.first_id,
            "RESULT",
            "Open result",
            f"/prediction/{prediction_id}",
        )

        self.client.post(
            "/login",
            data={"email": "notification-one-check@gmail.com", "password": "pass1234"},
        )
        response = self.client.get(f"/notifications/{notification_id}/open")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], f"/prediction/{prediction_id}")

    def test_notification_does_not_fall_back_to_another_result(self):
        payload = {
            "age": 60, "sex": 1, "cp": 1, "trestbps": 135, "chol": 220,
            "fbs": 0, "restecg": 0, "thalach": 145, "exang": 0,
            "oldpeak": 0.8, "slope": 1, "ca": 0, "thal": 2,
        }
        other_prediction_id = db_module.create_prediction(
            self.second_id, payload, prediction=1, confidence=91.0,
            model_used="Random Forest",
        )
        notification_id = db_module.create_notification(
            self.first_id,
            "RESULT",
            "Open result",
            f"/prediction/{other_prediction_id}",
        )

        self.client.post(
            "/login",
            data={"email": "notification-one-check@gmail.com", "password": "pass1234"},
        )
        response = self.client.get(f"/notifications/{notification_id}/open")

        self.assertEqual(response.status_code, 404)
        self.assertIn("Prediction result not found", response.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
