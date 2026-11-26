"""
TruthLens Configuration Module
"""

import os

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'truthlens-secret-key-2026-supersecure')
    MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
    MONGO_DB_NAME = os.getenv('MONGO_DB_NAME', 'truthlens_db')
    JSON_SORT_KEYS = False
    DEBUG = os.getenv('FLASK_DEBUG', 'False').lower() in ('true', '1')
