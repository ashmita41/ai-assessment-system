"""
MongoDB Database Connection and Utilities

This module handles:
1. MongoDB connection establishment
2. Database and collection access
3. Connection health checks
4. Basic CRUD utilities

Why MongoDB?
- Schema-less: Perfect for evolving data structures (evaluation format may change)
- JSON-native: Stores documents as JSON, matches our API responses perfectly
- Scalable: Easy to scale horizontally as data grows
- Fast queries: Built-in indexing for quick lookups

Connection Pattern:
- Single connection instance (singleton pattern)
- Connection pooling handled automatically by PyMongo
- Lazy initialization (connects only when needed)

Usage:
    from app.database import get_database, get_collection
    
    db = get_database()
    tests_collection = get_collection("tests")
"""

from typing import Optional
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.collection import Collection
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

from app.config import get_settings


# ============================================================================
# Global Variables
# ============================================================================
_client: Optional[MongoClient] = None
_database: Optional[Database] = None

# Why global variables?
# - Single connection instance shared across application
# - Avoids creating multiple connections (resource waste)
# - PyMongo handles connection pooling internally


# ============================================================================
# Connection Management
# ============================================================================

def get_mongodb_client() -> MongoClient:
    """
    Get MongoDB client instance (singleton)
    
    Creates a new client only if one doesn't exist.
    PyMongo client is thread-safe and uses connection pooling.
    
    Returns:
        MongoClient: MongoDB client instance
        
    Raises:
        ConnectionFailure: If unable to connect to MongoDB
    """
    global _client
    
    if _client is None:
        settings = get_settings()
        
        try:
            # Create MongoDB client
            # serverSelectionTimeoutMS: How long to wait for server response
            # connectTimeoutMS: How long to wait for initial connection
            _client = MongoClient(
                settings.MONGODB_URI,
                serverSelectionTimeoutMS=5000,  # 5 seconds timeout
                connectTimeoutMS=10000,         # 10 seconds for initial connection
            )
            
            # Test connection by sending a ping
            # This ensures the connection is actually working
            _client.admin.command('ping')
            print(f"✓ Successfully connected to MongoDB")
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            print(f"✗ Failed to connect to MongoDB: {e}")
            raise ConnectionFailure(
                "Unable to connect to MongoDB. Please check:\n"
                "1. MongoDB URI is correct\n"
                "2. Network access is allowed (IP whitelist)\n"
                "3. Credentials are valid"
            )
    
    return _client


def get_database() -> Database:
    """
    Get database instance
    
    Returns the configured database for the application.
    Creates it if it doesn't exist (MongoDB creates databases on first write).
    
    Returns:
        Database: MongoDB database instance
    """
    global _database
    
    if _database is None:
        settings = get_settings()
        client = get_mongodb_client()
        _database = client[settings.DATABASE_NAME]
        print(f"✓ Using database: {settings.DATABASE_NAME}")
    
    return _database


def get_collection(collection_name: str) -> Collection:
    """
    Get a specific collection from the database
    
    Collections in MongoDB are like tables in SQL databases.
    They store documents (similar to rows in SQL).
    
    Args:
        collection_name: Name of the collection
        
    Returns:
        Collection: MongoDB collection instance
        
    Example:
        tests_coll = get_collection("tests")
        test = tests_coll.find_one({"test_id": "test123"})
    """
    db = get_database()
    return db[collection_name]


# ============================================================================
# Collection Names (Constants)
# ============================================================================
# Define collection names as constants to avoid typos and enable auto-completion

COLLECTION_TESTS = "tests"              # Test metadata and question papers
COLLECTION_STUDENTS = "students"        # Student information
COLLECTION_SUBMISSIONS = "submissions"  # Student submission tracking
COLLECTION_EVALUATIONS = "evaluations"  # Evaluation results
COLLECTION_LOGS = "logs"                # Error and activity logs


# ============================================================================
# Health Check
# ============================================================================

