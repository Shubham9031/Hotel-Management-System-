import os
import logging
from pymongo import MongoClient, ASCENDING
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017")
DB_NAME = os.getenv("DB_NAME", "hotel_management_db")

_client = None
_db = None

logger = logging.getLogger(__name__)

def get_client():
    global _client
    if _client is None:
        try:
            _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2500)
            # Test connection
            _client.admin.command('ping')
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB at {MONGO_URI}: {e}")
            _client = None
            raise
    return _client

def get_db():
    global _db
    if _db is None:
        client = get_client()
        _db = client[DB_NAME]
    return _db

def check_connection():
    """Returns True if MongoDB is reachable, False otherwise."""
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=1500)
        client.admin.command('ping')
        return True
    except Exception:
        return False

def init_indexes():
    """Initialize necessary MongoDB collections and unique/compound indexes."""
    try:
        db = get_db()
        # Unique index on users.email
        db.users.create_index([("email", ASCENDING)], unique=True)
        # Unique index on rooms.room_number
        db.rooms.create_index([("room_number", ASCENDING)], unique=True)
        # Index on bookings
        db.bookings.create_index([("booking_id", ASCENDING)], unique=True)
        db.bookings.create_index([("room_id", ASCENDING)])
        db.bookings.create_index([("guest_id", ASCENDING)])
        db.bookings.create_index([("check_in", ASCENDING), ("check_out", ASCENDING)])
        # Invoices index
        db.invoices.create_index([("invoice_number", ASCENDING)], unique=True)
        db.invoices.create_index([("booking_id", ASCENDING)])
        # Housekeeping index
        db.housekeeping_tasks.create_index([("room_id", ASCENDING)])
        db.housekeeping_tasks.create_index([("status", ASCENDING)])
        # Guests index
        db.guests.create_index([("email", ASCENDING)])
        db.guests.create_index([("phone", ASCENDING)])
        return True
    except Exception as e:
        logger.error(f"Error initializing indexes: {e}")
        return False
