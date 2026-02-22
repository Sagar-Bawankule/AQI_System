"""
Admin API Routes
Admin-only endpoints for system management
"""
from fastapi import APIRouter, HTTPException, Depends, status, Query
from datetime import datetime
from typing import List, Optional
from bson import ObjectId
from pydantic import BaseModel, Field

from ..core.database import Database
from ..core.security import require_admin, get_password_hash
from ..models.schemas import UserResponse, UserCreate

router = APIRouter(prefix="/admin", tags=["Admin"])


# ============== Admin Data Models ==============

class UserUpdateAdmin(BaseModel):
    """Admin schema for updating any user"""
    email: Optional[str] = None
    full_name: Optional[str] = None
    role: Optional[str] = Field(None, pattern="^(admin|user)$")
    is_active: Optional[bool] = None


class UserPasswordReset(BaseModel):
    """Schema for admin password reset"""
    new_password: str = Field(..., min_length=6)


class AQIMeasurementCreate(BaseModel):
    """Schema for creating AQI measurement"""
    city: str
    station_id: Optional[str] = None
    pm25: Optional[float] = Field(None, ge=0)
    pm10: Optional[float] = Field(None, ge=0)
    no2: Optional[float] = Field(None, ge=0)
    co: Optional[float] = Field(None, ge=0)
    o3: Optional[float] = Field(None, ge=0)
    so2: Optional[float] = Field(None, ge=0)
    nh3: Optional[float] = Field(None, ge=0)
    aqi: Optional[float] = Field(None, ge=0)


class AQIMeasurementUpdate(BaseModel):
    """Schema for updating AQI measurement"""
    pm25: Optional[float] = Field(None, ge=0)
    pm10: Optional[float] = Field(None, ge=0)
    no2: Optional[float] = Field(None, ge=0)
    co: Optional[float] = Field(None, ge=0)
    o3: Optional[float] = Field(None, ge=0)
    so2: Optional[float] = Field(None, ge=0)
    nh3: Optional[float] = Field(None, ge=0)
    aqi: Optional[float] = Field(None, ge=0)


class AdminStats(BaseModel):
    """Admin dashboard statistics"""
    total_users: int
    active_users: int
    inactive_users: int
    total_measurements: int
    total_cities: int
    total_stations: int
    recent_logins: int
    data_last_updated: Optional[datetime] = None


# ============== User Management Endpoints ==============

@router.get("/users", response_model=List[UserResponse])
async def get_all_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    role_filter: Optional[str] = None,
    active_filter: Optional[bool] = None,
    current_user: dict = Depends(require_admin)
):
    """Get all users with filtering and pagination"""
    db = Database.get_database()
    
    # Build filter query
    query = {}
    if search:
        query["$or"] = [
            {"username": {"$regex": search, "$options": "i"}},
            {"email": {"$regex": search, "$options": "i"}},
            {"full_name": {"$regex": search, "$options": "i"}}
        ]
    if role_filter:
        query["role"] = role_filter
    if active_filter is not None:
        query["is_active"] = active_filter
    
    cursor = db.users.find(query).sort("created_at", -1).skip(skip).limit(limit)
    users = await cursor.to_list(length=limit)
    
    return [
        UserResponse(
            id=str(user["_id"]),
            username=user["username"],
            email=user["email"],
            full_name=user.get("full_name"),
            role=user.get("role", "user"),
            is_active=user.get("is_active", True),
            created_at=user.get("created_at", datetime.utcnow())
        )
        for user in users
    ]


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user_by_id(
    user_id: str,
    current_user: dict = Depends(require_admin)
):
    """Get specific user by ID"""
    db = Database.get_database()
    
    try:
        user = await db.users.find_one({"_id": ObjectId(user_id)})
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID format"
        )
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return UserResponse(
        id=str(user["_id"]),
        username=user["username"],
        email=user["email"],
        full_name=user.get("full_name"),
        role=user.get("role", "user"),
        is_active=user.get("is_active", True),
        created_at=user.get("created_at", datetime.utcnow())
    )


@router.put("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    user_update: UserUpdateAdmin,
    current_user: dict = Depends(require_admin)
):
    """Update user information (admin only)"""
    db = Database.get_database()
    
    try:
        obj_id = ObjectId(user_id)
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID format"
        )
    
    # Check if user exists
    user = await db.users.find_one({"_id": obj_id})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Prepare update data
    update_data = {}
    if user_update.email is not None:
        # Check if email is unique
        existing = await db.users.find_one({
            "email": user_update.email,
            "_id": {"$ne": obj_id}
        })
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already in use"
            )
        update_data["email"] = user_update.email
    
    if user_update.full_name is not None:
        update_data["full_name"] = user_update.full_name
    if user_update.role is not None:
        update_data["role"] = user_update.role
    if user_update.is_active is not None:
        update_data["is_active"] = user_update.is_active
    
    if update_data:
        update_data["updated_at"] = datetime.utcnow()
        await db.users.update_one(
            {"_id": obj_id},
            {"$set": update_data}
        )
    
    updated_user = await db.users.find_one({"_id": obj_id})
    
    return UserResponse(
        id=str(updated_user["_id"]),
        username=updated_user["username"],
        email=updated_user["email"],
        full_name=updated_user.get("full_name"),
        role=updated_user.get("role", "user"),
        is_active=updated_user.get("is_active", True),
        created_at=updated_user.get("created_at", datetime.utcnow())
    )


