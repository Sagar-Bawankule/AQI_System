"""
App module
"""
from .core import settings, Database
from .api import auth_router, data_router, predictions_router
from .services import data_processor, api_fetcher, ml_service
