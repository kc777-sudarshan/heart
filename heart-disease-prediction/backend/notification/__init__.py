"""Notification helpers for user-facing application events."""


def prediction_completed(db, user_id, prediction_id):
    notification_id = db.create_notification(
        user_id,
        "Heart disease risk prediction completed.",
        "Click here to view your result.",
        f"/prediction/{prediction_id}",
    )
    return {
        "id": notification_id,
        "title": "Heart disease risk prediction completed.",
        "message": "Click here to view your result.",
        "link": f"/prediction/{prediction_id}",
    }
