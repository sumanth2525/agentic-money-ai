"""
Initialize the SQLite database with required tables
"""
import sqlite3
from pathlib import Path
from scripts.config import DB_PATH

def init_db():
    """Create database and all required tables"""
    # Ensure directory exists
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    # Transactions table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tx_date TEXT NOT NULL,
        description TEXT NOT NULL,
        amount REAL NOT NULL,
        category TEXT,
        source TEXT,
        tx_hash TEXT UNIQUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Settings / preferences
    cur.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)

    # Detections table - stores detected anomalies, subscriptions, etc.
    cur.execute("""
    CREATE TABLE IF NOT EXISTS detections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        detection_type TEXT NOT NULL,
        transaction_id INTEGER,
        details TEXT,
        severity TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        acknowledged BOOLEAN DEFAULT 0,
        FOREIGN KEY (transaction_id) REFERENCES transactions(id)
    )
    """)

    # Subscriptions table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS subscriptions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        merchant_name TEXT NOT NULL,
        average_amount REAL,
        frequency_days REAL,
        last_charge_date TEXT,
        next_expected_date TEXT,
        is_active BOOLEAN DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Learning table - stores user corrections for future learning
    cur.execute("""
    CREATE TABLE IF NOT EXISTS learning (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        transaction_id INTEGER,
        original_category TEXT,
        corrected_category TEXT,
        original_detection TEXT,
        user_feedback TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (transaction_id) REFERENCES transactions(id)
    )
    """)

    # Create indexes for better query performance
    cur.execute("CREATE INDEX IF NOT EXISTS idx_tx_date ON transactions(tx_date)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_tx_hash ON transactions(tx_hash)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_category ON transactions(category)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_detection_type ON detections(detection_type)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_subscription_merchant ON subscriptions(merchant_name)")

    con.commit()
    con.close()
    print(f"✅ Database initialized at {DB_PATH}")

if __name__ == "__main__":
    init_db()

