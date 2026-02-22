# Health-Aware AQI System Implementation Guide

## Overview
This document outlines the implementation of health-aware features for the AQI Monitoring System, including personalized health risk predictions based on user health profiles and real-time desktop notifications.

## ✅ Completed Steps

### 1. Backend Schema Updates
**File**: `backend/app/models/schemas.py`
- ✅ Added `HealthCondition` enum (Asthma, Heart Disease, Lung Issues, Diabetes, COPD, Bronchitis)
- ✅ Enhanced `UserCreate` with health parameters:
  - `location`: City/Area/Pincode  
  - `age`: User's age (1-120)
  - `health_conditions`: List of health conditions
  - `is_smoker`: Boolean for smoking status
- ✅ Updated `UserResponse` to include health parameters
- ✅ Created `HealthRiskRequest` and `HealthRiskResponse` schemas

### 2. ML Health Risk Prediction Service
**File**: `backend/app/services/health_risk_service.py`
- ✅ Created `HealthRiskPredictor` class using RandomForestClassifier
- ✅ Trains on `air_quality_health_impact_data.csv` dataset
- ✅ Features: AQI, PM2.5, PM10, NO2, SO2, O3, Temperature, Humidity, WindSpeed
- ✅ Personalizes risk based on:
  - Age (children <18 and elderly >65 have 1.3x risk multiplier)
  - Health conditions (e.g., Asthma: 1.4x multiplier)
  - Smoking status (1.25x multiplier)
- ✅ Returns risk levels: Low, Moderate, High, Severe
- ✅ Generates personalized recommendations

## 🔄 Implementation Steps (In Progress)

### 3. Backend - Update Auth & Health API

#### A. Update User Registration (`backend/app/api/auth.py`)
```python
# Remove admin-only restriction from registration
@router.post("/register", response_model=UserResponse)
async def register_user(user_data: UserCreate):
    """Register a new user with health parameters"""
    db = Database.get_database()
    
    # Existing validation...
    
    # Store user document with health fields
    user_doc = {
        "username": user_data.username,
        "email": user_data.email,
        "full_name": user_data.full_name,
        "hashed_password": get_password_hash(user_data.password),
        "role": user_data.role.value,
        "is_active": True,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        # Health parameters
        "location": user_data.location,
        "age": user_data.age,
        "health_conditions": [hc.value for hc in user_data.health_conditions] if user_data.health_conditions else ["None"],
        "is_smoker": user_data.is_smoker or False
    }
    
    result = await db.users.insert_one(user_doc)
    # ... return user
```

#### B. Create Health Risk Endpoint (`backend/app/api/health.py`)
```python
from fastapi import APIRouter, Depends, HTTPException
from ..models.schemas import HealthRiskRequest, HealthRiskResponse
from ..services.health_risk_service import health_predictor
from ..api.data import get_live_aqi  # Import existing AQI fetcher

router = APIRouter(prefix="/health", tags=["Health"])

@router.post("/risk-assessment", response_model=HealthRiskResponse)
async def assess_health_risk(request: HealthRiskRequest):
    """Assess health risk based on location AQI and user profile"""
    
    # Fetch real-time AQI for user's location
    aqi_data = await get_live_aqi_for_location(request.location)
    
    # Predict health risk
    risk_data = health_predictor.predict_health_risk(
        aqi=aqi_data['aqi'],
        pm25=aqi_data['pm2_5'],
        pm10=aqi_data['pm10'],
        no2=aqi_data.get('no2', 0),
        so2=aqi_data.get('so2', 0),
        o3=aqi_data.get('o3', 0),
        age=request.age,
        health_conditions=[hc.value for hc in request.health_conditions] if request.health_conditions else None,
        is_smoker=request.is_smoker
    )
    
    return HealthRiskResponse(
        risk_level=risk_data['risk_level'],
        risk_score=risk_data['risk_score'],
        aqi=aqi_data['aqi'],
        location=request.location,
        recommendations=risk_data['recommendations'],
        alert_message=risk_data.get('alert_message')
    )
```

#### C. Register Health Router in `main.py`
```python
from app.api import health
app.include_router(health.router, prefix="/api")
```

### 4. Frontend - Enhanced Navbar with Auth

**File**: `frontend/src/components/layout/Navbar.tsx`

