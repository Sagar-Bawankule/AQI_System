"""
Initialize Admin User
Creates a default admin user in the database if none exists
"""
import asyncio
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
import os
from passlib.context import CryptContext
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

async def init_admin():
    """Create default admin user"""
    
    # Connect to MongoDB
    mongodb_url = os.getenv("MONGODB_URL")
    mongodb_db_name = os.getenv("MONGODB_DB_NAME", "AQI_system")
    
    print(f"Connecting to MongoDB Atlas...")
    client = AsyncIOMotorClient(mongodb_url)
    db = client[mongodb_db_name]
    
    try:
        # Check connection
        await client.admin.command('ping')
        print("✓ Successfully connected to MongoDB Atlas")
        
        # Check if admin user already exists
        existing_admin = await db.users.find_one({"username": "admin"})
        
        if existing_admin:
            print("⚠ Admin user already exists")
            print(f"  Username: {existing_admin['username']}")
            print(f"  Email: {existing_admin['email']}")
            return
        
        # Create admin user
        admin_user = {
            "username": "admin",
            "email": "admin@aqisystem.com",
            "full_name": "System Administrator",
            "hashed_password": pwd_context.hash("admin123"),
            "role": "admin",
            "is_active": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        result = await db.users.insert_one(admin_user)
        print("✓ Admin user created successfully!")
        print(f"  Username: admin")
        print(f"  Password: admin123")
        print(f"  Email: admin@aqisystem.com")
        print(f"  User ID: {result.inserted_id}")
        print("\n⚠ IMPORTANT: Change the default password after first login!")
        
    except Exception as e:
        print(f"✗ Error: {e}")
    finally:
        client.close()
        print("\nDatabase connection closed")


if __name__ == "__main__":
    print("=== AQI System - Admin User Initialization ===\n")
    asyncio.run(init_admin())
