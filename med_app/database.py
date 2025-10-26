import sqlite3
from pymongo import MongoClient
import os
from dotenv import load_dotenv

load_dotenv()

# SQLite for authentication
def get_sqlite_connection():
    conn = sqlite3.connect('users.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_sqlite():
    conn = get_sqlite_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()

# MongoDB for patient records
def get_mongo_client():
    mongodb_uri = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
    return MongoClient(mongodb_uri)

def get_patients_collection():
    client = get_mongo_client()
    db = client['patient_management']
    return db['patients']