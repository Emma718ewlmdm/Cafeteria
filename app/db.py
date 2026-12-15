# db.py
import os
import pymysql

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "db"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "appuser"),
    "password": os.getenv("DB_PASSWORD", "apppass"),
    "database": os.getenv("DB_NAME", "cafeteria_db"),
    "cursorclass": pymysql.cursors.DictCursor,
}

def get_connection() -> pymysql.connections.Connection:
    return pymysql.connect(**DB_CONFIG)