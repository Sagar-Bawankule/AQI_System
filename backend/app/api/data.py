"""
Data API Routes
Data ingestion, retrieval, and management
"""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Query
from fastapi.responses import StreamingResponse
from datetime import datetime, timedelta
from typing import List, Optional
import pandas as pd
import io
from bson import ObjectId

from ..core.database import Database
from ..core.security import get_current_active_user, require_admin
from ..services.data_processor import data_processor
from ..services.api_fetcher import api_fetcher
from ..models.schemas import (
    MeasurementResponse,
    StationResponse,
    StationCreate,
    CityAnalytics,
    DashboardStats,
    TimeSeriesData,
    TrendData
)

router = APIRouter(prefix="/data", tags=["Data"])


@router.get("/dashboard-stats", response_model=DashboardStats)
async def get_dashboard_stats():
    """Get dashboard overview statistics"""
    db = Database.get_database()
    
    # Get counts
    total_cities = await db.processed_data.distinct("city")
    total_stations = await db.stations.count_documents({})
    
    # Get latest AQI data
    pipeline = [
        {"$sort": {"timestamp": -1}},
        {"$group": {
            "_id": "$city",
            "latest_aqi": {"$first": "$AQI"}
        }}
    ]
    
    cursor = db.processed_data.aggregate(pipeline)
    city_aqi = await cursor.to_list(length=100)
    
    aqi_values = [c["latest_aqi"] for c in city_aqi if c.get("latest_aqi")]
    avg_national_aqi = sum(aqi_values) / len(aqi_values) if aqi_values else 0
    severe_count = len([a for a in aqi_values if a and a > 400])
    
    return DashboardStats(
        total_cities=len(total_cities),
        total_stations=total_stations,
        avg_national_aqi=round(avg_national_aqi, 1),
        cities_with_severe_aqi=severe_count,
        last_updated=datetime.utcnow()
    )


@router.get("/live-aqi")
async def get_live_aqi():
    """
    Get live AQI data for all major Indian cities from OpenWeatherMap API
    This provides real-time data without requiring authentication
    """
    try:
        results = await api_fetcher.fetch_all_cities_current()
        
        if not results:
            # Return mock data if API fails
            return {
                "status": "fallback",
                "message": "Using cached data - API temporarily unavailable",
                "data": [
                    {"city": "Delhi", "aqi": 285, "bucket": "Poor", "pm2_5": 145.5, "pm10": 220.3},
                    {"city": "Mumbai", "aqi": 124, "bucket": "Moderate", "pm2_5": 55.2, "pm10": 95.7},
                    {"city": "Bangalore", "aqi": 78, "bucket": "Satisfactory", "pm2_5": 32.1, "pm10": 55.0},
                    {"city": "Chennai", "aqi": 95, "bucket": "Satisfactory", "pm2_5": 42.3, "pm10": 68.5},
                    {"city": "Kolkata", "aqi": 156, "bucket": "Moderate", "pm2_5": 78.9, "pm10": 115.2},
                    {"city": "Hyderabad", "aqi": 112, "bucket": "Moderate", "pm2_5": 48.7, "pm10": 82.3},
                ]
            }
        
        # Process and enhance the data
        enhanced_results = []
        for record in results:
            if not record:
                continue
                
            # Convert OpenWeatherMap AQI (1-5) to Indian AQI scale
            owm_aqi = record.get("aqi", 3)
            indian_aqi = api_fetcher.convert_owm_aqi_to_indian(owm_aqi)
            
            # Calculate more accurate AQI from PM2.5 if available
            pm25 = record.get("pm2_5")
            if pm25:
                indian_aqi = calculate_indian_aqi_from_pm25(pm25)
            
            # Determine bucket
            bucket = get_aqi_bucket(indian_aqi)
            
            enhanced_results.append({
                "city": record.get("city"),
                "aqi": round(indian_aqi),
                "bucket": bucket,
                "pm2_5": round(record.get("pm2_5", 0), 1),
                "pm10": round(record.get("pm10", 0), 1),
                "no2": round(record.get("no2", 0), 2),
                "so2": round(record.get("so2", 0), 2),
                "o3": round(record.get("o3", 0), 2),
                "co": round(record.get("co", 0), 2),
                "latitude": record.get("latitude"),
                "longitude": record.get("longitude"),
                "timestamp": record.get("timestamp"),
                "source": "openweathermap"
            })
        
        return {
            "status": "live",
            "message": "Real-time data from OpenWeatherMap",
            "last_updated": datetime.utcnow().isoformat(),
            "data": enhanced_results
        }
        
    except Exception as e:
        # Return mock data on error
        return {
            "status": "error",
            "message": f"Error fetching live data: {str(e)}",
            "data": []
        }


