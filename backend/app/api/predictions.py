"""
Predictions API Routes
ML model predictions for AQI and health risk
"""
from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from datetime import datetime, timedelta
from typing import List, Optional
import pandas as pd

from ..core.database import Database
from ..core.security import get_current_active_user, require_admin
from ..services.ml_service import ml_service
from ..services.data_processor import data_processor
from ..models.schemas import (
    AQIPrediction,
    HealthRiskPrediction,
    ForecastRequest,
    ForecastResponse
)

router = APIRouter(prefix="/predictions", tags=["Predictions"])


@router.get("/forecast/{city}", response_model=ForecastResponse)
async def get_aqi_forecast(
    city: str,
    hours: int = Query(24, ge=1, le=168, description="Hours ahead to forecast")
):
    """Get AQI forecast for a city"""
    db = Database.get_database()
    
    # Get latest measurements for the city
    latest = await db.processed_data.find_one(
        {"city": city},
        sort=[("timestamp", -1)]
    )
    
    if not latest:
        raise HTTPException(status_code=404, detail=f"No data found for city: {city}")
    
    # Prepare features from latest data
    features = {
        'PM2.5': latest.get('PM2.5', 0),
        'PM10': latest.get('PM10', 0),
        'NO': latest.get('NO', 0),
        'NO2': latest.get('NO2', 0),
        'CO': latest.get('CO', 0),
        'SO2': latest.get('SO2', 0),
        'O3': latest.get('O3', 0),
        'NH3': latest.get('NH3', 0)
    }
    
    try:
        predictions = ml_service.predict_aqi(features, hours_ahead=hours)
        
        forecast_list = [
            AQIPrediction(
                city=city,
                timestamp=datetime.fromisoformat(p['timestamp']),
                predicted_aqi=p['predicted_aqi'],
                predicted_bucket=p['aqi_bucket'],
                confidence=p['confidence'],
                prediction_date=datetime.utcnow(),
                model_version="rf_v1"
            )
            for p in predictions
        ]
        
        return ForecastResponse(
            city=city,
            forecasts=forecast_list,
            generated_at=datetime.utcnow()
        )
    except ValueError as e:
        # If model not trained, return simple persistence forecast
        current_aqi = latest.get('AQI', 100)
        bucket = data_processor._get_aqi_bucket(current_aqi)
        
        forecast_list = [
            AQIPrediction(
                city=city,
                timestamp=datetime.utcnow() + timedelta(hours=h),
                predicted_aqi=current_aqi,
                predicted_bucket=bucket,
                confidence=0.5,
                prediction_date=datetime.utcnow(),
                model_version="persistence"
            )
            for h in range(1, hours + 1)
        ]
        
        return ForecastResponse(
            city=city,
            forecasts=forecast_list,
            generated_at=datetime.utcnow()
        )


@router.get("/health-risk/{city}", response_model=HealthRiskPrediction)
async def get_health_risk(city: str):
    """Get health risk assessment for a city"""
    db = Database.get_database()
    
    # Get latest measurements
    latest = await db.processed_data.find_one(
        {"city": city},
        sort=[("timestamp", -1)]
    )
    
    if not latest:
        raise HTTPException(status_code=404, detail=f"No data found for city: {city}")
    
    # Prepare features
    features = {
        'AQI': latest.get('AQI', 100),
        'PM2.5': latest.get('PM2.5', 0) or 0,
        'PM10': latest.get('PM10', 0) or 0,
        'NO2': latest.get('NO2', 0) or 0,
        'SO2': latest.get('SO2', 0) or 0,
        'CO': latest.get('CO', 0) or 0,
        'O3': latest.get('O3', 0) or 0
    }
    
    result = ml_service.predict_health_risk(features)
    
    return HealthRiskPrediction(
        city=city,
        timestamp=datetime.utcnow(),
        risk_level=result['risk_level'],
        risk_score=result['risk_score'],
        contributing_factors=result['contributing_factors'],
        recommendations=result['recommendations']
    )


