import sqlite3

DB = "finance.db"

def init_db():
    con = sqlite3.connect(DB)
    cur = con.cursor()

    # Transactions table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tx_date TEXT,
        description TEXT,
        amount REAL,
        category TEXT,
        source TEXT,
        tx_hash TEXT UNIQUE
    )
    """)

    # Settings / preferences
    cur.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)

    con.commit()
    con.close()
    print("✅ finance.db created with tables")

if __name__ == "__main__":
    init_db()