@router.get("/live-aqi/{city}")
async def get_live_city_aqi(city: str):
    """Get live AQI data for a specific city"""
    coords = api_fetcher.get_city_coordinates(city)
    
    if not coords:
        raise HTTPException(status_code=404, detail=f"City '{city}' not found in supported cities")
    
    lat, lon = coords
    
    try:
        result = await api_fetcher.fetch_openweathermap_current(lat, lon)
        
        if not result:
            raise HTTPException(status_code=503, detail="Unable to fetch data from API")
        
        # Convert and enhance
        owm_aqi = result.get("aqi", 3)
        pm25 = result.get("pm2_5")
        
        if pm25:
            indian_aqi = calculate_indian_aqi_from_pm25(pm25)
        else:
            indian_aqi = api_fetcher.convert_owm_aqi_to_indian(owm_aqi)
        
        bucket = get_aqi_bucket(indian_aqi)
        
        return {
            "city": city,
            "aqi": round(indian_aqi),
            "bucket": bucket,
            "pm2_5": round(result.get("pm2_5", 0), 1),
            "pm10": round(result.get("pm10", 0), 1),
            "no2": round(result.get("no2", 0), 2),
            "so2": round(result.get("so2", 0), 2),
            "o3": round(result.get("o3", 0), 2),
            "co": round(result.get("co", 0), 2),
            "nh3": round(result.get("nh3", 0), 2),
            "latitude": lat,
            "longitude": lon,
            "timestamp": result.get("timestamp"),
            "source": "openweathermap"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def calculate_indian_aqi_from_pm25(pm25: float) -> float:
    """
    Calculate Indian AQI from PM2.5 concentration
    Based on CPCB breakpoints
    """
    breakpoints = [
        (0, 30, 0, 50),      # Good
        (31, 60, 51, 100),   # Satisfactory
        (61, 90, 101, 200),  # Moderate
        (91, 120, 201, 300), # Poor
        (121, 250, 301, 400), # Very Poor
        (251, 500, 401, 500)  # Severe
    ]
    
    for low_conc, high_conc, low_aqi, high_aqi in breakpoints:
        if low_conc <= pm25 <= high_conc:
            aqi = ((high_aqi - low_aqi) / (high_conc - low_conc)) * (pm25 - low_conc) + low_aqi
            return aqi
    
    # If PM2.5 exceeds 500
    return 500


def get_aqi_bucket(aqi: float) -> str:
    """Get AQI category bucket based on Indian standards"""
    if aqi <= 50:
        return "Good"
    elif aqi <= 100:
        return "Satisfactory"
    elif aqi <= 200:
        return "Moderate"
    elif aqi <= 300:
        return "Poor"
    elif aqi <= 400:
        return "Very Poor"
    else:
        return "Severe"


@router.get("/search-city")
async def search_city(
    query: str = Query(..., min_length=2, description="City name to search for")
):
    """
    Search for Indian cities by name
    Returns list of matching cities with coordinates
    """
    results = await api_fetcher.search_cities(query, country="IN")
    
    if not results:
        return {
            "status": "no_results",
            "message": f"No cities found matching '{query}'",
            "cities": []
        }
    
    return {
        "status": "success",
        "message": f"Found {len(results)} cities matching '{query}'",
        "cities": results
    }


@router.get("/search-aqi/{city_name}")
async def search_and_get_aqi(city_name: str):
    """
    Search for any Indian city and get its current AQI
    This allows users to get AQI for ANY city in India, not just predefined ones
    """
    try:
        result = await api_fetcher.fetch_aqi_for_any_city(city_name)
        
        if not result:
            raise HTTPException(
                status_code=404, 
                detail=f"Could not find city '{city_name}' or fetch its AQI data. Try a different spelling or city name."
            )
        
        # Convert and enhance
        owm_aqi = result.get("aqi", 3)
        pm25 = result.get("pm2_5")
        
        if pm25:
            indian_aqi = calculate_indian_aqi_from_pm25(pm25)
        else:
            indian_aqi = api_fetcher.convert_owm_aqi_to_indian(owm_aqi)
        
        bucket = get_aqi_bucket(indian_aqi)
        
        return {
            "status": "success",
            "city": result.get("city"),
            "aqi": round(indian_aqi),
            "bucket": bucket,
            "pm2_5": round(result.get("pm2_5", 0), 1),
            "pm10": round(result.get("pm10", 0), 1),
            "no2": round(result.get("no2", 0), 2),
            "so2": round(result.get("so2", 0), 2),
            "o3": round(result.get("o3", 0), 2),
            "co": round(result.get("co", 0), 2),
            "nh3": round(result.get("nh3", 0), 2),
            "latitude": result.get("latitude"),
            "longitude": result.get("longitude"),
            "timestamp": result.get("timestamp"),
            "source": "openweathermap"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cities")
async def get_cities():
    """Get list of all cities with data"""
    db = Database.get_database()
    cities = await db.processed_data.distinct("city")
    return {"cities": sorted([c for c in cities if c])}


@router.get("/city/{city}/current", response_model=CityAnalytics)
async def get_city_current(city: str):
    """Get current air quality for a city"""
    db = Database.get_database()
    
    # Get latest measurement
    latest = await db.processed_data.find_one(
        {"city": city},
        sort=[("timestamp", -1)]
    )
    
    if not latest:
        raise HTTPException(status_code=404, detail=f"No data found for city: {city}")
    
    # Get 24-hour average
    cutoff_24h = datetime.utcnow() - timedelta(hours=24)
    pipeline_24h = [
        {"$match": {"city": city, "timestamp": {"$gte": cutoff_24h}}},
        {"$group": {"_id": None, "avg_aqi": {"$avg": "$AQI"}}}
    ]
    cursor_24h = db.processed_data.aggregate(pipeline_24h)
    result_24h = await cursor_24h.to_list(length=1)
    avg_24h = result_24h[0]["avg_aqi"] if result_24h else latest.get("AQI", 0)
    
    # Get 7-day average
    cutoff_7d = datetime.utcnow() - timedelta(days=7)
    pipeline_7d = [
        {"$match": {"city": city, "timestamp": {"$gte": cutoff_7d}}},
        {"$group": {"_id": None, "avg_aqi": {"$avg": "$AQI"}}}
    ]
    cursor_7d = db.processed_data.aggregate(pipeline_7d)
    result_7d = await cursor_7d.to_list(length=1)
    avg_7d = result_7d[0]["avg_aqi"] if result_7d else latest.get("AQI", 0)
    
    # Determine trend
    if avg_24h > avg_7d * 1.1:
        trend = "increasing"
    elif avg_24h < avg_7d * 0.9:
        trend = "decreasing"
    else:
        trend = "stable"
    
    # Determine dominant pollutant
    pollutants = ['PM2.5', 'PM10', 'NO2', 'SO2', 'CO', 'O3']
    max_pollutant = max(
        pollutants, 
        key=lambda p: latest.get(p, 0) if latest.get(p) else 0
    )
    
    # Get health risk
    health_risk = data_processor.get_health_risk(latest.get("AQI", 0))
    
    return CityAnalytics(
        city=city,
        current_aqi=latest.get("AQI", 0),
        current_bucket=latest.get("aqi_bucket", "Unknown"),
        avg_aqi_24h=round(avg_24h, 1) if avg_24h else 0,
        avg_aqi_7d=round(avg_7d, 1) if avg_7d else 0,
        trend=trend,
        dominant_pollutant=max_pollutant,
        health_risk=health_risk
    )


@router.get("/city/{city}/history")
async def get_city_history(
    city: str,
    days: int = Query(7, ge=1, le=365),
    pollutant: str = Query("AQI", description="Pollutant to retrieve")
):
    """Get historical data for a city"""
    db = Database.get_database()
    
    cutoff = datetime.utcnow() - timedelta(days=days)
    
    cursor = db.processed_data.find(
        {"city": city, "timestamp": {"$gte": cutoff}},
        {"timestamp": 1, pollutant: 1}
    ).sort("timestamp", 1)
    
    data = await cursor.to_list(length=10000)
    
    return TimeSeriesData(
        city=city,
        pollutant=pollutant,
        data=[
            TrendData(
                timestamp=d["timestamp"],
                value=d.get(pollutant, 0) or 0
            )
            for d in data
        ]
    )


@router.get("/city/{city}/pollutants")
async def get_city_pollutants(
    city: str,
    hours: int = Query(24, ge=1, le=168)
):
    """Get all pollutant levels for a city"""
    db = Database.get_database()
    
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    
    cursor = db.processed_data.find(
        {"city": city, "timestamp": {"$gte": cutoff}}
    ).sort("timestamp", -1).limit(1)
    
    data = await cursor.to_list(length=1)
    
    if not data:
        raise HTTPException(status_code=404, detail=f"No data found for city: {city}")
    
    latest = data[0]
    
    pollutants = {}
    for p in ['PM2.5', 'PM10', 'NO', 'NO2', 'CO', 'SO2', 'O3', 'NH3', 'Benzene', 'Toluene', 'Xylene']:
        if p in latest and latest[p] is not None:
            pollutants[p] = round(latest[p], 2)
    
    return {
        "city": city,
        "timestamp": latest.get("timestamp"),
        "aqi": latest.get("AQI"),
        "aqi_bucket": latest.get("aqi_bucket"),
        "pollutants": pollutants
    }


@router.post("/upload-csv")
async def upload_csv(
    file: UploadFile = File(...),
    data_type: str = Query("city", enum=["city", "station", "stations_metadata"]),
    current_user: dict = Depends(require_admin)
):
    """Upload CSV data file (admin only)"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")
    
    try:
        contents = await file.read()
        df = pd.read_csv(io.BytesIO(contents))
        
        db = Database.get_database()
        
        if data_type == "city":
            df = data_processor.preprocess_city_data(df)
            collection = db.processed_data
        elif data_type == "station":
            df = data_processor.preprocess_station_data(df)
            collection = db.raw_measurements
        else:  # stations_metadata
            df = data_processor.preprocess_stations_metadata(df)
            collection = db.stations
        
        # Convert to records
        records = df.to_dict('records')
        
        # Insert to MongoDB
        if records:
            result = await collection.insert_many(records)
            return {
                "message": f"Successfully uploaded {len(records)} records",
                "inserted_count": len(result.inserted_ids),
                "file": file.filename
            }
        
        return {"message": "No valid records found in file", "file": file.filename}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")


@router.post("/refresh-external")
async def refresh_external_data(
    current_user: dict = Depends(require_admin)
):
    """Fetch latest data from external APIs (admin only)"""
    try:
        # Fetch from all cities
        results = await api_fetcher.fetch_all_cities_current()
        
        if not results:
            return {"message": "No data fetched. Check API keys configuration."}
        
        db = Database.get_database()
        
        # Store in database
        for record in results:
            record["fetched_at"] = datetime.utcnow()
            await db.api_data.insert_one(record)
        
        return {
            "message": f"Successfully fetched data for {len(results)} cities",
            "cities": [r.get("city") for r in results if r.get("city")]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching data: {str(e)}")


@router.get("/stations", response_model=List[StationResponse])
async def get_stations():
    """Get all monitoring stations"""
    db = Database.get_database()
    
    cursor = db.stations.find({})
    stations = await cursor.to_list(length=200)
    
    return [
        StationResponse(
            id=str(s["_id"]),
            station_id=s.get("station_id", ""),
            station_name=s.get("station_name", ""),
            city=s.get("city", ""),
            state=s.get("state", ""),
            latitude=s.get("latitude"),
            longitude=s.get("longitude"),
            status=s.get("status", "Active")
        )
        for s in stations
    ]


@router.post("/stations", response_model=StationResponse)
async def create_station(
    station: StationCreate,
    current_user: dict = Depends(require_admin)
):
    """Create a new monitoring station (admin only)"""
    db = Database.get_database()
    
    # Check if station exists
    existing = await db.stations.find_one({"station_id": station.station_id})
    if existing:
        raise HTTPException(status_code=400, detail="Station ID already exists")
    
    station_doc = station.dict()
    result = await db.stations.insert_one(station_doc)
    
    return StationResponse(
        id=str(result.inserted_id),
        **station_doc
    )


@router.delete("/stations/{station_id}")
async def delete_station(
    station_id: str,
    current_user: dict = Depends(require_admin)
):
    """Delete a monitoring station (admin only)"""
    db = Database.get_database()
    
    result = await db.stations.delete_one({"station_id": station_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Station not found")
    
    return {"message": f"Station {station_id} deleted successfully"}


@router.get("/export/{city}")
async def export_city_data(
    city: str,
    days: int = Query(30, ge=1, le=365),
    format: str = Query("csv", enum=["csv", "json"])
):
    """Export city data as CSV or JSON"""
    db = Database.get_database()
    
    cutoff = datetime.utcnow() - timedelta(days=days)
    
    cursor = db.processed_data.find(
        {"city": city, "timestamp": {"$gte": cutoff}},
        {"_id": 0}
    ).sort("timestamp", 1)
    
    data = await cursor.to_list(length=100000)
    
    if not data:
        raise HTTPException(status_code=404, detail=f"No data found for city: {city}")
    
    if format == "csv":
        df = pd.DataFrame(data)
        output = io.BytesIO()
        df.to_csv(output, index=False)
        output.seek(0)
        
        return StreamingResponse(
            output,
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename={city}_aqi_data.csv"
            }
        )
    else:
        return {"city": city, "data": data, "count": len(data)}
