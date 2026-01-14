"""
Detect anomalies: duplicates, subscriptions, spending spikes
"""
import sqlite3
from datetime import datetime, timedelta
from collections import defaultdict
from scripts.config import (
    DB_PATH,
    DUPLICATE_TIME_WINDOW_DAYS,
    SPENDING_SPIKE_THRESHOLD,
    SUBSCRIPTION_MIN_FREQUENCY_DAYS,
    SUBSCRIPTION_MAX_FREQUENCY_DAYS,
    SUBSCRIPTION_MIN_OCCURRENCES,
    HIGH_VALUE_THRESHOLD
)


def detect_duplicates() -> list:
    """
    Detect duplicate transactions within a time window
    
    Returns:
        List of duplicate transaction IDs
    """
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    
    # Get transactions from the last N days
    cutoff_date = (datetime.now() - timedelta(days=DUPLICATE_TIME_WINDOW_DAYS)).strftime("%Y-%m-%d")
    
    cur.execute("""
        SELECT id, tx_date, description, amount
        FROM transactions
        WHERE tx_date >= ?
        ORDER BY tx_date DESC
    """, (cutoff_date,))
    
    recent_txs = cur.fetchall()
    con.close()
    
    # Group by description and amount
    groups = defaultdict(list)
    for tx_id, date, desc, amt in recent_txs:
        key = (desc.upper().strip(), round(amt, 2))
        groups[key].append((tx_id, date, desc, amt))
    
    duplicates = []
    for key, txs in groups.items():
        if len(txs) > 1:
            # Found duplicates
            for tx_id, date, desc, amt in txs:
                duplicates.append({
                    "transaction_id": tx_id,
                    "date": date,
                    "description": desc,
                    "amount": amt,
                    "duplicate_count": len(txs)
                })
    
    return duplicates


def detect_subscriptions() -> list:
    """
    Detect recurring subscriptions based on merchant patterns
    
    Returns:
        List of detected subscriptions
    """
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    
    # Get all transactions, ordered by date
    cur.execute("""
        SELECT id, tx_date, description, amount
        FROM transactions
        WHERE amount < 0
        ORDER BY tx_date
    """)
    
    all_txs = cur.fetchall()
    con.close()
    
    # Normalize merchant names
    def normalize_merchant(desc):
        desc_upper = desc.upper()
        # Extract merchant name (remove common prefixes)
        words = desc_upper.split()
        if words:
            # Skip POS, DEBIT, etc.
            skip = {"POS", "DEBIT", "CREDIT", "PAYMENT", "AUTH", "HOLD"}
            for word in words:
                if word not in skip and len(word) > 2:
                    return word
        return desc_upper[:20]
    
    # Group by normalized merchant
    merchant_txs = defaultdict(list)
    for tx_id, date, desc, amt in all_txs:
        merchant = normalize_merchant(desc)
        merchant_txs[merchant].append((tx_id, date, desc, amt))
    
    subscriptions = []
    
    for merchant, txs in merchant_txs.items():
        if len(txs) < SUBSCRIPTION_MIN_OCCURRENCES:
            continue
        
        # Calculate time differences between charges
        txs_sorted = sorted(txs, key=lambda x: x[1])  # Sort by date
        dates = [datetime.strptime(tx[1], "%Y-%m-%d") for tx in txs_sorted]
        
        if len(dates) < 2:
            continue
        
        # Calculate intervals
        intervals = []
        for i in range(1, len(dates)):
            delta = (dates[i] - dates[i-1]).days
            intervals.append(delta)
        
        if not intervals:
            continue
        
        avg_interval = sum(intervals) / len(intervals)
        
        # Check if intervals are consistent (within subscription range)
        if (SUBSCRIPTION_MIN_FREQUENCY_DAYS <= avg_interval <= SUBSCRIPTION_MAX_FREQUENCY_DAYS):
            # Check if amounts are similar (within 20% variance)
            amounts = [abs(tx[3]) for tx in txs_sorted]
            avg_amount = sum(amounts) / len(amounts)
            variance = max(amounts) / min(amounts) if min(amounts) > 0 else 0
            
            if variance < 1.5:  # Amounts are relatively consistent
                subscriptions.append({
                    "merchant": merchant,
                    "occurrences": len(txs),
                    "average_amount": round(avg_amount, 2),
                    "frequency_days": round(avg_interval, 1),
                    "last_charge_date": txs_sorted[-1][1],
                    "last_charge_amount": abs(txs_sorted[-1][3]),
                    "transactions": [tx[0] for tx in txs_sorted]
                })
    
    return subscriptions


