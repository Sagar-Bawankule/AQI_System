"""
Health Risk Assessment API
Endpoints for personalized health risk prediction based on AQI and user profile
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
from ..models.schemas import HealthRiskRequest, HealthRiskResponse, HealthCondition
from ..services.health_risk_service import health_predictor
from ..core.security import get_current_active_user
from ..core.database import Database
import httpx
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["Health"])


async def get_aqi_for_location(location: str) -> dict:
    """
    Fetch real-time AQI data for a location.
    Uses the internal data API or external sources.
    """
    try:
        # First try to get from our database
        db = Database.get_database()
        
        # Search for city in our data (case-insensitive)
        city_data = await db.measurements.find_one(
            {"City": {"$regex": f"^{location}$", "$options": "i"}},
            sort=[("Datetime", -1)]
        )
        
        if city_data:
            return {
                "aqi": city_data.get("AQI", 150),
                "pm2_5": city_data.get("PM2.5", 50),
                "pm10": city_data.get("PM10", 80),
                "no2": city_data.get("NO2", 30),
                "so2": city_data.get("SO2", 10),
                "o3": city_data.get("O3", 25),
                "source": "database"
            }
        
        # Try to find similar city names
        similar_cities = await db.measurements.distinct("City")
        matching_city = None
        for city in similar_cities:
            if location.lower() in city.lower() or city.lower() in location.lower():
                matching_city = city
                break
        
        if matching_city:
            city_data = await db.measurements.find_one(
                {"City": matching_city},
                sort=[("Datetime", -1)]
            )
            if city_data:
                return {
                    "aqi": city_data.get("AQI", 150),
                    "pm2_5": city_data.get("PM2.5", 50),
                    "pm10": city_data.get("PM10", 80),
                    "no2": city_data.get("NO2", 30),
                    "so2": city_data.get("SO2", 10),
                    "o3": city_data.get("O3", 25),
                    "source": "database"
                }
        
        # If no data found, try external API
        # For now, return average AQI based on typical Indian city levels
        logger.warning(f"No AQI data found for {location}, using estimated values")
        
        # Estimate based on common city pollution levels
        estimated_aqi = 120  # Default moderate-high for Indian cities
        if any(city in location.lower() for city in ['delhi', 'ncr', 'gurgaon', 'noida']):
            estimated_aqi = 180
        elif any(city in location.lower() for city in ['mumbai', 'pune', 'chennai']):
            estimated_aqi = 100
        elif any(city in location.lower() for city in ['bangalore', 'bengaluru', 'hyderabad']):
            estimated_aqi = 80
        
        return {
            "aqi": estimated_aqi,
            "pm2_5": estimated_aqi * 0.4,
            "pm10": estimated_aqi * 0.8,
            "no2": 35,
            "so2": 12,
            "o3": 30,
            "source": "estimated"
        }
        
    except Exception as e:
        logger.error(f"Error fetching AQI for {location}: {e}")
        return {
            "aqi": 100,
            "pm2_5": 40,
            "pm10": 70,
            "no2": 30,
            "so2": 10,
            "o3": 25,
            "source": "fallback"
        }


@router.post("/risk-assessment", response_model=HealthRiskResponse)
async def assess_health_risk(
    request: HealthRiskRequest,
    current_user: dict = Depends(get_current_active_user)
):
    """
    Assess health risk based on location AQI and user profile.
    Requires authentication.
    """
    try:
        # Fetch real-time AQI for user's location
        aqi_data = await get_aqi_for_location(request.location)
        
        logger.info(f"AQI data for {request.location}: {aqi_data}")
        
        # Get health conditions as list of strings
        health_conditions_list = None
        if request.health_conditions:
            health_conditions_list = [hc.value if hasattr(hc, 'value') else str(hc) for hc in request.health_conditions]
        
        # Predict health risk
        risk_data = health_predictor.predict_health_risk(
            aqi=aqi_data['aqi'],
            pm25=aqi_data.get('pm2_5', 0),
            pm10=aqi_data.get('pm10', 0),
            no2=aqi_data.get('no2', 0),
            so2=aqi_data.get('so2', 0),
            o3=aqi_data.get('o3', 0),
            age=request.age,
            health_conditions=health_conditions_list,
            is_smoker=request.is_smoker or False
        )
        
        return HealthRiskResponse(
            risk_level=risk_data['risk_level'],
            risk_score=risk_data['risk_score'],
            aqi=aqi_data['aqi'],
            location=request.location,
            recommendations=risk_data['recommendations'],
            alert_message=risk_data.get('alert_message')
        )
        
    except Exception as e:
        logger.error(f"Error assessing health risk: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/my-risk")
async def get_my_health_risk(current_user: dict = Depends(get_current_active_user)):
    """
    Get health risk assessment for the logged-in user based on their profile.
    Uses user's stored location and health conditions.
    """
    try:
        # Get user's health profile from their record
        location = current_user.get("location", "Delhi")
        age = current_user.get("age")
        health_conditions = current_user.get("health_conditions", ["None"])
        is_smoker = current_user.get("is_smoker", False)
        
        # Fetch AQI for user's location
        aqi_data = await get_aqi_for_location(location)
        
        # Predict health risk
        risk_data = health_predictor.predict_health_risk(
            aqi=aqi_data['aqi'],
            pm25=aqi_data.get('pm2_5', 0),
            pm10=aqi_data.get('pm10', 0),
            no2=aqi_data.get('no2', 0),
            so2=aqi_data.get('so2', 0),
            o3=aqi_data.get('o3', 0),
            age=age,
            health_conditions=health_conditions,
            is_smoker=is_smoker
        )
        
        return {
            "user": current_user.get("username"),
            "location": location,
            "aqi": aqi_data['aqi'],
            "aqi_source": aqi_data.get('source', 'unknown'),
            "risk_level": risk_data['risk_level'],
            "risk_score": risk_data['risk_score'],
            "recommendations": risk_data['recommendations'],
            "alert_message": risk_data.get('alert_message'),
            "should_notify": risk_data.get('should_notify', False),
            "health_profile": {
                "age": age,
                "conditions": health_conditions,
                "is_smoker": is_smoker
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting user health risk: {e}")
        raise HTTPException(status_code=500, detail=str(e))
