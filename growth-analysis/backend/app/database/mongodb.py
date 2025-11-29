from motor.motor_asyncio import AsyncIOMotorClient
from backend.app.config.settings import settings
from backend.app.utils.logger import logger
from typing import Optional

# Global variable to hold the database instance
_db_client: Optional[AsyncIOMotorClient] = None
_database = None

async def connect_to_mongo():
    """Connects to MongoDB and sets the global database instance."""
    global _db_client, _database
    
    if _db_client is not None:
        # Already connected
        return

    try:
        logger.info("Connecting to MongoDB...", uri=settings.MONGO_URI)
        _db_client = AsyncIOMotorClient(
            settings.MONGO_URI,
            serverSelectionTimeoutMS=5000,
            uuidRepresentation="standard"
        )
        
        _database = _db_client[settings.MONGO_DB_NAME]
        
        # Verify connection
        await _db_client.admin.command('ping')
        logger.info("MongoDB connection successful.", db_name=settings.MONGO_DB_NAME)

    except Exception as e:
        logger.error("MongoDB connection failed!", error=str(e))
        _db_client = None
        _database = None
        raise ConnectionError(f"Failed to connect to MongoDB: {e}")

async def close_mongo_connection():
    """Closes the MongoDB connection."""
    global _db_client, _database
    if _db_client:
        _db_client.close()
        logger.info("MongoDB connection closed.")
        _db_client = None
        _database = None

def get_database():
    """Returns the database instance. Returns None if not connected."""
    return _database