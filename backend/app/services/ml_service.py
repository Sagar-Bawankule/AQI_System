"""
Advanced Machine Learning Service
Production-grade AQI Forecasting using Time-Series Analysis
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.model_selection import train_test_split, TimeSeriesSplit, cross_val_score
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score, mean_absolute_percentage_error
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.pipeline import Pipeline
import joblib
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple, Any
import logging
import warnings
warnings.filterwarnings('ignore')

from .data_processor import DataProcessor

logger = logging.getLogger(__name__)


class AdvancedMLService:
    """
    Production-grade Machine Learning Service for AQI Prediction.
    
    Features:
    - Time-series feature engineering (lag features, rolling statistics)
    - Multiple model comparison (RF, Gradient Boosting, Linear models)
    - Proper time-series cross-validation
    - Feature importance analysis
    - Detailed model metrics and diagnostics
    """
    
    MODELS_DIR = Path(__file__).parent.parent / "ml" / "models"
    
    # Core pollutant features
    POLLUTANT_FEATURES = ['PM2.5', 'PM10', 'NO2', 'SO2', 'CO', 'O3', 'NH3']
    
    # Time-based features
    TIME_FEATURES = ['hour', 'day_of_week', 'month', 'is_weekend', 'season_code']
    
    # Lag periods for time-series
    LAG_PERIODS = [1, 3, 6, 12, 24]  # hours
    
    # Rolling window sizes
    ROLLING_WINDOWS = [3, 6, 12, 24]  # hours
    
    # Health risk labels
    RISK_LABELS = ['Low', 'Moderate', 'High', 'Severe']
    
    def __init__(self):
        self.aqi_model = None
        self.scaler = StandardScaler()
        self.feature_columns = []
        self.model_metrics = {}
        self.data_processor = DataProcessor()
        self.label_encoder = LabelEncoder()
        self.label_encoder.fit(self.RISK_LABELS)
        
        # Ensure models directory exists
        self.MODELS_DIR.mkdir(parents=True, exist_ok=True)
        
        # Load existing models
        self._load_models()
    
    def _load_models(self):
        """Load pre-trained models if available"""
        model_path = self.MODELS_DIR / "aqi_advanced_model.joblib"
        scaler_path = self.MODELS_DIR / "aqi_scaler.joblib"
        features_path = self.MODELS_DIR / "aqi_feature_columns.joblib"
        metrics_path = self.MODELS_DIR / "aqi_model_metrics.joblib"
        
        if model_path.exists():
            try:
                self.aqi_model = joblib.load(model_path)
                logger.info("Loaded advanced AQI model")
            except Exception as e:
                logger.warning(f"Could not load AQI model: {e}")
        
        if scaler_path.exists():
            try:
                self.scaler = joblib.load(scaler_path)
            except Exception as e:
                logger.warning(f"Could not load scaler: {e}")
        
        if features_path.exists():
            try:
                self.feature_columns = joblib.load(features_path)
            except Exception as e:
                logger.warning(f"Could not load feature columns: {e}")
        
        if metrics_path.exists():
            try:
                self.model_metrics = joblib.load(metrics_path)
            except Exception as e:
                logger.warning(f"Could not load metrics: {e}")
    
    def create_advanced_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create advanced time-series features for better prediction accuracy.
        
        Features created:
        - Time-based: hour, day_of_week, month, is_weekend, season
        - Lag features: AQI and pollutant values from previous time steps
        - Rolling statistics: mean, std, min, max over various windows
        - Rate of change: how fast pollutants are changing
        """
        df = df.copy()
        
        # Ensure timestamp is datetime
        if 'timestamp' in df.columns:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.sort_values('timestamp')
        
        # === Time-based features ===
        if 'timestamp' in df.columns:
            df['hour'] = df['timestamp'].dt.hour
            df['day_of_week'] = df['timestamp'].dt.dayofweek
            df['month'] = df['timestamp'].dt.month
            df['day_of_month'] = df['timestamp'].dt.day
            df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
            
            # Season encoding (numerical for ML)
            df['season_code'] = df['month'].apply(self._get_season_code)
            
            # Hour cyclical encoding (captures 24h periodicity)
            df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
            df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)
            
            # Day of week cyclical encoding
            df['dow_sin'] = np.sin(2 * np.pi * df['day_of_week'] / 7)
            df['dow_cos'] = np.cos(2 * np.pi * df['day_of_week'] / 7)
        
        # === Lag features for AQI ===
        if 'AQI' in df.columns:
            for lag in self.LAG_PERIODS:
                df[f'AQI_lag_{lag}'] = df['AQI'].shift(lag)
            
            # Rolling statistics for AQI
            for window in self.ROLLING_WINDOWS:
                df[f'AQI_rolling_mean_{window}'] = df['AQI'].rolling(window=window, min_periods=1).mean()
                df[f'AQI_rolling_std_{window}'] = df['AQI'].rolling(window=window, min_periods=1).std()
                df[f'AQI_rolling_max_{window}'] = df['AQI'].rolling(window=window, min_periods=1).max()
                df[f'AQI_rolling_min_{window}'] = df['AQI'].rolling(window=window, min_periods=1).min()
            
            # Rate of change
            df['AQI_change_1h'] = df['AQI'].diff(1)
            df['AQI_change_6h'] = df['AQI'].diff(6)
            df['AQI_change_24h'] = df['AQI'].diff(24)
            
            # Percentage change
            df['AQI_pct_change_1h'] = df['AQI'].pct_change(1) * 100
            df['AQI_pct_change_24h'] = df['AQI'].pct_change(24) * 100
        
        # === Lag features for key pollutants ===
        for pollutant in ['PM2.5', 'PM10']:
            if pollutant in df.columns:
                for lag in [1, 6, 24]:
                    df[f'{pollutant}_lag_{lag}'] = df[pollutant].shift(lag)
                
                # Rolling mean for key pollutants
                df[f'{pollutant}_rolling_mean_24'] = df[pollutant].rolling(window=24, min_periods=1).mean()
        
        # === Pollutant ratios (can indicate source types) ===
        if 'PM2.5' in df.columns and 'PM10' in df.columns:
            df['PM_ratio'] = df['PM2.5'] / (df['PM10'] + 1e-6)  # Avoid division by zero
        
        if 'NO2' in df.columns and 'O3' in df.columns:
            df['NO2_O3_ratio'] = df['NO2'] / (df['O3'] + 1e-6)
        
        # Fill NaN values from lag/rolling operations
        df = df.fillna(method='bfill').fillna(method='ffill').fillna(0)
        
        return df
    
    def _get_season_code(self, month: int) -> int:
        """Convert month to season code"""
        if month in [12, 1, 2]:
            return 0  # Winter
        elif month in [3, 4, 5]:
            return 1  # Spring
        elif month in [6, 7, 8, 9]:
            return 2  # Monsoon
        else:
            return 3  # Autumn/Post-monsoon
    
    def train_model(
        self,
        df: pd.DataFrame,
        model_type: str = 'gradient_boosting',
        target_hours: int = 24
    ) -> Dict[str, Any]:
        """
        Train AQI prediction model with advanced features.
        
        Args:
            df: DataFrame with historical AQI data
            model_type: 'random_forest', 'gradient_boosting', 'linear', 'ridge'
            target_hours: Hours ahead to predict (for creating target variable)
        
        Returns:
            Dictionary with comprehensive model metrics
        """
        logger.info(f"Starting advanced model training with {len(df)} samples")
        
        # Create advanced features
        df = self.create_advanced_features(df)
        
        # Define feature columns (exclude target and metadata)
        exclude_cols = ['AQI', 'timestamp', 'city', 'source', '_id', 'aqi_bucket', 
                       'latitude', 'longitude', 'station_id']
        
        feature_cols = [col for col in df.columns if col not in exclude_cols]
        
        # Filter to numeric columns only
        numeric_df = df[feature_cols].select_dtypes(include=[np.number])
        feature_cols = list(numeric_df.columns)
        
        logger.info(f"Using {len(feature_cols)} features: {feature_cols[:10]}...")
        
        # Prepare X and y
        X = df[feature_cols].copy()
        y = df['AQI'].copy()
        
        # Remove rows with NaN
        mask = ~(X.isna().any(axis=1) | y.isna())
        X = X[mask]
        y = y[mask]
        
        if len(X) < 100:
            raise ValueError(f"Insufficient data: {len(X)} samples. Need at least 100.")
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        X_scaled = pd.DataFrame(X_scaled, columns=feature_cols, index=X.index)
        
        # Time-series split for proper validation
        tscv = TimeSeriesSplit(n_splits=5)
        
        # Select model
        models = {
            'random_forest': RandomForestRegressor(
                n_estimators=200,
                max_depth=20,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=42,
                n_jobs=-1
            ),
            'gradient_boosting': GradientBoostingRegressor(
                n_estimators=200,
                max_depth=10,
                learning_rate=0.1,
                min_samples_split=5,
                random_state=42
            ),
            'linear': LinearRegression(),
            'ridge': Ridge(alpha=1.0)
        }
        
        if model_type not in models:
            model_type = 'gradient_boosting'
        
        model = models[model_type]
        
        # Train-test split (keeping time order)
        split_idx = int(len(X_scaled) * 0.8)
        X_train, X_test = X_scaled.iloc[:split_idx], X_scaled.iloc[split_idx:]
        y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]
        
        # Train model
        logger.info(f"Training {model_type} model...")
        model.fit(X_train, y_train)
        
        # Predictions
        y_train_pred = model.predict(X_train)
        y_test_pred = model.predict(X_test)
        
        # Calculate metrics
        metrics = {
            'model_type': model_type,
            'total_samples': len(X),
            'train_samples': len(X_train),
            'test_samples': len(X_test),
            'features_count': len(feature_cols),
            
            # Training metrics
            'train_r2': round(r2_score(y_train, y_train_pred), 4),
            'train_rmse': round(np.sqrt(mean_squared_error(y_train, y_train_pred)), 2),
            'train_mae': round(mean_absolute_error(y_train, y_train_pred), 2),
            
            # Test metrics (most important!)
            'test_r2': round(r2_score(y_test, y_test_pred), 4),
            'test_rmse': round(np.sqrt(mean_squared_error(y_test, y_test_pred)), 2),
            'test_mae': round(mean_absolute_error(y_test, y_test_pred), 2),
            'test_mape': round(mean_absolute_percentage_error(y_test, y_test_pred) * 100, 2),
            
            'trained_at': datetime.now().isoformat()
        }
        
        # Cross-validation with time series split
        cv_scores = cross_val_score(model, X_scaled, y, cv=tscv, scoring='r2')
        metrics['cv_r2_mean'] = round(cv_scores.mean(), 4)
        metrics['cv_r2_std'] = round(cv_scores.std(), 4)
        
        # Feature importance (for tree-based models)
        if hasattr(model, 'feature_importances_'):
            importance = dict(zip(feature_cols, model.feature_importances_))
            # Sort by importance
            importance = dict(sorted(importance.items(), key=lambda x: x[1], reverse=True))
            metrics['top_features'] = dict(list(importance.items())[:10])
        
        # Accuracy interpretation
        if metrics['test_r2'] >= 0.9:
            metrics['accuracy_grade'] = 'Excellent'
        elif metrics['test_r2'] >= 0.8:
            metrics['accuracy_grade'] = 'Good'
        elif metrics['test_r2'] >= 0.7:
            metrics['accuracy_grade'] = 'Fair'
        else:
            metrics['accuracy_grade'] = 'Needs more data'
        
        # Save model and metadata
        self.aqi_model = model
        self.feature_columns = feature_cols
        self.model_metrics = metrics
        
        joblib.dump(model, self.MODELS_DIR / "aqi_advanced_model.joblib")
        joblib.dump(self.scaler, self.MODELS_DIR / "aqi_scaler.joblib")
        joblib.dump(feature_cols, self.MODELS_DIR / "aqi_feature_columns.joblib")
        joblib.dump(metrics, self.MODELS_DIR / "aqi_model_metrics.joblib")
        
        logger.info(f"Model trained successfully!")
        logger.info(f"Test R² = {metrics['test_r2']}, RMSE = {metrics['test_rmse']}, MAE = {metrics['test_mae']}")
        
        return metrics
    
    def compare_models(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Train and compare multiple models to find the best one.
        
        Returns comparison metrics for all model types.
        """
        logger.info("Comparing multiple models...")
        
        results = {}
        model_types = ['random_forest', 'gradient_boosting', 'ridge', 'linear']
        
        for model_type in model_types:
            try:
                metrics = self.train_model(df.copy(), model_type=model_type)
                results[model_type] = {
                    'test_r2': metrics['test_r2'],
                    'test_rmse': metrics['test_rmse'],
                    'test_mae': metrics['test_mae'],
                    'accuracy_grade': metrics['accuracy_grade']
                }
            except Exception as e:
                results[model_type] = {'error': str(e)}
        
        # Find best model
        valid_results = {k: v for k, v in results.items() if 'test_r2' in v}
        if valid_results:
            best_model = max(valid_results.items(), key=lambda x: x[1]['test_r2'])
            results['best_model'] = best_model[0]
            results['best_r2'] = best_model[1]['test_r2']
            
            # Retrain with best model
            self.train_model(df, model_type=best_model[0])
        
        return results
    
    def predict_aqi(
        self,
        current_features: Dict[str, float],
        hours_ahead: int = 24
    ) -> List[Dict[str, Any]]:
        """
        Predict future AQI values based on current conditions.
        
        Uses the trained model and current pollutant readings to forecast.
        """
        if self.aqi_model is None:
            raise ValueError("Model not trained. Please train the model first.")
        
        predictions = []
        current_time = datetime.now()
        
        # Base feature values
        base_features = current_features.copy()
        
        for h in range(1, hours_ahead + 1):
            future_time = current_time + timedelta(hours=h)
            
            # Create feature vector
            feature_dict = {}
            
            # Time features
            feature_dict['hour'] = future_time.hour
            feature_dict['day_of_week'] = future_time.weekday()
            feature_dict['month'] = future_time.month
            feature_dict['day_of_month'] = future_time.day
            feature_dict['is_weekend'] = 1 if future_time.weekday() >= 5 else 0
            feature_dict['season_code'] = self._get_season_code(future_time.month)
            feature_dict['hour_sin'] = np.sin(2 * np.pi * future_time.hour / 24)
            feature_dict['hour_cos'] = np.cos(2 * np.pi * future_time.hour / 24)
            feature_dict['dow_sin'] = np.sin(2 * np.pi * future_time.weekday() / 7)
            feature_dict['dow_cos'] = np.cos(2 * np.pi * future_time.weekday() / 7)
            
            # Pollutant features
            for key, value in base_features.items():
                if key in self.feature_columns:
                    feature_dict[key] = value
            
            # Create feature vector matching trained columns
            X = np.zeros((1, len(self.feature_columns)))
            for i, col in enumerate(self.feature_columns):
                if col in feature_dict:
                    X[0, i] = feature_dict[col]
            
            # Scale features
            X_scaled = self.scaler.transform(X)
            
            # Predict
            aqi_pred = self.aqi_model.predict(X_scaled)[0]
            aqi_pred = max(0, min(500, aqi_pred))  # Clamp to valid range
            
            # Confidence decreases with time
            confidence = self._calculate_confidence(h)
            
            predictions.append({
                'timestamp': future_time.isoformat(),
                'hours_ahead': h,
                'predicted_aqi': round(aqi_pred, 1),
                'aqi_bucket': self.data_processor._get_aqi_bucket(aqi_pred),
                'confidence': confidence,
                'confidence_interval': {
                    'low': round(max(0, aqi_pred * (1 - (1 - confidence))), 1),
                    'high': round(min(500, aqi_pred * (1 + (1 - confidence))), 1)
                }
            })
        
        return predictions
    
    def _calculate_confidence(self, hours_ahead: int) -> float:
        """
        Calculate prediction confidence based on hours ahead.
        Confidence decreases exponentially with time.
        """
        # Base confidence from model metrics
        if self.model_metrics and 'test_r2' in self.model_metrics:
            base = min(0.95, self.model_metrics['test_r2'])
        else:
            base = 0.85
        
        # Decay rate: faster decay for longer forecasts
        decay_rate = 0.015
        confidence = base * np.exp(-decay_rate * hours_ahead)
        
        return round(max(0.3, confidence), 2)
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get comprehensive information about the trained model"""
        info = {
            'model_loaded': self.aqi_model is not None,
            'models_directory': str(self.MODELS_DIR),
            'feature_count': len(self.feature_columns)
        }
        
        if self.aqi_model is not None:
            info['model_type'] = type(self.aqi_model).__name__
        
        if self.model_metrics:
            info['metrics'] = self.model_metrics
        
        return info


# Singleton instance
advanced_ml_service = AdvancedMLService()

# Keep backward compatibility
ml_service = advanced_ml_service