```typescript
"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

export function Navbar() {
    const [isAuthenticated, setIsAuthenticated] = useState(false);
    const [user, setUser] = useState<any>(null);
    const router = useRouter();
    
    useEffect(() => {
        // Check authentication status
        const token = localStorage.getItem("token");
        const userData = localStorage.getItem("user");
        if (token && userData) {
            setIsAuthenticated(true);
            setUser(JSON.parse(userData));
        }
    }, []);
    
    const handleLogout = () => {
        localStorage.removeItem("token");
        localStorage.removeItem("user");
        setIsAuthenticated(false);
        setUser(null);
        router.push("/");
    };
    
    return (
        <nav>
            {/* Existing nav content... */}
            
            {/* Right side - Auth buttons */}
            <div className="flex items-center gap-2">
                {/* Theme Toggle (existing) */}
                
                {!isAuthenticated ? (
                    <>
                        <Link href="/login">
                            <button className="px-4 py-2 rounded-lg text-sm font-medium text-foreground hover:bg-muted transition-colors">
                                Login
                            </button>
                        </Link>
                        <Link href="/register">
                            <button className="px-4 py-2 rounded-lg text-sm font-medium bg-gradient-to-r from-primary to-purple-500 text-white hover:shadow-lg hover:shadow-primary/30 transition-all">
                                Register
                            </button>
                        </Link>
                    </>
                ) : (
                    <>
                        <div className="px-3 py-1 rounded-full bg-primary/10 text-sm">
                            {user?.username}
                        </div>
                        <button
                            onClick={handleLogout}
                            className="px-4 py-2 rounded-lg text-sm font-medium text-foreground hover:bg-muted transition-colors"
                        >
                            Logout
                        </button>
                    </>
                )}
                
                {/* Mobile menu button (existing) */}
            </div>
        </nav>
    );
}
```

### 5. Frontend - Extended Registration Form

**File**: `frontend/src/app/register/page.tsx`

```typescript
"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

const healthConditions = [
    "None", "Asthma", "Heart Disease", "Lung Issues", "Diabetes", "COPD", "Bronchitis"
];

export default function RegisterPage() {
    const router = useRouter();
    const [formData, setFormData] = useState({
        username: "",
        email: "",
        password: "",
        full_name: "",
        location: "",
        age: "",
        health_conditions: ["None"],
        is_smoker: false
    });
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);
    
    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        setError("");
        
        try {
            const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/auth/register`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    ...formData,
                    age: formData.age ? parseInt(formData.age) : null
                })
            });
            
            if (!response.ok) {
                const data = await response.json();
                throw new Error(data.detail || "Registration failed");
            }
            
            // Auto-login after registration
            const loginResponse = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/auth/login`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    username: formData.username,
                    password: formData.password
                })
            });
            
            const loginData = await loginResponse.json();
            localStorage.setItem("token", loginData.access_token);
            localStorage.setItem("user", JSON.stringify(loginData.user));
            
            router.push("/");
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };
    
    return (
        <div className="min-h-screen gradient-mesh flex items-center justify-center p-4">
            <div className="glass rounded-2xl p-8 max-w-2xl w-full">
                <h1 className="text-3xl font-bold gradient-text mb-6">Create Account</h1>
                
                <form onSubmit={handleSubmit} className="space-y-4">
                    {/* Basic Info */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <input type="text" placeholder="Username" required
                            className="input-field" value={formData.username}
                            onChange={(e) => setFormData({...formData, username: e.target.value})} />
                        <input type="email" placeholder="Email" required
                            className="input-field" value={formData.email}
                            onChange={(e) => setFormData({...formData, email: e.target.value})} />
                    </div>
                    
                    <input type="password" placeholder="Password (min 6 characters)" required
                        className="input-field" value={formData.password}
                        onChange={(e) => setFormData({...formData, password: e.target.value})} />
                    
                    <input type="text" placeholder="Full Name (optional)"
                        className="input-field" value={formData.full_name}
                        onChange={(e) => setFormData({...formData, full_name: e.target.value})} />
                    
                    {/* Health Parameters */}
                    <div className="border-t border-border pt-4 mt-6">
                        <h3 className="font-semibold mb-3">Health Information (for personalized alerts)</h3>
                        
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <input type="text" placeholder="Location (City/Area)" required
                                className="input-field" value={formData.location}
                                onChange={(e) => setFormData({...formData, location: e.target.value})} />
                            <input type="number" placeholder="Age (optional)" min="1" max="120"
                                className="input-field" value={formData.age}
                                onChange={(e) => setFormData({...formData, age: e.target.value})} />
                        </div>
                        
                        <div className="mt-4">
                            <label className="block text-sm font-medium mb-2">Health Conditions</label>
                            <div className="grid grid-cols-2 gap-2">
                                {healthConditions.map(condition => (
                                    <label key={condition} className="flex items-center gap-2 p-2 rounded-lg hover:bg-muted cursor-pointer">
                                        <input type="checkbox"
                                            checked={formData.health_conditions.includes(condition)}
                                            onChange={(e) => {
                                                const newConditions = e.target.checked
                                                    ? [...formData.health_conditions.filter(c => c !== "None"), condition]
                                                    : formData.health_conditions.filter(c => c !== condition);
                                                setFormData({...formData, health_conditions: newConditions.length ? newConditions : ["None"]});
                                            }} />
                                        <span className="text-sm">{condition}</span>
                                    </label>
                                ))}
                            </div>
                        </div>
                        
                        <label className="flex items-center gap-2 mt-4 p-3 rounded-lg bg-muted cursor-pointer">
                            <input type="checkbox"
                                checked={formData.is_smoker}
                                onChange={(e) => setFormData({...formData, is_smoker: e.target.checked})} />
                            <span className="text-sm font-medium">I am a smoker</span>
                        </label>
                    </div>
                    
                    {error && <div className="text-red-500 text-sm">{error}</div>}
                    
                    <button type="submit" disabled={loading}
                        className="w-full btn-premium px-6 py-3 rounded-xl bg-gradient-to-r from-primary to-purple-500 text-white font-semibold hover:shadow-lg transition-all">
                        {loading ? "Creating Account..." : "Register"}
                    </button>
                </form>
                
                <p className="text-center text-sm text-muted-foreground mt-4">
                    Already have an account? <Link href="/login" className="text-primary hover:underline">Login</Link>
                </p>
            </div>
        </div>
    );
}
```

