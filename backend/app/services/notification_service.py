from bson import ObjectId
from pymongo.database import Database
from app.utils.mongo import utc_now


def create_notification(
    db: Database,
    user_id: ObjectId,
    category: str,
    title: str,
    message: str,
    severity: str = "info",
    related_id: str | None = None,
) -> None:
    db.notifications.insert_one(
        {
            "user_id": user_id,
            "category": category,
            "title": title,
            "message": message,
            "severity": severity,
            "is_read": False,
            "related_id": related_id,
            "created_at": utc_now(),
        }
    )
