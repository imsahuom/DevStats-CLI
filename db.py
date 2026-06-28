import os
import sqlite3

def get_db_path():
    # Store the database inside the "data" directory relative to this script
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, 'data')
    os.makedirs(data_dir, exist_ok=True)
    return os.path.join(data_dir, 'devstats.db')

def get_connection():
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    try:
        with conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    path TEXT,
                    timestamp TEXT,
                    is_git INTEGER,
                    last_commit TEXT
                )
            ''')
            # Index to optimize stats queries sorting/filtering by timestamp
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_logs_timestamp 
                ON logs(timestamp)
            ''')
            # Index to optimize path queries
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_logs_path 
                ON logs(path)
            ''')
    finally:
        conn.close()