### 6. Health Notification Service

**File**: `frontend/src/services/notificationService.ts`

```typescript
export class NotificationService {
    private static hasPermission = false;
    
    static async requestPermission(): Promise<boolean> {
        if (!("Notification" in window)) {
            console.warn("This browser does not support notifications");
            return false;
        }
        
        if (Notification.permission === "granted") {
            this.hasPermission = true;
            return true;
        }
        
        if (Notification.permission !== "denied") {
            const permission = await Notification.requestPermission();
            this.hasPermission = permission === "granted";
            return this.hasPermission;
        }
        
        return false;
    }
    
    static async showHealthAlert(message: string, aqi: number, riskLevel: string) {
        if (!this.hasPermission) {
            await this.requestPermission();
        }
        
        if (this.hasPermission) {
            const icon = riskLevel === "Severe" ? "🚨" : riskLevel === "High" ? "⚠️" : "ℹ️";
            
            new Notification(`${icon} AQI Health Alert`, {
                body: message,
                icon: "/icon-192x192.png",
                badge: "/badge-72x72.png",
                tag: "aqi-health-alert",
                requireInteraction: riskLevel === "Severe"
            });
        }
    }
}
```

### 7. Enhanced Dashboard with Health Monitoring

**File**: `frontend/src/app/page.tsx` - Add this effect

```typescript
useEffect(() => {
    const checkHealthRisk = async () => {
        const user = localStorage.getItem("user");
        if (!user) return;
        
        const userData = JSON.parse(user);
        if (!userData.location) return;
        
        try {
            const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/health/risk-assessment`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    location: userData.location,
                    age: userData.age,
                    health_conditions: userData.health_conditions,
                    is_smoker: userData.is_smoker
                })
            });
            
            const riskData = await response.json();
            
            // Show notification if high risk
            if (riskData.alert_message && (riskData.risk_level === "High" || riskData.risk_level === "Severe")) {
                NotificationService.showHealthAlert(
                    riskData.alert_message,
                    riskData.aqi,
                    riskData.risk_level
                );
            }
            
            // Store risk data for display
            setHealthRisk(riskData);
        } catch (error) {
            console.error("Error fetching health risk:", error);
        }
    };
    
    // Check on mount and every 30 minutes
    checkHealthRisk();
    const interval = setInterval(checkHealthRisk, 30 * 60 * 1000);
    return () => clearInterval(interval);
}, []);
```

## Testing Checklist

- [ ] Backend: Test user registration with health parameters
- [ ] Backend: Test health risk assessment API
- [ ] Backend: Verify ML model training/loading
- [ ] Frontend: Test registration form with all health fields
- [ ] Frontend: Test login/logout flow
- [ ] Frontend: Verify navbar auth state updates
- [ ] Frontend: Test notification permissions
- [ ] Frontend: Verify health alerts trigger correctly
- [ ] Integration: Test end-to-end flow from registration to health alert

## Database Schema

Users collection will have:
```json
{
    "_id": ObjectId,
    "username": "john_doe",
    "email": "john@example.com",
    "hashed_password": "...",
    "role": "user",
    "is_active": true,
    "location": "Mumbai",
    "age": 35,
    "health_conditions": ["Asthma"],
    "is_smoker": false,
    "created_at": ISODate,
    "updated_at": ISODate
}
```

## Files Modified/Created

### Backend
- ✅ `app/models/schemas.py` - Enhanced user models
- ✅ `app/services/health_risk_service.py` - ML prediction service
- ⏳ `app/api/auth.py` - Update registration
- ⏳ `app/api/health.py` - New health risk API
- ⏳ `main.py` - Register health router

### Frontend
- ⏳ `src/components/layout/Navbar.tsx` - Add auth buttons
- ⏳ `src/app/register/page.tsx` - Extended registration form
- ⏳ `src/services/notificationService.ts` - Browser notifications
- ⏳ `src/app/page.tsx` - Health monitoring integration

## Next Steps

1. Complete backend auth.py and health.py implementations
2. Update Navbar component with auth state
3. Create extended registration page
4. Implement notification service
5. Integrate health monitoring into dashboard
6. Test all flows end-to-end
7. Train ML model with dataset
8. Deploy and validate

---
**Implementation Status**: 30% Complete
**Priority**: High - User-facing feature
