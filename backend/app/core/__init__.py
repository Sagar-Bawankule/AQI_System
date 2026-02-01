"""
Core module
Contains configuration, database, and security utilities
"""
from .config import settings
from .database import Database, get_db, COLLECTIONS
from .security import (
    get_password_hash,
    verify_password,
    create_access_token,
    get_current_user,
    get_current_active_user,
    require_admin
)

__all__ = [
    "settings",
    "Database",
    "get_db",
    "COLLECTIONS",
    "get_password_hash",
    "verify_password",
    "create_access_token",
    "get_current_user",
    "get_current_active_user",
    "require_admin"
]
