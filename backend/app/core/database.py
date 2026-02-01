"""
MongoDB Database Connection
Handles connection to MongoDB and provides database client
"""
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
from typing import Optional
import logging

from .config import settings

logger = logging.getLogger(__name__)


class Database:
    """MongoDB Database Manager"""
    
    client: Optional[AsyncIOMotorClient] = None
    sync_client: Optional[MongoClient] = None
    
    @classmethod
    async def connect(cls):
        """Connect to MongoDB"""
        try:
            cls.client = AsyncIOMotorClient(settings.MONGODB_URL)
            cls.sync_client = MongoClient(settings.MONGODB_URL)
            
            # Test connection
            await cls.client.admin.command('ping')
            logger.info(f"Connected to MongoDB at {settings.MONGODB_URL}")
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise e
    
    @classmethod
    async def disconnect(cls):
        """Disconnect from MongoDB"""
        if cls.client:
            cls.client.close()
            logger.info("Disconnected from MongoDB")
    
    @classmethod
    def get_database(cls):
        """Get the database instance"""
        if cls.client is None:
            raise RuntimeError("Database not connected. Call connect() first.")
        return cls.client[settings.MONGODB_DB_NAME]
    
    @classmethod
    def get_sync_database(cls):
        """Get synchronous database instance (for ML operations)"""
        if cls.sync_client is None:
            cls.sync_client = MongoClient(settings.MONGODB_URL)
        return cls.sync_client[settings.MONGODB_DB_NAME]
    
    @classmethod
    async def create_indexes(cls):
        """Create database indexes for better query performance"""
        db = cls.get_database()
        
        # Raw measurements indexes
        await db.raw_measurements.create_index([("timestamp", -1)])
        await db.raw_measurements.create_index([("station_id", 1), ("timestamp", -1)])
        await db.raw_measurements.create_index([("city", 1), ("timestamp", -1)])
        
        # Processed data indexes
        await db.processed_data.create_index([("timestamp", -1)])
        await db.processed_data.create_index([("city", 1), ("timestamp", -1)])
        
        # Predictions indexes
        await db.predictions.create_index([("timestamp", -1)])
        await db.predictions.create_index([("city", 1), ("prediction_date", -1)])
        
        # Users indexes
        await db.users.create_index([("email", 1)], unique=True)
        await db.users.create_index([("username", 1)], unique=True)
        
        logger.info("Database indexes created successfully")


# Dependency for FastAPI
async def get_db():
    """FastAPI dependency for database access"""
    return Database.get_database()


# Collection names
COLLECTIONS = {
    "raw_measurements": "raw_measurements",
    "processed_data": "processed_data",
    "predictions": "predictions",
    "users": "users",
    "config": "config",
    "logs": "logs",
    "stations": "stations",
    "cities": "cities"
}
