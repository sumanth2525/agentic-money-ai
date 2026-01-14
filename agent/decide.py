"""
Agent decision logic: Decide what matters and what to alert on
"""
import sqlite3
from datetime import datetime, timedelta
from scripts.config import DB_PATH


class FinancialAgent:
    """
    The core agent that decides what financial events are important
    """
    
    def __init__(self):
        self.db_path = DB_PATH
    
    def get_recent_detections(self, days: int = 7) -> list:
        """Get recent detections that haven't been acknowledged"""
        con = sqlite3.connect(self.db_path)
        cur = con.cursor()
        
        cutoff_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        
        cur.execute("""
            SELECT id, detection_type, transaction_id, details, severity, created_at
            FROM detections
            WHERE acknowledged = 0
            AND created_at >= ?
            ORDER BY 
                CASE severity
                    WHEN 'high' THEN 1
                    WHEN 'medium' THEN 2
                    WHEN 'low' THEN 3
                END,
                created_at DESC
        """, (cutoff_date,))
        
        results = cur.fetchall()
        con.close()
        
        detections = []
        for det_id, det_type, tx_id, details, severity, created_at in results:
            import json
            detections.append({
                "id": det_id,
                "type": det_type,
                "transaction_id": tx_id,
                "details": json.loads(details) if details else {},
                "severity": severity,
                "created_at": created_at
            })
        
        return detections
    
    def get_spending_summary(self, days: int = 30) -> dict:
        """Get spending summary for the last N days"""
        con = sqlite3.connect(self.db_path)
        cur = con.cursor()
        
        cutoff_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        
        cur.execute("""
            SELECT 
                COUNT(*) as transaction_count,
                SUM(CASE WHEN amount < 0 THEN ABS(amount) ELSE 0 END) as total_spent,
                SUM(CASE WHEN amount > 0 THEN amount ELSE 0 END) as total_income,
                AVG(CASE WHEN amount < 0 THEN ABS(amount) ELSE 0 END) as avg_transaction
            FROM transactions
            WHERE tx_date >= ?
        """, (cutoff_date,))
        
        result = cur.fetchone()
        con.close()
        
        if result:
            count, spent, income, avg = result
            return {
                "transaction_count": count or 0,
                "total_spent": round(spent or 0, 2),
                "total_income": round(income or 0, 2),
                "average_transaction": round(avg or 0, 2),
                "net": round((income or 0) - (spent or 0), 2)
            }
        return {}
    
    def get_category_trends(self) -> dict:
        """Compare current month vs previous month spending by category"""
        con = sqlite3.connect(self.db_path)
        cur = con.cursor()
        
        now = datetime.now()
        current_month_start = now.replace(day=1).strftime("%Y-%m-%d")
        
        if now.month == 1:
            prev_month_start = now.replace(year=now.year-1, month=12, day=1).strftime("%Y-%m-%d")
        else:
            prev_month_start = now.replace(month=now.month-1, day=1).strftime("%Y-%m-%d")
        
        # Current month
        cur.execute("""
            SELECT category, SUM(ABS(amount)) as total
            FROM transactions
            WHERE tx_date >= ? AND amount < 0 AND category IS NOT NULL
            GROUP BY category
        """, (current_month_start,))
        
        current = dict(cur.fetchall())
        
        # Previous month
        cur.execute("""
            SELECT category, SUM(ABS(amount)) as total
            FROM transactions
            WHERE tx_date >= ? AND tx_date < ? AND amount < 0 AND category IS NOT NULL
            GROUP BY category
        """, (prev_month_start, current_month_start))
        
        previous = dict(cur.fetchall())
        con.close()
        
        trends = {}
        all_categories = set(current.keys()) | set(previous.keys())
        
        for cat in all_categories:
            curr_val = current.get(cat, 0)
            prev_val = previous.get(cat, 0)
            change = curr_val - prev_val
            change_pct = (change / prev_val * 100) if prev_val > 0 else 0
            
            trends[cat] = {
                "current": round(curr_val, 2),
                "previous": round(prev_val, 2),
                "change": round(change, 2),
                "change_percent": round(change_pct, 1)
            }
        
        return trends
    
    def decide_what_matters(self) -> dict:
        """
        Main decision function: Determine what financial events are important
        
        Returns:
            Dictionary with important findings and recommendations
        """
        findings = {
            "alerts": [],
            "insights": [],
            "recommendations": [],
            "summary": {}
        }
        
        # Get recent detections
        detections = self.get_recent_detections(days=7)
        
        # High-priority alerts
        high_priority = [d for d in detections if d["severity"] == "high"]
        if high_priority:
            findings["alerts"].extend([
                {
                    "type": d["type"],
                    "message": self._format_alert_message(d),
                    "severity": "high"
                }
                for d in high_priority
            ])
        
        # Get spending summary
        summary = self.get_spending_summary(days=30)
        findings["summary"] = summary
        
        # Analyze trends
        trends = self.get_category_trends()
        
        # Generate insights
        for category, trend_data in trends.items():
            if trend_data["change_percent"] > 50 and trend_data["current"] > 100:
                findings["insights"].append(
                    f"{category} spending increased {trend_data['change_percent']:.1f}% "
                    f"(${trend_data['change']:.2f}) compared to last month"
                )
        
        # Check for subscriptions
        con = sqlite3.connect(self.db_path)
        cur = con.cursor()
        cur.execute("""
            SELECT merchant_name, average_amount, frequency_days, last_charge_date
            FROM subscriptions
            WHERE is_active = 1
        """)
        subscriptions = cur.fetchall()
        con.close()
        
        if subscriptions:
            total_monthly = sum(abs(amt) for _, amt, _, _ in subscriptions)
            findings["insights"].append(
                f"Active subscriptions: {len(subscriptions)} totaling ~${total_monthly:.2f}/month"
            )
        
        # Generate recommendations
        if summary.get("net", 0) < 0:
            findings["recommendations"].append(
                "⚠️  Negative net cash flow detected. Consider reviewing expenses."
            )
        
        if len(high_priority) > 0:
            findings["recommendations"].append(
                f"Review {len(high_priority)} high-priority alerts"
            )
        
        return findings
    
    def _format_alert_message(self, detection: dict) -> str:
        """Format a detection into a human-readable alert message"""
        det_type = detection["type"]
        details = detection["details"]
        
        if det_type == "duplicate":
            return f"Potential duplicate: {details.get('description', 'Unknown')} " \
                   f"${details.get('amount', 0):.2f} on {details.get('date', 'Unknown')}"
        
        elif det_type == "spike":
            return f"Spending spike in {details.get('category', 'Unknown')}: " \
                   f"{details.get('increase_ratio', 0):.1f}x increase"
        
        elif det_type == "high_value":
            return f"High-value transaction: {details.get('description', 'Unknown')} " \
                   f"${abs(details.get('amount', 0)):.2f}"
        
        return f"Alert: {det_type}"


def run_agent():
    """Run the agent and return its decisions"""
    agent = FinancialAgent()
    return agent.decide_what_matters()


if __name__ == "__main__":
    findings = run_agent()
    print("\n🤖 Agent Findings:")
    print(f"  Alerts: {len(findings['alerts'])}")
    print(f"  Insights: {len(findings['insights'])}")
    print(f"  Recommendations: {len(findings['recommendations'])}")
    print(f"\n  Summary: {findings['summary']}")

