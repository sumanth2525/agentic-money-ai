"""
Generate markdown reports (weekly and monthly)
"""
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from scripts.config import DB_PATH, WEEKLY_REPORT_PATH, MONTHLY_REPORT_PATH
from agent.decide import FinancialAgent
from agent.detect import detect_subscriptions


def generate_weekly_report() -> str:
    """Generate weekly financial report"""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    
    # Get date range for last 7 days
    end_date = datetime.now()
    start_date = end_date - timedelta(days=7)
    
    # Get transactions
    cur.execute("""
        SELECT tx_date, description, amount, category
        FROM transactions
        WHERE tx_date >= ? AND tx_date <= ?
        ORDER BY tx_date DESC, amount
    """, (start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")))
    
    transactions = cur.fetchall()
    
    # Calculate totals
    total_spent = sum(abs(amt) for _, _, amt, _ in transactions if amt < 0)
    total_income = sum(amt for _, _, amt, _ in transactions if amt > 0)
    transaction_count = len(transactions)
    
    # Get category breakdown
    cur.execute("""
        SELECT category, SUM(ABS(amount)) as total
        FROM transactions
        WHERE tx_date >= ? AND tx_date <= ? AND amount < 0 AND category IS NOT NULL
        GROUP BY category
        ORDER BY total DESC
    """, (start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")))
    
    category_breakdown = cur.fetchall()
    con.close()
    
    # Get agent findings
    agent = FinancialAgent()
    findings = agent.decide_what_matters()
    
    # Generate markdown
    report = f"""# Weekly Financial Report
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

## Period
**Start:** {start_date.strftime("%Y-%m-%d")}  
**End:** {end_date.strftime("%Y-%m-%d")}  
**Days:** 7

## Summary
- **Total Transactions:** {transaction_count}
- **Total Spent:** ${total_spent:.2f}
- **Total Income:** ${total_income:.2f}
- **Net:** ${total_income - total_spent:.2f}

## Spending by Category
"""
    
    for category, total in category_breakdown:
        percentage = (total / total_spent * 100) if total_spent > 0 else 0
        report += f"- **{category or 'Uncategorized'}:** ${total:.2f} ({percentage:.1f}%)\n"
    
    report += "\n## Recent Transactions\n\n"
    report += "| Date | Description | Amount | Category |\n"
    report += "|------|-------------|--------|----------|\n"
    
    for date, desc, amt, cat in transactions[:20]:  # Show last 20
        desc_short = desc[:40] + "..." if len(desc) > 40 else desc
        report += f"| {date} | {desc_short} | ${amt:.2f} | {cat or 'N/A'} |\n"
    
    if len(transactions) > 20:
        report += f"\n*... and {len(transactions) - 20} more transactions*\n"
    
    # Add alerts and insights
    if findings.get("alerts"):
        report += "\n## ⚠️ Alerts\n\n"
        for alert in findings["alerts"][:5]:
            report += f"- **{alert['severity'].upper()}:** {alert['message']}\n"
    
    if findings.get("insights"):
        report += "\n## 💡 Insights\n\n"
        for insight in findings["insights"][:5]:
            report += f"- {insight}\n"
    
    if findings.get("recommendations"):
        report += "\n## 💬 Recommendations\n\n"
        for rec in findings["recommendations"]:
            report += f"- {rec}\n"
    
    return report


def generate_monthly_report() -> str:
    """Generate monthly financial report"""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    
    # Get current month
    now = datetime.now()
    month_start = now.replace(day=1).strftime("%Y-%m-%d")
    
    # Get previous month for comparison
    if now.month == 1:
        prev_month_start = now.replace(year=now.year-1, month=12, day=1).strftime("%Y-%m-%d")
        prev_month_end = now.replace(year=now.year-1, month=12, day=31).strftime("%Y-%m-%d")
    else:
        prev_month_start = now.replace(month=now.month-1, day=1).strftime("%Y-%m-%d")
        # Get last day of previous month
        prev_month_end = (now.replace(month=now.month, day=1) - timedelta(days=1)).strftime("%Y-%m-%d")
    
    # Current month totals
    cur.execute("""
        SELECT 
            COUNT(*) as count,
            SUM(CASE WHEN amount < 0 THEN ABS(amount) ELSE 0 END) as spent,
            SUM(CASE WHEN amount > 0 THEN amount ELSE 0 END) as income
        FROM transactions
        WHERE tx_date >= ?
    """, (month_start,))
    
    current = cur.fetchone()
    
    # Previous month totals
    cur.execute("""
        SELECT 
            COUNT(*) as count,
            SUM(CASE WHEN amount < 0 THEN ABS(amount) ELSE 0 END) as spent,
            SUM(CASE WHEN amount > 0 THEN amount ELSE 0 END) as income
        FROM transactions
        WHERE tx_date >= ? AND tx_date <= ?
    """, (prev_month_start, prev_month_end))
    
    previous = cur.fetchone()
    
    # Category comparison
    cur.execute("""
        SELECT category, SUM(ABS(amount)) as total
        FROM transactions
        WHERE tx_date >= ? AND amount < 0 AND category IS NOT NULL
        GROUP BY category
        ORDER BY total DESC
    """, (month_start,))
    
    current_categories = dict(cur.fetchall())
    
    cur.execute("""
        SELECT category, SUM(ABS(amount)) as total
        FROM transactions
        WHERE tx_date >= ? AND tx_date <= ? AND amount < 0 AND category IS NOT NULL
        GROUP BY category
        ORDER BY total DESC
    """, (prev_month_start, prev_month_end))
    
    prev_categories = dict(cur.fetchall())
    con.close()
    
    # Get subscriptions
    subscriptions = detect_subscriptions()
    
    # Generate markdown
    report = f"""# Monthly Financial Report
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

## Current Month Summary ({now.strftime('%B %Y')})
- **Total Transactions:** {current[0] or 0}
- **Total Spent:** ${current[1] or 0:.2f}
- **Total Income:** ${current[2] or 0:.2f}
- **Net:** ${(current[2] or 0) - (current[1] or 0):.2f}

## Previous Month Comparison
- **Total Transactions:** {previous[0] or 0} ({current[0] - previous[0] if current[0] and previous[0] else 0:+d})
- **Total Spent:** ${previous[1] or 0:.2f} ({((current[1] or 0) - (previous[1] or 0)):+.2f})
- **Total Income:** ${previous[2] or 0:.2f} ({((current[2] or 0) - (previous[2] or 0)):+.2f})

## Category Breakdown & Trends
"""
    
    all_categories = set(current_categories.keys()) | set(prev_categories.keys())
    for category in sorted(all_categories, key=lambda x: current_categories.get(x, 0), reverse=True):
        curr = current_categories.get(category, 0)
        prev = prev_categories.get(category, 0)
        change = curr - prev
        change_pct = (change / prev * 100) if prev > 0 else 0
        
        trend_arrow = "📈" if change > 0 else "📉" if change < 0 else "➡️"
        report += f"- **{category or 'Uncategorized'}:** ${curr:.2f} {trend_arrow} "
        report += f"({change:+.2f}, {change_pct:+.1f}%)\n"
    
    # Add subscriptions
    if subscriptions:
        report += "\n## 📅 Detected Subscriptions\n\n"
        for sub in subscriptions[:10]:
            report += f"- **{sub['merchant']}:** ${sub['average_amount']:.2f} "
            report += f"every ~{sub['frequency_days']:.0f} days "
            report += f"(Last: {sub['last_charge_date']})\n"
    
    # Get agent findings
    agent = FinancialAgent()
    findings = agent.decide_what_matters()
    
    if findings.get("alerts"):
        report += "\n## ⚠️ Important Alerts\n\n"
        for alert in findings["alerts"][:10]:
            report += f"- **{alert['severity'].upper()}:** {alert['message']}\n"
    
    if findings.get("recommendations"):
        report += "\n## 💬 Recommendations\n\n"
        for rec in findings["recommendations"]:
            report += f"- {rec}\n"
    
    return report


def save_reports():
    """Generate and save both weekly and monthly reports"""
    # Ensure directory exists
    Path(WEEKLY_REPORT_PATH).parent.mkdir(parents=True, exist_ok=True)
    Path(MONTHLY_REPORT_PATH).parent.mkdir(parents=True, exist_ok=True)
    
    # Generate reports
    weekly = generate_weekly_report()
    monthly = generate_monthly_report()
    
    # Save to files
    with open(WEEKLY_REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(weekly)
    
    with open(MONTHLY_REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(monthly)
    
    print(f"✅ Weekly report saved to {WEEKLY_REPORT_PATH}")
    print(f"✅ Monthly report saved to {MONTHLY_REPORT_PATH}")


if __name__ == "__main__":
    save_reports()

