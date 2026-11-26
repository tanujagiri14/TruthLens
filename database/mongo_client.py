"""
TruthLens MongoDB Connection Manager
Manages resilient connections to MongoDB with automatic fallback support.
"""

import os
import logging
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

logger = logging.getLogger('truthlens.database')

MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
DB_NAME = os.getenv('MONGO_DB_NAME', 'truthlens_db')


class MongoConnectionManager:
    _instance = None

    def __init__(self):
        self.uri = MONGO_URI
        self.db_name = DB_NAME
        self.client = None
        self.db = None
        self.is_connected = False
        self._init_connection()

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _init_connection(self):
        try:
            self.client = MongoClient(
                self.uri,
                serverSelectionTimeoutMS=2500,
                connectTimeoutMS=2500,
                maxPoolSize=50
            )
            # Trigger server connection check
            self.client.admin.command('ping')
            self.db = self.client[self.db_name]
            self.is_connected = True
            self._ensure_indexes()
            logger.info(f"[MongoDB] Successfully connected to {self.db_name} at {self.uri}")
        except (ConnectionFailure, ServerSelectionTimeoutError, Exception) as e:
            self.is_connected = False
            self.db = None
            logger.warning(f"[MongoDB] Connection failed ({e}). Operating in memory fallback mode.")

    def _ensure_indexes(self):
        if self.is_connected and self.db is not None:
            try:
                self.db.analysis_history.create_index([("timestamp", -1)])
                self.db.analysis_history.create_index([("prediction", 1)])
            except Exception as e:
                logger.warning(f"[MongoDB] Index creation warning: {e}")

    def get_db(self):
        # Retry connection if previously disconnected
        if not self.is_connected or self.db is None:
            self._init_connection()
        return self.db if self.is_connected else None

    def status(self) -> dict:
        connected = False
        server_version = "Unknown"
        if self.client:
            try:
                info = self.client.server_info()
                connected = True
                server_version = info.get('version', 'Unknown')
            except Exception:
                connected = False

        return {
            'connected': connected,
            'database': self.db_name,
            'uri': self.uri,
            'version': server_version
        }


def get_mongo_db():
    return MongoConnectionManager.get_instance().get_db()
