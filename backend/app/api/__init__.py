"""
API module
"""
from .auth import router as auth_router
from .data import router as data_router
from .predictions import router as predictions_router

__all__ = ["auth_router", "data_router", "predictions_router"]
