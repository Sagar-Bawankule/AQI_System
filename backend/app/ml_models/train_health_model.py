"""
Train Health Risk Prediction Model
Uses the air_quality_health_impact_data.csv dataset
"""
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import classification_report, accuracy_score
import pickle
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def train_model():
    """Train and save the health risk prediction model"""
    
    # Load dataset
    data_path = Path("air_quality_health_impact_data.csv")
    if not data_path.exists():
        data_path = Path("../../../air_quality_health_impact_data.csv")
    
    if not data_path.exists():
        logger.error("Dataset not found!")
        return False
    
    logger.info(f"Loading dataset from {data_path}")
    df = pd.read_csv(data_path)
    
    logger.info(f"Dataset shape: {df.shape}")
    logger.info(f"Columns: {df.columns.tolist()}")
    
    # Features for prediction
    feature_columns = ['AQI', 'PM10', 'PM2_5', 'NO2', 'SO2', 'O3', 
                       'Temperature', 'Humidity', 'WindSpeed']
    
    # Check which columns exist
    available_features = [col for col in feature_columns if col in df.columns]
    logger.info(f"Available features: {available_features}")
    
    # Prepare features
    X = df[available_features].copy()
    
    # Handle missing values
    X = X.fillna(X.median())
    
    # Target variable
    if 'HealthImpactClass' in df.columns:
        y = df['HealthImpactClass']
    elif 'HealthImpactScore' in df.columns:
        # Convert score to class
        y = pd.cut(df['HealthImpactScore'], 
                   bins=[0, 25, 50, 75, 100], 
                   labels=['Low', 'Moderate', 'High', 'Severe'])
    else:
        logger.error("No target variable found!")
        return False
    
    # Encode labels
    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y)
    
    logger.info(f"Classes: {label_encoder.classes_}")
    
    # Scale features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
    )
    
    # Train model
    logger.info("Training Random Forest model...")
    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        min_samples_split=5,
        random_state=42,
        n_jobs=-1
    )
    
    model.fit(X_train, y_train)
    
    # Evaluate
    y_pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    logger.info(f"Model Accuracy: {accuracy:.2%}")
    
    # Cross-validation
    cv_scores = cross_val_score(model, X_scaled, y_encoded, cv=5)
    logger.info(f"Cross-validation scores: {cv_scores.mean():.2%} (+/- {cv_scores.std() * 2:.2%})")
    
    # Feature importance
    feature_importance = dict(zip(available_features, model.feature_importances_))
    logger.info(f"Feature importance: {feature_importance}")
    
    # Save model
    model_dir = Path(__file__).parent
    model_dir.mkdir(parents=True, exist_ok=True)
    
    model_data = {
        'model': model,
        'scaler': scaler,
        'label_encoder': label_encoder,
        'features': available_features,
        'accuracy': accuracy,
        'feature_importance': feature_importance
    }
    
    model_path = model_dir / 'health_risk_model.pkl'
    with open(model_path, 'wb') as f:
        pickle.dump(model_data, f)
    
    logger.info(f"Model saved to {model_path}")
    
    return True

if __name__ == "__main__":
    train_model()
