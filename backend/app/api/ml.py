"""
Advanced ML API Endpoints
Production-grade API for AQI forecasting with detailed metrics
"""
from fastapi import APIRouter, HTTPException, Query, BackgroundTasks
from typing import Dict, List, Any, Optional
from pydantic import BaseModel
from datetime import datetime, timedelta
import pandas as pd
import logging
import asyncio

from ..services.ml_service import ml_service, advanced_ml_service
from ..services.data_processor import data_processor
from ..services.api_fetcher import api_fetcher, APIFetcher
from ..core.database import Database

router = APIRouter(prefix="/ml", tags=["Machine Learning"])
logger = logging.getLogger(__name__)


# ============ DATA COLLECTION ============

@router.post("/collect-data", response_model=Dict[str, Any])
async def collect_training_data(
    iterations: int = Query(1, ge=1, le=50, description="Number of collection rounds")
):
    """
    Collect live AQI data from OpenWeatherMap for all predefined Indian cities
    and save to MongoDB for training purposes.
    
    For better model accuracy, collect data multiple times over different hours/days.
    """
    db = Database.get_database()
    total_collected = 0
    errors = []
    
    for iteration in range(iterations):
        for city_name, (lat, lon) in APIFetcher.INDIAN_CITIES.items():
            try:
                data = await api_fetcher.fetch_openweathermap_current(lat, lon)
                
                if data:
                    owm_aqi = data.get('aqi', 1)
                    indian_aqi = data_processor.convert_owm_to_indian_aqi(
                        owm_aqi, 
                        data.get('pm2_5', 0), 
                        data.get('pm10', 0)
                    )
                    
                    record = {
                        "city": city_name,
                        "latitude": lat,
                        "longitude": lon,
                        "AQI": indian_aqi,
                        "PM2.5": data.get('pm2_5', 0),
                        "PM10": data.get('pm10', 0),
                        "NO2": data.get('no2', 0),
                        "SO2": data.get('so2', 0),
                        "CO": data.get('co', 0),
                        "O3": data.get('o3', 0),
                        "NH3": data.get('nh3', 0),
                        "timestamp": data.get('timestamp', datetime.now()),
                        "source": "openweathermap"
                    }
                    
                    await db.processed_data.insert_one(record)
                    total_collected += 1
                    
            except Exception as e:
                errors.append(f"{city_name}: {str(e)}")
                logger.error(f"Error collecting data for {city_name}: {e}")
        
        # Small delay between iterations
        if iteration < iterations - 1:
            await asyncio.sleep(0.5)
    
    total_count = await db.processed_data.count_documents({})
    
    return {
        "status": "success",
        "message": f"Collected {total_collected} records from {iterations} iteration(s)",
        "collected": total_collected,
        "total_records": total_count,
        "errors": errors[:5] if errors else None,
        "ready_for_training": total_count >= 100,
        "recommendation": "For best accuracy, collect data over multiple hours/days"
    }


# ============ MODEL TRAINING ============

@router.post("/train", response_model=Dict[str, Any])
async def train_model(
    model_type: str = Query(
        "gradient_boosting", 
        description="Model type: gradient_boosting, random_forest, ridge, linear"
    ),
    background_tasks: BackgroundTasks = None
):
    """
    Train the advanced AQI prediction model.
    
    Model types:
    - gradient_boosting: Best for complex patterns (recommended)
    - random_forest: Good all-around performance
    - ridge: Fast, linear model with regularization
    - linear: Simple baseline model
    """
    db = Database.get_database()
    count = await db.processed_data.count_documents({})
    
    if count < 100:
        return {
            "status": "error",
            "message": f"Insufficient data ({count} records). Need at least 100 records.",
            "action": "Click 'Collect Data' button multiple times to gather more data",
            "data_count": count
        }
    
    # Fetch all data
    cursor = db.processed_data.find({})
    data = await cursor.to_list(length=None)
    df = pd.DataFrame(data)
    
    try:
        # Train with advanced service
        metrics = advanced_ml_service.train_model(df, model_type=model_type)
        
        return {
            "status": "success",
            "message": f"Model trained successfully with {metrics['accuracy_grade']} accuracy",
            "metrics": {
                "model_type": metrics['model_type'],
                "test_r2": metrics['test_r2'],
                "test_rmse": metrics['test_rmse'],
                "test_mae": metrics['test_mae'],
                "test_mape": metrics.get('test_mape', 'N/A'),
                "cv_r2": f"{metrics['cv_r2_mean']:.4f} ± {metrics['cv_r2_std']:.4f}",
                "accuracy_grade": metrics['accuracy_grade'],
                "samples_used": metrics['total_samples'],
                "features_count": metrics['features_count']
            },
            "top_features": metrics.get('top_features', {}),
            "trained_at": metrics['trained_at']
        }
        
    except Exception as e:
        logger.error(f"Training failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")