@router.post("/train/aqi")
async def train_aqi_model(
    background_tasks: BackgroundTasks,
    model_type: str = Query("random_forest", enum=["random_forest", "linear_regression"]),
    city: Optional[str] = None,
    current_user: dict = Depends(require_admin)
):
    """Train AQI forecasting model (admin only)"""
    db = Database.get_database()
    
    # Build query
    query = {}
    if city:
        query["city"] = city
    
    # Get training data
    cursor = db.processed_data.find(query)
    data = await cursor.to_list(length=500000)
    
    if len(data) < 100:
        raise HTTPException(
            status_code=400, 
            detail="Insufficient data for training. Need at least 100 samples."
        )
    
    df = pd.DataFrame(data)
    
    try:
        metrics = ml_service.train_aqi_model(df, model_type=model_type)
        
        # Log training
        await db.logs.insert_one({
            "type": "model_training",
            "model": "aqi",
            "metrics": metrics,
            "trained_by": current_user["username"],
            "timestamp": datetime.utcnow()
        })
        
        return {
            "message": "AQI model trained successfully",
            "metrics": metrics
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")


@router.post("/train/health")
async def train_health_model(
    background_tasks: BackgroundTasks,
    model_type: str = Query("decision_tree", enum=["decision_tree", "random_forest"]),
    current_user: dict = Depends(require_admin)
):
    """Train health risk classification model (admin only)"""
    db = Database.get_database()
    
    # Get training data
    cursor = db.processed_data.find({})
    data = await cursor.to_list(length=500000)
    
    if len(data) < 100:
        raise HTTPException(
            status_code=400,
            detail="Insufficient data for training. Need at least 100 samples."
        )
    
    df = pd.DataFrame(data)
    
    try:
        metrics = ml_service.train_health_model(df, model_type=model_type)
        
        # Log training
        await db.logs.insert_one({
            "type": "model_training",
            "model": "health_risk",
            "metrics": metrics,
            "trained_by": current_user["username"],
            "timestamp": datetime.utcnow()
        })
        
        return {
            "message": "Health risk model trained successfully",
            "metrics": metrics
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")


@router.get("/model-info")
async def get_model_info():
    """Get information about loaded ML models"""
    return ml_service.get_model_info()


@router.get("/compare-cities")
async def compare_cities(
    cities: str = Query(..., description="Comma-separated list of cities")
):
    """Compare AQI and health risk across multiple cities"""
    city_list = [c.strip() for c in cities.split(",")]
    
    if len(city_list) > 10:
        raise HTTPException(status_code=400, detail="Maximum 10 cities allowed")
    
    db = Database.get_database()
    comparisons = []
    
    for city in city_list:
        latest = await db.processed_data.find_one(
            {"city": city},
            sort=[("timestamp", -1)]
        )
        
        if latest:
            aqi = latest.get('AQI', 0)
            comparisons.append({
                "city": city,
                "aqi": aqi,
                "aqi_bucket": data_processor._get_aqi_bucket(aqi),
                "health_risk": data_processor.get_health_risk(aqi),
                "pm25": latest.get('PM2.5'),
                "pm10": latest.get('PM10'),
                "timestamp": latest.get('timestamp')
            })
    
    # Sort by AQI
    comparisons.sort(key=lambda x: x.get('aqi', 0), reverse=True)
    
    return {"comparisons": comparisons}


@router.get("/alerts")
async def get_active_alerts(
    threshold: int = Query(200, description="AQI threshold for alerts")
):
    """Get cities with AQI above threshold"""
    db = Database.get_database()
    
    # Get latest readings for all cities
    pipeline = [
        {"$sort": {"timestamp": -1}},
        {"$group": {
            "_id": "$city",
            "latest_aqi": {"$first": "$AQI"},
            "timestamp": {"$first": "$timestamp"}
        }},
        {"$match": {"latest_aqi": {"$gte": threshold}}}
    ]
    
    cursor = db.processed_data.aggregate(pipeline)
    alerts = await cursor.to_list(length=100)
    
    alert_list = []
    for a in alerts:
        aqi = a.get('latest_aqi', 0)
        alert_list.append({
            "city": a['_id'],
            "aqi": aqi,
            "aqi_bucket": data_processor._get_aqi_bucket(aqi),
            "health_risk": data_processor.get_health_risk(aqi),
            "recommendations": data_processor.get_health_recommendations(
                data_processor.get_health_risk(aqi)
            ),
            "timestamp": a.get('timestamp')
        })
    
    return {
        "threshold": threshold,
        "alert_count": len(alert_list),
        "alerts": sorted(alert_list, key=lambda x: x['aqi'], reverse=True)
    }