@router.post("/users/{user_id}/toggle-status")
async def toggle_user_status(
    user_id: str,
    current_user: dict = Depends(require_admin)
):
    """Activate or deactivate a user"""
    db = Database.get_database()
    
    try:
        obj_id = ObjectId(user_id)
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID format"
        )
    
    # Check if user exists
    user = await db.users.find_one({"_id": obj_id})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Prevent admin from deactivating themselves
    if str(user["_id"]) == str(current_user["_id"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account"
        )
    
    # Toggle status
    new_status = not user.get("is_active", True)
    await db.users.update_one(
        {"_id": obj_id},
        {"$set": {"is_active": new_status, "updated_at": datetime.utcnow()}}
    )
    
    return {
        "message": f"User {'activated' if new_status else 'deactivated'} successfully",
        "is_active": new_status
    }


@router.post("/users/{user_id}/reset-password")
async def reset_user_password(
    user_id: str,
    password_data: UserPasswordReset,
    current_user: dict = Depends(require_admin)
):
    """Reset user password (admin only)"""
    db = Database.get_database()
    
    try:
        obj_id = ObjectId(user_id)
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID format"
        )
    
    # Check if user exists
    user = await db.users.find_one({"_id": obj_id})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Update password
    hashed_password = get_password_hash(password_data.new_password)
    await db.users.update_one(
        {"_id": obj_id},
        {"$set": {"hashed_password": hashed_password, "updated_at": datetime.utcnow()}}
    )
    
    return {"message": "Password reset successfully"}


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    current_user: dict = Depends(require_admin)
):
    """Delete a user (admin only)"""
    db = Database.get_database()
    
    try:
        obj_id = ObjectId(user_id)
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID format"
        )
    
    # Check if user exists
    user = await db.users.find_one({"_id": obj_id})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Prevent admin from deleting themselves
    if str(user["_id"]) == str(current_user["_id"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account"
        )
    
    result = await db.users.delete_one({"_id": obj_id})
    
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return {"message": f"User deleted successfully"}


# ============== AQI Data Management Endpoints ==============

@router.post("/measurements")
async def create_measurement(
    measurement: AQIMeasurementCreate,
    current_user: dict = Depends(require_admin)
):
    """Create a new AQI measurement entry"""
    db = Database.get_database()
    
    measurement_doc = {
        "city": measurement.city,
        "station_id": measurement.station_id,
        "PM2.5": measurement.pm25,
        "PM10": measurement.pm10,
        "NO2": measurement.no2,
        "CO": measurement.co,
        "O3": measurement.o3,
        "SO2": measurement.so2,
        "NH3": measurement.nh3,
        "AQI": measurement.aqi,
        "timestamp": datetime.utcnow(),
        "source": "manual_admin",
        "created_by": current_user["username"]
    }
    
    result = await db.processed_data.insert_one(measurement_doc)
    
    return {
        "message": "Measurement created successfully",
        "id": str(result.inserted_id)
    }


@router.put("/measurements/{measurement_id}")
async def update_measurement(
    measurement_id: str,
    measurement: AQIMeasurementUpdate,
    current_user: dict = Depends(require_admin)
):
    """Update an AQI measurement entry"""
    db = Database.get_database()
    
    try:
        obj_id = ObjectId(measurement_id)
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid measurement ID format"
        )
    
    # Prepare update data
    update_data = {}
    if measurement.pm25 is not None:
        update_data["PM2.5"] = measurement.pm25
    if measurement.pm10 is not None:
        update_data["PM10"] = measurement.pm10
    if measurement.no2 is not None:
        update_data["NO2"] = measurement.no2
    if measurement.co is not None:
        update_data["CO"] = measurement.co
    if measurement.o3 is not None:
        update_data["O3"] = measurement.o3
    if measurement.so2 is not None:
        update_data["SO2"] = measurement.so2
    if measurement.nh3 is not None:
        update_data["NH3"] = measurement.nh3
    if measurement.aqi is not None:
        update_data["AQI"] = measurement.aqi
    
    if update_data:
        update_data["updated_at"] = datetime.utcnow()
        update_data["updated_by"] = current_user["username"]
        
        result = await db.processed_data.update_one(
            {"_id": obj_id},
            {"$set": update_data}
        )
        
        if result.matched_count == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Measurement not found"
            )
    
    return {"message": "Measurement updated successfully"}


@router.delete("/measurements/{measurement_id}")
async def delete_measurement(
    measurement_id: str,
    current_user: dict = Depends(require_admin)
):
    """Delete an AQI measurement entry"""
    db = Database.get_database()
    
    try:
        obj_id = ObjectId(measurement_id)
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid measurement ID format"
        )
    
    result = await db.processed_data.delete_one({"_id": obj_id})
    
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Measurement not found"
        )
    
    return {"message": "Measurement deleted successfully"}


# ============== Admin Dashboard Statistics ==============

@router.get("/stats", response_model=AdminStats)
async def get_admin_stats(current_user: dict = Depends(require_admin)):
    """Get admin dashboard statistics"""
    db = Database.get_database()
    
    # Count users
    total_users = await db.users.count_documents({})
    active_users = await db.users.count_documents({"is_active": True})
    inactive_users = total_users - active_users
    
    # Count measurements
    total_measurements = await db.processed_data.count_documents({})
    
    # Count unique cities
    cities = await db.processed_data.distinct("city")
    total_cities = len(cities)
    
    # Count unique stations
    stations = await db.raw_measurements.distinct("station_id")
    total_stations = len(stations)
    
    # Get last data update time
    latest_data = await db.processed_data.find_one({}, sort=[("timestamp", -1)])
    data_last_updated = latest_data.get("timestamp") if latest_data else None
    
    # Count recent logins (last 24 hours) - placeholder
    recent_logins = 0  # This would require login tracking
    
    return AdminStats(
        total_users=total_users,
        active_users=active_users,
        inactive_users=inactive_users,
        total_measurements=total_measurements,
        total_cities=total_cities,
        total_stations=total_stations,
        recent_logins=recent_logins,
        data_last_updated=data_last_updated
    )