@router.post("/compare-models", response_model=Dict[str, Any])
async def compare_all_models():
    """
    Train and compare all available models to find the best performer.
    
    Returns comparison metrics for:
    - Random Forest
    - Gradient Boosting
    - Ridge Regression
    - Linear Regression
    """
    db = Database.get_database()
    count = await db.processed_data.count_documents({})
    
    if count < 100:
        raise HTTPException(
            status_code=400, 
            detail=f"Need at least 100 records. Currently have {count}."
        )
    
    cursor = db.processed_data.find({})
    data = await cursor.to_list(length=None)
    df = pd.DataFrame(data)
    
    try:
        results = advanced_ml_service.compare_models(df)
        
        return {
            "status": "success",
            "comparison": results,
            "best_model": results.get('best_model', 'N/A'),
            "best_r2": results.get('best_r2', 0),
            "message": f"Best model: {results.get('best_model', 'N/A')} with R² = {results.get('best_r2', 0):.4f}"
        }
        
    except Exception as e:
        logger.error(f"Model comparison failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ============ MODEL STATUS ============

@router.get("/status", response_model=Dict[str, Any])
async def get_model_status():
    """Get comprehensive status of the trained model including accuracy metrics"""
    info = advanced_ml_service.get_model_info()
    
    db = Database.get_database()
    data_count = await db.processed_data.count_documents({})
    
    status = "active" if info.get('model_loaded') else "not_trained"
    
    response = {
        "status": status,
        "data_available": data_count,
        "ready_for_training": data_count >= 100,
        "model_info": info
    }
    
    if 'metrics' in info and info['metrics']:
        metrics = info['metrics']
        response["accuracy"] = {
            "test_r2": metrics.get('test_r2', 0),
            "test_rmse": metrics.get('test_rmse', 0),
            "test_mae": metrics.get('test_mae', 0),
            "accuracy_grade": metrics.get('accuracy_grade', 'Unknown'),
            "model_type": metrics.get('model_type', 'Unknown')
        }
    
    return response


# ============ FORECASTING ============

@router.get("/forecast/{city}", response_model=Dict[str, Any])
async def get_city_forecast(
    city: str, 
    hours: int = Query(24, ge=1, le=168)
):
    """
    Get AQI forecast for a specific city using the trained ML model.
    
    Returns predictions with confidence intervals.
    """
    db = Database.get_database()
    
    # Get latest data for the city
    current_data = await db.processed_data.find_one(
        {"city": city}, 
        sort=[("timestamp", -1)]
    )
    
    if not current_data:
        # Try fetching live data
        live_data = await api_fetcher.fetch_aqi_for_any_city(city)
        if live_data:
            current_data = live_data
        else:
            raise HTTPException(status_code=404, detail=f"No data found for city: {city}")
    
    # Extract features
    features = {
        'PM2.5': float(current_data.get('PM2.5', current_data.get('pm2_5', 0))),
        'PM10': float(current_data.get('PM10', current_data.get('pm10', 0))),
        'NO2': float(current_data.get('NO2', current_data.get('no2', 0))),
        'SO2': float(current_data.get('SO2', current_data.get('so2', 0))),
        'CO': float(current_data.get('CO', current_data.get('co', 0))),
        'O3': float(current_data.get('O3', current_data.get('o3', 0))),
        'NH3': float(current_data.get('NH3', current_data.get('nh3', 0))),
        'AQI': float(current_data.get('AQI', current_data.get('aqi', 100)))
    }
    
    try:
        predictions = advanced_ml_service.predict_aqi(features, hours_ahead=hours)
        
        model_info = advanced_ml_service.get_model_info()
        model_type = model_info.get('model_type', 'Unknown')
        
        accuracy = "Unknown"
        if 'metrics' in model_info and model_info['metrics']:
            accuracy = model_info['metrics'].get('accuracy_grade', 'Unknown')
        
        return {
            "city": city,
            "current_aqi": features['AQI'],
            "forecast": predictions,
            "model_used": model_type,
            "model_accuracy": accuracy,
            "generated_at": datetime.now().isoformat()
        }
        
    except ValueError as e:
        logger.warning(f"Model not trained, using fallback: {e}")
        return {
            "city": city,
            "current_aqi": features['AQI'],
            "forecast": _generate_smart_forecast(hours, features),
            "model_used": "Fallback (Statistical)",
            "model_accuracy": "Limited",
            "message": "Model not trained. Using statistical fallback.",
            "action": "Train a model for better predictions"
        }


def _generate_smart_forecast(hours: int, features: Dict[str, float]) -> List[Dict[str, Any]]:
    """Generate a smarter fallback forecast using statistical methods"""
    import numpy as np
    
    current_aqi = features.get('AQI', 100)
    pm25 = features.get('PM2.5', 50)
    
    forecast = []
    current_time = datetime.now()
    
    for h in range(1, hours + 1):
        future_time = current_time + timedelta(hours=h)
        
        # Apply diurnal pattern (AQI typically higher in morning/evening)
        hour = future_time.hour
        if 7 <= hour <= 10 or 17 <= hour <= 21:
            factor = 1.1  # Rush hour increase
        elif 2 <= hour <= 5:
            factor = 0.9  # Early morning decrease
        else:
            factor = 1.0
        
        # Add some realistic variation
        variation = np.random.normal(0, 5)
        
        # Trend toward mean over time
        mean_aqi = 120  # Typical urban AQI
        weight = min(0.5, h / 48.0)
        predicted = current_aqi * (1 - weight) + mean_aqi * weight
        predicted = predicted * factor + variation
        predicted = max(20, min(500, predicted))
        
        # Confidence decreases with time
        confidence = max(0.3, 0.8 * np.exp(-0.02 * h))
        
        forecast.append({
            'timestamp': future_time.isoformat(),
            'hours_ahead': h,
            'predicted_aqi': round(predicted, 1),
            'aqi_bucket': data_processor._get_aqi_bucket(predicted),
            'confidence': round(confidence, 2),
            'confidence_interval': {
                'low': round(max(0, predicted - 20 * (1 + h/24)), 1),
                'high': round(min(500, predicted + 20 * (1 + h/24)), 1)
            }
        })
    
    return forecast


# ============ DATA MANAGEMENT ============

@router.get("/data-stats", response_model=Dict[str, Any])
async def get_data_statistics():
    """Get statistics about the training data"""
    db = Database.get_database()
    
    total = await db.processed_data.count_documents({})
    
    # Get city distribution
    pipeline = [
        {"$group": {"_id": "$city", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    city_stats = await db.processed_data.aggregate(pipeline).to_list(length=100)
    
    # Get date range
    oldest = await db.processed_data.find_one(sort=[("timestamp", 1)])
    newest = await db.processed_data.find_one(sort=[("timestamp", -1)])
    
    return {
        "total_records": total,
        "cities": {item['_id']: item['count'] for item in city_stats if item['_id']},
        "date_range": {
            "oldest": oldest.get('timestamp').isoformat() if oldest and oldest.get('timestamp') else None,
            "newest": newest.get('timestamp').isoformat() if newest and newest.get('timestamp') else None
        },
        "ready_for_training": total >= 100,
        "recommendation": "For best results, collect data over multiple days at different times"
    }


@router.delete("/clear-data", response_model=Dict[str, Any])
async def clear_training_data():
    """Clear all training data (use with caution!)"""
    db = Database.get_database()
    result = await db.processed_data.delete_many({})
    
    return {
        "status": "success",
        "deleted_count": result.deleted_count,
        "message": "Training data cleared. You'll need to collect new data before training."
    }
