"""
Data Processor Service
Handles data loading, cleaning, and preprocessing
"""
import pandas as pd
import numpy as np
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class DataProcessor:
    """Handles data preprocessing and transformation"""
    
    # Standard pollutant columns
    POLLUTANT_COLUMNS = [
        'PM2.5', 'PM10', 'NO', 'NO2', 'CO', 'SO2', 'O3', 'NH3',
        'Benzene', 'Toluene', 'Xylene'
    ]
    
    # AQI bucket mapping
    AQI_BUCKETS = {
        (0, 50): "Good",
        (51, 100): "Satisfactory",
        (101, 200): "Moderate",
        (201, 300): "Poor",
        (301, 400): "Very Poor",
        (401, 500): "Severe"
    }
    
    def __init__(self, data_dir: str = None):
        self.data_dir = Path(data_dir) if data_dir else Path(".")
    
    def load_csv_data(self, file_path: str) -> pd.DataFrame:
        """Load data from CSV file"""
        try:
            df = pd.read_csv(file_path)
            logger.info(f"Loaded {len(df)} records from {file_path}")
            return df
        except Exception as e:
            logger.error(f"Error loading CSV: {e}")
            raise
    
    def preprocess_city_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Preprocess city-level air quality data"""
        df = df.copy()
        
        # Standardize column names
        df.columns = df.columns.str.strip()
        
        # Parse datetime
        if 'Datetime' in df.columns:
            df['timestamp'] = pd.to_datetime(df['Datetime'], errors='coerce')
            df = df.drop(columns=['Datetime'])
        
        # Rename City to lowercase
        if 'City' in df.columns:
            df['city'] = df['City'].str.strip()
            df = df.drop(columns=['City'])
        
        # Handle missing values for pollutants
        for col in self.POLLUTANT_COLUMNS:
            if col in df.columns:
                # Forward fill then backward fill for time series continuity
                df[col] = df.groupby('city')[col].transform(
                    lambda x: x.ffill().bfill()
                )
                # Fill remaining with median
                df[col] = df[col].fillna(df[col].median())
        
        # Handle AQI
        if 'AQI' in df.columns:
            df['AQI'] = pd.to_numeric(df['AQI'], errors='coerce')
            # Calculate AQI if missing (simplified version)
            df['AQI'] = df.apply(
                lambda row: self._calculate_aqi(row) if pd.isna(row['AQI']) else row['AQI'],
                axis=1
            )
        
        # Determine AQI bucket
        df['aqi_bucket'] = df['AQI'].apply(self._get_aqi_bucket)
        
        # Remove invalid timestamps
        df = df.dropna(subset=['timestamp'])
        
        # Sort by city and time
        df = df.sort_values(['city', 'timestamp'])
        
        logger.info(f"Preprocessed {len(df)} city records")
        return df
    
    def preprocess_station_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Preprocess station-level air quality data"""
        df = df.copy()
        
        # Standardize column names
        df.columns = df.columns.str.strip()
        
        # Parse datetime
        if 'Datetime' in df.columns:
            df['timestamp'] = pd.to_datetime(df['Datetime'], errors='coerce')
            df = df.drop(columns=['Datetime'])
        
        # Rename StationId
        if 'StationId' in df.columns:
            df['station_id'] = df['StationId'].str.strip()
            df = df.drop(columns=['StationId'])
        
        # Handle missing values for pollutants
        for col in self.POLLUTANT_COLUMNS:
            if col in df.columns:
                df[col] = df.groupby('station_id')[col].transform(
                    lambda x: x.ffill().bfill()
                )
                df[col] = df[col].fillna(df[col].median())
        
        # Handle AQI
        if 'AQI' in df.columns:
            df['AQI'] = pd.to_numeric(df['AQI'], errors='coerce')
            df['AQI'] = df.apply(
                lambda row: self._calculate_aqi(row) if pd.isna(row['AQI']) else row['AQI'],
                axis=1
            )
        
        # Determine AQI bucket
        df['aqi_bucket'] = df['AQI'].apply(self._get_aqi_bucket)
        
        # Remove invalid timestamps
        df = df.dropna(subset=['timestamp'])
        
        # Sort by station and time
        df = df.sort_values(['station_id', 'timestamp'])
        
        logger.info(f"Preprocessed {len(df)} station records")
        return df
    
    def preprocess_stations_metadata(self, df: pd.DataFrame) -> pd.DataFrame:
        """Preprocess stations metadata"""
        df = df.copy()
        
        # Standardize column names
        column_mapping = {
            'StationId': 'station_id',
            'StationName': 'station_name',
            'City': 'city',
            'State': 'state',
            'Status': 'status'
        }
        
        df = df.rename(columns=column_mapping)
        
        # Fill missing status
        df['status'] = df['status'].fillna('Active')
        
        # Clean strings
        for col in ['station_id', 'station_name', 'city', 'state', 'status']:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()
        
        return df
    
    def _calculate_aqi(self, row: pd.Series) -> float:
        """
        Calculate AQI based on pollutant concentrations
        Uses Indian National AQI calculation method (simplified)
        """
        sub_indices = []
        
        # PM2.5 breakpoints (μg/m³)
        if 'PM2.5' in row and pd.notna(row['PM2.5']):
            sub_indices.append(self._calculate_sub_index(
                row['PM2.5'],
                [(0, 30), (31, 60), (61, 90), (91, 120), (121, 250), (251, 500)],
                [(0, 50), (51, 100), (101, 200), (201, 300), (301, 400), (401, 500)]
            ))
        
        # PM10 breakpoints (μg/m³)
        if 'PM10' in row and pd.notna(row['PM10']):
            sub_indices.append(self._calculate_sub_index(
                row['PM10'],
                [(0, 50), (51, 100), (101, 250), (251, 350), (351, 430), (431, 600)],
                [(0, 50), (51, 100), (101, 200), (201, 300), (301, 400), (401, 500)]
            ))
        
        # NO2 breakpoints (μg/m³)
        if 'NO2' in row and pd.notna(row['NO2']):
            sub_indices.append(self._calculate_sub_index(
                row['NO2'],
                [(0, 40), (41, 80), (81, 180), (181, 280), (281, 400), (401, 600)],
                [(0, 50), (51, 100), (101, 200), (201, 300), (301, 400), (401, 500)]
            ))
        
        # O3 breakpoints (μg/m³)
        if 'O3' in row and pd.notna(row['O3']):
            sub_indices.append(self._calculate_sub_index(
                row['O3'],
                [(0, 50), (51, 100), (101, 168), (169, 208), (209, 748), (749, 1000)],
                [(0, 50), (51, 100), (101, 200), (201, 300), (301, 400), (401, 500)]
            ))
        
        # CO breakpoints (mg/m³)
        if 'CO' in row and pd.notna(row['CO']):
            sub_indices.append(self._calculate_sub_index(
                row['CO'],
                [(0, 1), (1.1, 2), (2.1, 10), (10.1, 17), (17.1, 34), (34.1, 50)],
                [(0, 50), (51, 100), (101, 200), (201, 300), (301, 400), (401, 500)]
            ))
        
        # SO2 breakpoints (μg/m³)
        if 'SO2' in row and pd.notna(row['SO2']):
            sub_indices.append(self._calculate_sub_index(
                row['SO2'],
                [(0, 40), (41, 80), (81, 380), (381, 800), (801, 1600), (1601, 2400)],
                [(0, 50), (51, 100), (101, 200), (201, 300), (301, 400), (401, 500)]
            ))
        
        if sub_indices:
            return max(sub_indices)
        return np.nan
    
    def _calculate_sub_index(
        self, 
        value: float, 
        concentration_ranges: List[Tuple[float, float]], 
        index_ranges: List[Tuple[float, float]]
    ) -> float:
        """Calculate sub-index for a pollutant"""
        for (c_low, c_high), (i_low, i_high) in zip(concentration_ranges, index_ranges):
            if c_low <= value <= c_high:
                return ((i_high - i_low) / (c_high - c_low)) * (value - c_low) + i_low
        return 500  # Beyond scale
    
    def _get_aqi_bucket(self, aqi: float) -> str:
        """Get AQI category bucket"""
        if pd.isna(aqi):
            return "Unknown"
        
        for (low, high), bucket in self.AQI_BUCKETS.items():
            if low <= aqi <= high:
                return bucket
        
        if aqi > 500:
            return "Severe"
        return "Unknown"
    
    def get_health_risk(self, aqi: float) -> str:
        """Determine health risk level based on AQI"""
        if pd.isna(aqi):
            return "Unknown"
        
        if aqi <= 100:
            return "Low"
        elif aqi <= 200:
            return "Moderate"
        elif aqi <= 300:
            return "High"
        else:
            return "Severe"
    
    def get_health_recommendations(self, risk_level: str) -> List[str]:
        """Get health recommendations based on risk level"""
        recommendations = {
            "Low": [
                "Air quality is good. Enjoy outdoor activities!",
                "No special precautions needed."
            ],
            "Moderate": [
                "Sensitive individuals should limit prolonged outdoor exertion.",
                "Consider wearing a mask if you have respiratory conditions.",
                "Keep windows closed during peak pollution hours."
            ],
            "High": [
                "Everyone should reduce prolonged outdoor exertion.",
                "Wear N95 masks when going outside.",
                "Use air purifiers indoors.",
                "Avoid exercising outdoors.",
                "Increase fluid intake."
            ],
            "Severe": [
                "AVOID all outdoor activities!",
                "Stay indoors with windows and doors closed.",
                "Use air purifiers on highest setting.",
                "Wear N95/N99 masks if you must go outside.",
                "Seek medical attention if you experience breathing difficulties.",
                "People with respiratory/heart conditions should be extra cautious."
            ]
        }
        return recommendations.get(risk_level, ["Check local health guidelines."])
    
    def convert_owm_to_indian_aqi(self, owm_aqi: int, pm2_5: float, pm10: float) -> float:
        """
        Convert OpenWeatherMap AQI (1-5 scale) to Indian AQI (0-500 scale).
        Uses PM2.5 and PM10 values for more accurate conversion.
        
        OWM Scale:
        1 = Good (0-50)
        2 = Fair (51-100)
        3 = Moderate (101-150)
        4 = Poor (151-200)
        5 = Very Poor (201+)
        """
        # First, try to calculate AQI from PM values (more accurate)
        sub_indices = []
        
        if pm2_5 and pm2_5 > 0:
            pm25_aqi = self._calculate_sub_index(
                pm2_5,
                [(0, 30), (31, 60), (61, 90), (91, 120), (121, 250), (251, 500)],
                [(0, 50), (51, 100), (101, 200), (201, 300), (301, 400), (401, 500)]
            )
            sub_indices.append(pm25_aqi)
        
        if pm10 and pm10 > 0:
            pm10_aqi = self._calculate_sub_index(
                pm10,
                [(0, 50), (51, 100), (101, 250), (251, 350), (351, 430), (431, 600)],
                [(0, 50), (51, 100), (101, 200), (201, 300), (301, 400), (401, 500)]
            )
            sub_indices.append(pm10_aqi)
        
        if sub_indices:
            return round(max(sub_indices), 1)
        
        # Fallback: Map OWM scale to approximate Indian AQI
        owm_to_indian = {
            1: 35,   # Good
            2: 75,   # Fair -> Satisfactory
            3: 150,  # Moderate
            4: 250,  # Poor
            5: 350   # Very Poor
        }
        return owm_to_indian.get(owm_aqi, 100)
    
    def remove_outliers(self, df: pd.DataFrame, columns: List[str] = None, 
                        method: str = 'iqr', threshold: float = 1.5) -> pd.DataFrame:
        """Remove outliers using IQR or Z-score method"""
        df = df.copy()
        columns = columns or self.POLLUTANT_COLUMNS
        
        for col in columns:
            if col not in df.columns:
                continue
            
            if method == 'iqr':
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                lower = Q1 - threshold * IQR
                upper = Q3 + threshold * IQR
                df = df[(df[col] >= lower) & (df[col] <= upper)]
            
            elif method == 'zscore':
                z_scores = np.abs((df[col] - df[col].mean()) / df[col].std())
                df = df[z_scores < threshold]
        
        return df
    
    def normalize_data(self, df: pd.DataFrame, columns: List[str] = None, 
                       method: str = 'minmax') -> Tuple[pd.DataFrame, Dict]:
        """Normalize numerical columns"""
        df = df.copy()
        columns = columns or self.POLLUTANT_COLUMNS
        scalers = {}
        
        for col in columns:
            if col not in df.columns:
                continue
            
            if method == 'minmax':
                min_val = df[col].min()
                max_val = df[col].max()
                df[f'{col}_normalized'] = (df[col] - min_val) / (max_val - min_val + 1e-8)
                scalers[col] = {'method': 'minmax', 'min': min_val, 'max': max_val}
            
            elif method == 'zscore':
                mean_val = df[col].mean()
                std_val = df[col].std()
                df[f'{col}_normalized'] = (df[col] - mean_val) / (std_val + 1e-8)
                scalers[col] = {'method': 'zscore', 'mean': mean_val, 'std': std_val}
        
        return df, scalers
    
    def create_time_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create time-based features for ML models"""
        df = df.copy()
        
        if 'timestamp' in df.columns:
            df['hour'] = df['timestamp'].dt.hour
            df['day_of_week'] = df['timestamp'].dt.dayofweek
            df['month'] = df['timestamp'].dt.month
            df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
            df['season'] = df['month'].apply(self._get_season)
        
        return df
    
    def _get_season(self, month: int) -> str:
        """Get season from month"""
        if month in [12, 1, 2]:
            return "Winter"
        elif month in [3, 4, 5]:
            return "Spring"
        elif month in [6, 7, 8]:
            return "Monsoon"
        else:
            return "Autumn"
    
    def create_lag_features(self, df: pd.DataFrame, columns: List[str] = None,
                            lags: List[int] = [1, 6, 12, 24]) -> pd.DataFrame:
        """Create lag features for time series forecasting"""
        df = df.copy()
        columns = columns or ['AQI']
        
        for col in columns:
            if col not in df.columns:
                continue
            
            for lag in lags:
                df[f'{col}_lag_{lag}'] = df.groupby('city')[col].shift(lag)
        
        return df
    
    def aggregate_to_daily(self, df: pd.DataFrame) -> pd.DataFrame:
        """Aggregate hourly data to daily averages"""
        df = df.copy()
        df['date'] = df['timestamp'].dt.date
        
        agg_columns = ['AQI'] + self.POLLUTANT_COLUMNS
        agg_dict = {col: 'mean' for col in agg_columns if col in df.columns}
        
        if 'city' in df.columns:
            daily_df = df.groupby(['city', 'date']).agg(agg_dict).reset_index()
        elif 'station_id' in df.columns:
            daily_df = df.groupby(['station_id', 'date']).agg(agg_dict).reset_index()
        else:
            daily_df = df.groupby('date').agg(agg_dict).reset_index()
        
        daily_df['aqi_bucket'] = daily_df['AQI'].apply(self._get_aqi_bucket)
        
        return daily_df


# Singleton instance
data_processor = DataProcessor()
