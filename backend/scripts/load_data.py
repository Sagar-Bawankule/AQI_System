"""
Data Loading Script
Load CSV data into MongoDB
"""
import pandas as pd
from pymongo import MongoClient
from datetime import datetime
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.data_processor import DataProcessor


def load_data_to_mongodb(
    city_csv_path: str = None,
    station_csv_path: str = None,
    stations_csv_path: str = None,
    mongodb_url: str = "mongodb://localhost:27017",
    db_name: str = "AQi_system"
):
    """
    Load CSV data into MongoDB
    """
    print("=" * 50)
    print("AQI System - Data Loading Script")
    print("=" * 50)
    
    # Connect to MongoDB
    try:
        client = MongoClient(mongodb_url)
        db = client[db_name]
        client.admin.command('ping')
        print(f"✓ Connected to MongoDB at {mongodb_url}")
    except Exception as e:
        print(f"✗ Failed to connect to MongoDB: {e}")
        print("\nMake sure MongoDB is running. You can:")
        print("  1. Install MongoDB: https://www.mongodb.com/try/download/community")
        print("  2. Or use MongoDB Atlas for cloud hosting")
        return False
    
    processor = DataProcessor()
    
    # Load city data
    if city_csv_path and os.path.exists(city_csv_path):
        print(f"\n→ Loading city data from {city_csv_path}...")
        try:
            df = pd.read_csv(city_csv_path)
            print(f"  Found {len(df)} records")
            
            # Preprocess
            df = processor.preprocess_city_data(df)
            print(f"  Preprocessed to {len(df)} valid records")
            
            # Convert to records
            records = df.to_dict('records')
            
            # Clear existing data (optional)
            db.processed_data.delete_many({})
            
            # Insert in batches
            batch_size = 10000
            total_inserted = 0
            for i in range(0, len(records), batch_size):
                batch = records[i:i+batch_size]
                db.processed_data.insert_many(batch)
                total_inserted += len(batch)
                print(f"  Inserted {total_inserted}/{len(records)} records...")
            
            print(f"✓ Loaded {len(records)} city records")
        except Exception as e:
            print(f"✗ Error loading city data: {e}")
    
    # Load station data
    if station_csv_path and os.path.exists(station_csv_path):
        print(f"\n→ Loading station data from {station_csv_path}...")
        try:
            # Read in chunks due to large file size
            chunks = pd.read_csv(station_csv_path, chunksize=100000)
            total_records = 0
            
            db.raw_measurements.delete_many({})
            
            for chunk in chunks:
                df = processor.preprocess_station_data(chunk)
                records = df.to_dict('records')
                
                if records:
                    db.raw_measurements.insert_many(records)
                    total_records += len(records)
                    print(f"  Inserted {total_records} station records...")
            
            print(f"✓ Loaded {total_records} station records")
        except Exception as e:
            print(f"✗ Error loading station data: {e}")
    
    # Load stations metadata
    if stations_csv_path and os.path.exists(stations_csv_path):
        print(f"\n→ Loading stations metadata from {stations_csv_path}...")
        try:
            df = pd.read_csv(stations_csv_path)
            df = processor.preprocess_stations_metadata(df)
            records = df.to_dict('records')
            
            db.stations.delete_many({})
            db.stations.insert_many(records)
            
            print(f"✓ Loaded {len(records)} station metadata records")
        except Exception as e:
            print(f"✗ Error loading stations metadata: {e}")
    
    # Create indexes
    print("\n→ Creating database indexes...")
    try:
        db.processed_data.create_index([("timestamp", -1)])
        db.processed_data.create_index([("city", 1), ("timestamp", -1)])
        db.raw_measurements.create_index([("timestamp", -1)])
        db.raw_measurements.create_index([("station_id", 1), ("timestamp", -1)])
        db.stations.create_index([("station_id", 1)], unique=True)
        print("✓ Indexes created")
    except Exception as e:
        print(f"✗ Error creating indexes: {e}")
    
    # Create default admin user
    print("\n→ Creating default admin user...")
    try:
        from app.core.security import get_password_hash
        
        if not db.users.find_one({"username": "admin"}):
            db.users.insert_one({
                "username": "admin",
                "email": "admin@aqi-system.com",
                "hashed_password": get_password_hash("admin123"),
                "role": "admin",
                "is_active": True,
                "created_at": datetime.utcnow()
            })
            print("✓ Default admin user created (username: admin, password: admin123)")
        else:
            print("  Admin user already exists")
    except Exception as e:
        print(f"✗ Error creating admin user: {e}")
    
    # Summary
    print("\n" + "=" * 50)
    print("Summary:")
    print(f"  - Cities in database: {len(db.processed_data.distinct('city'))}")
    print(f"  - Stations in database: {db.stations.count_documents({})}")
    print(f"  - Processed data records: {db.processed_data.count_documents({})}")
    print(f"  - Raw measurements: {db.raw_measurements.count_documents({})}")
    print("=" * 50)
    
    client.close()
    return True


if __name__ == "__main__":
    # Default paths (relative to project root)
    base_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    city_csv = os.path.join(base_path, "city_hour.csv")
    station_csv = os.path.join(base_path, "station_hour.csv")
    stations_csv = os.path.join(base_path, "stations.csv")
    
    print(f"Looking for data files in: {base_path}")
    print(f"  - city_hour.csv: {'Found' if os.path.exists(city_csv) else 'Not found'}")
    print(f"  - station_hour.csv: {'Found' if os.path.exists(station_csv) else 'Not found'}")
    print(f"  - stations.csv: {'Found' if os.path.exists(stations_csv) else 'Not found'}")
    
    from app.core.config import settings
    
    success = load_data_to_mongodb(
        city_csv_path=city_csv,
        station_csv_path=station_csv,
        stations_csv_path=stations_csv,
        mongodb_url=settings.MONGODB_URL,
        db_name=settings.MONGODB_DB_NAME
    )
    
    if success:
        print("\n✓ Data loading completed successfully!")
    else:
        print("\n✗ Data loading failed. Please check the errors above.")