def check_database_health() -> bool:
    """
    Check if database connection is healthy
    
    Useful for:
    - Health check endpoints
    - Startup validation
    - Monitoring
    
    Returns:
        bool: True if connection is healthy, False otherwise
    """
    try:
        client = get_mongodb_client()
        # Send ping command to check if server is responsive
        client.admin.command('ping')
        return True
    except Exception as e:
        print(f"✗ Database health check failed: {e}")
        return False


# ============================================================================
# Initialization
# ============================================================================

def initialize_database():
    """
    Initialize database with indexes and constraints
    
    Creates indexes on frequently queried fields to improve performance.
    Indexes are like book indexes - they speed up lookups.
    
    Called during application startup.
    """
    try:
        db = get_database()
        
        # =====================================================================
        # Tests Collection Indexes
        # =====================================================================
        tests_coll = db[COLLECTION_TESTS]
        
        # Index on test_id for quick lookups
        tests_coll.create_index("test_id", unique=True)
        # Why unique? Each test should have a unique identifier
        
        # Index on teacher_id to quickly find all tests by a teacher
        tests_coll.create_index("teacher_id")
        
        # Index on status to filter active/completed tests
        tests_coll.create_index("status")
        
        # =====================================================================
        # Students Collection Indexes
        # =====================================================================
        students_coll = db[COLLECTION_STUDENTS]
        
        # Unique index on student_id
        students_coll.create_index("student_id", unique=True)
        
        # Index on roll_number for quick student lookups
        students_coll.create_index("roll_number")
        
        # =====================================================================
        # Submissions Collection Indexes
        # =====================================================================
        submissions_coll = db[COLLECTION_SUBMISSIONS]
        
        # Unique index on submission_id
        submissions_coll.create_index("submission_id", unique=True)
        
        # Compound index for finding submissions by test and student
        submissions_coll.create_index([("test_id", 1), ("student_id", 1)])
        # Why compound? Often query "get submission for test X by student Y"
        
        # Index on processing_status to find pending submissions
        submissions_coll.create_index("processing_status")
        
        # =====================================================================
        # Evaluations Collection Indexes
        # =====================================================================
        evaluations_coll = db[COLLECTION_EVALUATIONS]
        
        # Unique index on evaluation_id
        evaluations_coll.create_index("evaluation_id", unique=True)
        
        # Compound index for querying evaluations by test and student
        evaluations_coll.create_index([("test_id", 1), ("student_id", 1)])
        
        # Index on teacher_reviewed for finding pending reviews
        evaluations_coll.create_index("teacher_reviewed")
        
        # =====================================================================
        # Logs Collection Indexes
        # =====================================================================
        logs_coll = db[COLLECTION_LOGS]
        
        # Index on timestamp for chronological queries
        logs_coll.create_index("timestamp")
        
        # Index on log_type for filtering errors/warnings
        logs_coll.create_index("log_type")
        
        print(f"✓ Database indexes created successfully")
        
    except Exception as e:
        print(f"✗ Failed to initialize database indexes: {e}")
        # Don't raise - indexes are for optimization, app can still work without them


# ============================================================================
# Cleanup
# ============================================================================

def close_database_connection():
    """
    Close database connection
    
    Should be called during application shutdown to clean up resources.
    """
    global _client, _database
    
    if _client is not None:
        _client.close()
        _client = None
        _database = None
        print(f"✓ Database connection closed")


# ============================================================================
# Utility Functions
# ============================================================================

def generate_unique_id(prefix: str = "") -> str:
    """
    Generate a unique ID for database documents
    
    Uses MongoDB's ObjectId generation to ensure uniqueness.
    
    Args:
        prefix: Optional prefix for the ID (e.g., "test_", "sub_")
        
    Returns:
        str: Unique identifier
        
    Example:
        test_id = generate_unique_id("test_")  # Returns: "test_64a1b2c3d4e5f6..."
    """
    from bson import ObjectId
    return f"{prefix}{str(ObjectId())}"


# ============================================================================
# Module Initialization
# ============================================================================
# Test connection when module is imported
# This ensures configuration is correct before starting the server

print(f"📦 Database module loaded")

