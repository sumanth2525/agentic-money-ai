"""
Learn from user corrections and feedback
"""
import sqlite3
from scripts.config import DB_PATH


def record_category_correction(transaction_id: int, original_category: str, 
                               corrected_category: str):
    """
    Record when a user corrects a transaction category
    
    Args:
        transaction_id: ID of the transaction
        original_category: Category that was auto-assigned
        corrected_category: Category that user corrected to
    """
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    
    cur.execute("""
        INSERT INTO learning (transaction_id, original_category, corrected_category)
        VALUES (?, ?, ?)
    """, (transaction_id, original_category, corrected_category))
    
    # Update the transaction category
    cur.execute("""
        UPDATE transactions SET category = ? WHERE id = ?
    """, (corrected_category, transaction_id))
    
    con.commit()
    con.close()
    
    print(f"✅ Learned: Transaction {transaction_id} category corrected to {corrected_category}")


def record_false_positive(transaction_id: int, detection_type: str, user_feedback: str = ""):
    """
    Record when a user marks a detection as false positive
    
    Args:
        transaction_id: ID of the transaction
        detection_type: Type of detection (e.g., "duplicate", "spike")
        user_feedback: Optional user feedback
    """
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    
    # Mark detection as acknowledged
    cur.execute("""
        UPDATE detections 
        SET acknowledged = 1 
        WHERE transaction_id = ? AND detection_type = ?
    """, (transaction_id, detection_type))
    
    # Record learning
    cur.execute("""
        INSERT INTO learning (transaction_id, original_detection, user_feedback)
        VALUES (?, ?, ?)
    """, (transaction_id, detection_type, user_feedback))
    
    con.commit()
    con.close()
    
    print(f"✅ Learned: Detection {detection_type} for transaction {transaction_id} marked as false positive")


def get_learning_stats() -> dict:
    """Get statistics about learning from corrections"""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    
    # Category corrections
    cur.execute("""
        SELECT original_category, corrected_category, COUNT(*) as count
        FROM learning
        WHERE corrected_category IS NOT NULL
        GROUP BY original_category, corrected_category
        ORDER BY count DESC
    """)
    
    category_corrections = cur.fetchall()
    
    # False positives
    cur.execute("""
        SELECT original_detection, COUNT(*) as count
        FROM learning
        WHERE original_detection IS NOT NULL
        GROUP BY original_detection
        ORDER BY count DESC
    """)
    
    false_positives = cur.fetchall()
    
    con.close()
    
    return {
        "category_corrections": [
            {"from": orig, "to": corr, "count": cnt}
            for orig, corr, cnt in category_corrections
        ],
        "false_positives": [
            {"type": det_type, "count": cnt}
            for det_type, cnt in false_positives
        ]
    }


def apply_learned_patterns():
    """
    Apply learned patterns to improve future categorization
    This is a simple implementation - could be enhanced with ML
    """
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    
    # Get common category corrections
    cur.execute("""
        SELECT original_category, corrected_category, 
               (SELECT description FROM transactions WHERE id = learning.transaction_id) as desc
        FROM learning
        WHERE corrected_category IS NOT NULL
        LIMIT 100
    """)
    
    corrections = cur.fetchall()
    con.close()
    
    # Simple pattern: if we see a description that was corrected before,
    # apply the correction pattern
    # This is a basic implementation - could be enhanced with ML models
    
    print(f"📚 Found {len(corrections)} learning examples")
    print("   (Future enhancement: Apply ML-based pattern matching)")


if __name__ == "__main__":
    stats = get_learning_stats()
    print("Learning Statistics:")
    print(f"  Category corrections: {len(stats['category_corrections'])}")
    print(f"  False positives: {len(stats['false_positives'])}")
    apply_learned_patterns()

