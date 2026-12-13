import logging
from typing import Optional
from fastapi import HTTPException, status
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError
from app.config import get_settings

logger = logging.getLogger(__name__)


class MongoManager:
    client: Optional[MongoClient] = None
    db: Optional[Database] = None


mongo_manager = MongoManager()


def connect_to_mongo() -> None:
    settings = get_settings()
    if not settings.MONGODB_URI:
        logger.warning("MONGODB_URI is not configured. Database operations will fail until configured.")
        return
    try:
        client = MongoClient(settings.MONGODB_URI, serverSelectionTimeoutMS=6000)
        client.admin.command("ping")
        mongo_manager.client = client
        mongo_manager.db = client[settings.MONGODB_DB_NAME]
        ensure_indexes(mongo_manager.db)
        logger.info("Connected to MongoDB database '%s'", settings.MONGODB_DB_NAME)
    except PyMongoError as exc:
        logger.error("Failed to connect to MongoDB: %s", exc)
        mongo_manager.client = None
        mongo_manager.db = None


def close_mongo_connection() -> None:
    if mongo_manager.client is not None:
        mongo_manager.client.close()
        mongo_manager.client = None
        mongo_manager.db = None
        logger.info("Closed MongoDB connection.")


def ensure_indexes(db: Database) -> None:
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.farms.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.soil_analyses.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.disease_predictions.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.crop_recommendations.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.yield_predictions.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.irrigation_recommendations.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.weather_records.create_index([("user_id", ASCENDING), ("location", ASCENDING), ("fetched_at", DESCENDING)])
    db.market_prices.create_index([("commodity", ASCENDING), ("state", ASCENDING), ("arrival_date", DESCENDING)])
    db.farm_activities.create_index([("user_id", ASCENDING), ("activity_date", DESCENDING)])
    db.notifications.create_index([("user_id", ASCENDING), ("is_read", ASCENDING), ("created_at", DESCENDING)])
    db.assistant_conversations.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.password_resets.create_index([("email", ASCENDING), ("expires_at", ASCENDING)])


def get_db() -> Database:
    if mongo_manager.db is None:
        connect_to_mongo()
    if mongo_manager.db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is unavailable. Verify MONGODB_URI and MongoDB Atlas network access.",
        )
    return mongo_manager.db
