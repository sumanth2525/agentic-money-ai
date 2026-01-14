"""
Auto-categorization rules for transactions
"""
import sqlite3
import re
from scripts.config import DB_PATH, CATEGORIES


def normalize_merchant(description: str) -> str:
    """Normalize merchant name from transaction description"""
    # Remove common prefixes/suffixes
    desc = description.upper().strip()
    
    # Remove POS, DEBIT, CREDIT prefixes
    desc = re.sub(r'^(POS\s*(DEBIT|CREDIT)\s*)', '', desc)
    desc = re.sub(r'^(DEBIT\s*|CREDIT\s*)', '', desc)
    
    # Extract merchant name (usually first meaningful word)
    words = desc.split()
    if words:
        # Skip common prefixes
        skip_words = {'PAYMENT', 'TO', 'FROM', 'TRANSFER', 'AUTH', 'HOLD'}
        for word in words:
            if word not in skip_words and len(word) > 2:
                return word
    
    return desc[:30]  # Return first 30 chars if no good match


def categorize_transaction(description: str) -> str:
    """
    Categorize a transaction based on description
    
    Args:
        description: Transaction description
    
    Returns:
        Category name or "Other" if no match
    """
    desc_upper = description.upper()
    
    # Check each category's keywords
    for category, keywords in CATEGORIES.items():
        if category == "Other":
            continue
        for keyword in keywords:
            if keyword.upper() in desc_upper:
                return category
    
    return "Other"


def categorize_all(overwrite: bool = False):
    """
    Categorize all uncategorized transactions in the database
    
    Args:
        overwrite: If True, recategorize all transactions. If False, only categorize NULL ones.
    """
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    
    if overwrite:
        cur.execute("SELECT id, description FROM transactions")
    else:
        cur.execute("SELECT id, description FROM transactions WHERE category IS NULL")
    
    transactions = cur.fetchall()
    updated = 0
    
    for tx_id, description in transactions:
        category = categorize_transaction(description)
        cur.execute(
            "UPDATE transactions SET category = ? WHERE id = ?",
            (category, tx_id)
        )
        updated += 1
    
    con.commit()
    con.close()
    
    print(f"✅ Categorized {updated} transactions")
    return updated


def get_category_stats() -> dict:
    """Get spending statistics by category"""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    
    cur.execute("""
        SELECT category, 
               COUNT(*) as count,
               SUM(amount) as total,
               AVG(amount) as avg_amount
        FROM transactions
        WHERE category IS NOT NULL
        GROUP BY category
        ORDER BY total DESC
    """)
    
    results = cur.fetchall()
    con.close()
    
    stats = {}
    for category, count, total, avg in results:
        stats[category] = {
            "count": count,
            "total": round(total, 2),
            "average": round(avg, 2)
        }
    
    return stats


if __name__ == "__main__":
    categorize_all()
    stats = get_category_stats()
    print("\nCategory Statistics:")
    for cat, data in stats.items():
        print(f"  {cat}: {data['count']} transactions, ${data['total']:.2f} total")