def detect_spending_spikes() -> list:
    """
    Detect unusual spending spikes compared to historical averages
    
    Returns:
        List of detected spikes
    """
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    
    # Get current month spending
    now = datetime.now()
    current_month_start = now.replace(day=1).strftime("%Y-%m-%d")
    
    cur.execute("""
        SELECT category, SUM(amount) as total
        FROM transactions
        WHERE tx_date >= ? AND amount < 0
        GROUP BY category
    """, (current_month_start,))
    
    current_month = dict(cur.fetchall())
    
    # Get previous month spending
    if now.month == 1:
        prev_month_start = now.replace(year=now.year-1, month=12, day=1).strftime("%Y-%m-%d")
    else:
        prev_month_start = now.replace(month=now.month-1, day=1).strftime("%Y-%m-%d")
    
    cur.execute("""
        SELECT category, SUM(amount) as total
        FROM transactions
        WHERE tx_date >= ? AND tx_date < ? AND amount < 0
        GROUP BY category
    """, (prev_month_start, current_month_start))
    
    prev_month = dict(cur.fetchall())
    
    con.close()
    
    spikes = []
    for category in current_month:
        current = abs(current_month[category])
        previous = abs(prev_month.get(category, 0))
        
        if previous > 0:
            ratio = current / previous
            if ratio >= SPENDING_SPIKE_THRESHOLD:
                spikes.append({
                    "category": category,
                    "current_month": round(current, 2),
                    "previous_month": round(previous, 2),
                    "increase_ratio": round(ratio, 2)
                })
    
    return spikes


def detect_high_value_transactions() -> list:
    """
    Detect unusually high-value transactions
    
    Returns:
        List of high-value transactions
    """
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    
    cur.execute("""
        SELECT id, tx_date, description, amount, category
        FROM transactions
        WHERE ABS(amount) >= ?
        ORDER BY ABS(amount) DESC
        LIMIT 20
    """, (HIGH_VALUE_THRESHOLD,))
    
    results = cur.fetchall()
    con.close()
    
    high_value = []
    for tx_id, date, desc, amt, cat in results:
        high_value.append({
            "transaction_id": tx_id,
            "date": date,
            "description": desc,
            "amount": amt,
            "category": cat
        })
    
    return high_value


def save_detections(detections: list, detection_type: str):
    """
    Save detections to the database
    
    Args:
        detections: List of detection dictionaries
        detection_type: Type of detection (e.g., "duplicate", "subscription", "spike")
    """
    if not detections:
        return
    
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    
    for detection in detections:
        import json
        details = json.dumps(detection)
        tx_id = detection.get("transaction_id")
        
        # Determine severity
        severity = "medium"
        if detection_type == "duplicate":
            severity = "high"
        elif detection_type == "spike":
            severity = "medium"
        elif detection_type == "high_value":
            severity = "low" if abs(detection.get("amount", 0)) < HIGH_VALUE_THRESHOLD * 2 else "high"
        
        cur.execute("""
            INSERT INTO detections (detection_type, transaction_id, details, severity)
            VALUES (?, ?, ?, ?)
        """, (detection_type, tx_id, details, severity))
    
    con.commit()
    con.close()


def run_all_detections():
    """Run all detection algorithms and save results"""
    print("🔍 Running detection algorithms...")
    
    duplicates = detect_duplicates()
    if duplicates:
        print(f"  ⚠️  Found {len(duplicates)} potential duplicate transactions")
        save_detections(duplicates, "duplicate")
    
    subscriptions = detect_subscriptions()
    if subscriptions:
        print(f"  📅 Found {len(subscriptions)} potential subscriptions")
        # Save subscriptions to subscriptions table
        con = sqlite3.connect(DB_PATH)
        cur = con.cursor()
        for sub in subscriptions:
            cur.execute("""
                INSERT OR REPLACE INTO subscriptions 
                (merchant_name, average_amount, frequency_days, last_charge_date, is_active)
                VALUES (?, ?, ?, ?, 1)
            """, (sub["merchant"], sub["average_amount"], sub["frequency_days"], 
                  sub["last_charge_date"]))
        con.commit()
        con.close()
    
    spikes = detect_spending_spikes()
    if spikes:
        print(f"  📈 Found {len(spikes)} spending spikes")
        save_detections(spikes, "spike")
    
    high_value = detect_high_value_transactions()
    if high_value:
        print(f"  💰 Found {len(high_value)} high-value transactions")
        save_detections(high_value, "high_value")
    
    print("✅ Detection complete")


if __name__ == "__main__":
    run_all_detections()

