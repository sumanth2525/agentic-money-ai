"""
Tests for detection algorithms
"""
import unittest
import sqlite3
import os
from datetime import datetime, timedelta
from scripts.config import DB_PATH
from agent.detect import detect_duplicates, detect_subscriptions, detect_spending_spikes


class TestDetections(unittest.TestCase):
    
    def setUp(self):
        """Set up test database"""
        # Use a test database
        self.test_db = "test_finance.db"
        # Backup original DB_PATH
        self.original_db = DB_PATH
        
        # Create test database
        con = sqlite3.connect(self.test_db)
        cur = con.cursor()
        cur.execute("""
            CREATE TABLE transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tx_date TEXT NOT NULL,
                description TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT,
                source TEXT,
                tx_hash TEXT UNIQUE
            )
        """)
        con.commit()
        con.close()
    
    def tearDown(self):
        """Clean up test database"""
        if os.path.exists(self.test_db):
            os.remove(self.test_db)
    
    def test_duplicate_detection(self):
        """Test duplicate transaction detection"""
        # Add duplicate transactions
        con = sqlite3.connect(self.test_db)
        cur = con.cursor()
        
        today = datetime.now().strftime("%Y-%m-%d")
        cur.execute("""
            INSERT INTO transactions (tx_date, description, amount, category, source, tx_hash)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (today, "AMAZON PURCHASE", -45.99, "Shopping", "chase", "hash1"))
        
        cur.execute("""
            INSERT INTO transactions (tx_date, description, amount, category, source, tx_hash)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (today, "AMAZON PURCHASE", -45.99, "Shopping", "chase", "hash2"))
        
        con.commit()
        con.close()
        
        # Note: This test would need to modify the detect module to use test_db
        # For now, this is a placeholder structure
    
    def test_subscription_detection(self):
        """Test subscription detection logic"""
        # Placeholder for subscription detection tests
        pass
    
    def test_spending_spike_detection(self):
        """Test spending spike detection"""
        # Placeholder for spike detection tests
        pass


if __name__ == "__main__":
    unittest.main()

