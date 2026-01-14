"""
Comprehensive Transaction Review Agent
Reviews all transactions and provides detailed analysis, insights, and recommendations
"""
import sqlite3
from datetime import datetime, timedelta
from collections import defaultdict
from typing import Dict, List, Optional
from scripts.config import DB_PATH
from agent.detect import (
    detect_duplicates,
    detect_subscriptions,
    detect_spending_spikes,
    detect_high_value_transactions
)
from agent.categorize import get_category_stats


class TransactionReviewAgent:
    """
    Comprehensive agent that reviews all transactions and provides detailed analysis
    """
    
    def __init__(self):
        self.db_path = DB_PATH
    
    def get_all_transactions(self, start_date: Optional[str] = None, 
                           end_date: Optional[str] = None,
                           limit: Optional[int] = None) -> List[Dict]:
        """Get all transactions with optional date filtering"""
        con = sqlite3.connect(self.db_path)
        cur = con.cursor()
        
        query = """
            SELECT id, tx_date, description, amount, category, source
            FROM transactions
            WHERE 1=1
        """
        params = []
        
        if start_date:
            query += " AND tx_date >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND tx_date <= ?"
            params.append(end_date)
        
        query += " ORDER BY tx_date DESC, id DESC"
        
        if limit:
            query += " LIMIT ?"
            params.append(limit)
        
        cur.execute(query, params)
        results = cur.fetchall()
        con.close()
        
        transactions = []
        for tx_id, date, desc, amt, cat, source in results:
            transactions.append({
                "id": tx_id,
                "date": date,
                "description": desc,
                "amount": amt,
                "category": cat or "Uncategorized",
                "source": source or "unknown"
            })
        
        return transactions
    
    def analyze_transaction_patterns(self, transactions: List[Dict]) -> Dict:
        """Analyze patterns in transactions"""
        if not transactions:
            return {}
        
        patterns = {
            "merchant_frequency": defaultdict(int),
            "amount_distribution": {
                "min": float('inf'),
                "max": float('-inf'),
                "total": 0,
                "count": 0,
                "average": 0
            },
            "daily_spending": defaultdict(float),
            "category_distribution": defaultdict(float),
            "income_vs_expenses": {
                "income": 0,
                "expenses": 0,
                "net": 0
            }
        }
        
        for tx in transactions:
            amt = tx["amount"]
            
            # Merchant frequency
            merchant = tx["description"][:30]  # First 30 chars as merchant identifier
            patterns["merchant_frequency"][merchant] += 1
            
            # Amount distribution
            abs_amt = abs(amt)
            patterns["amount_distribution"]["min"] = min(patterns["amount_distribution"]["min"], abs_amt)
            patterns["amount_distribution"]["max"] = max(patterns["amount_distribution"]["max"], abs_amt)
            patterns["amount_distribution"]["total"] += abs_amt
            patterns["amount_distribution"]["count"] += 1
            
            # Daily spending
            patterns["daily_spending"][tx["date"]] += abs_amt if amt < 0 else 0
            
            # Category distribution
            patterns["category_distribution"][tx["category"]] += abs_amt if amt < 0 else 0
            
            # Income vs expenses
            if amt > 0:
                patterns["income_vs_expenses"]["income"] += amt
            else:
                patterns["income_vs_expenses"]["expenses"] += abs(amt)
        
        # Calculate average
        if patterns["amount_distribution"]["count"] > 0:
            patterns["amount_distribution"]["average"] = (
                patterns["amount_distribution"]["total"] / 
                patterns["amount_distribution"]["count"]
            )
        
        patterns["income_vs_expenses"]["net"] = (
            patterns["income_vs_expenses"]["income"] - 
            patterns["income_vs_expenses"]["expenses"]
        )
        
        # Round values
        patterns["amount_distribution"]["min"] = round(patterns["amount_distribution"]["min"], 2)
        patterns["amount_distribution"]["max"] = round(patterns["amount_distribution"]["max"], 2)
        patterns["amount_distribution"]["total"] = round(patterns["amount_distribution"]["total"], 2)
        patterns["amount_distribution"]["average"] = round(patterns["amount_distribution"]["average"], 2)
        
        return patterns
    
    def identify_suspicious_transactions(self, transactions: List[Dict]) -> List[Dict]:
        """Identify potentially suspicious or unusual transactions"""
        suspicious = []
        
        # Get duplicates
        duplicates = detect_duplicates()
        duplicate_ids = {d["transaction_id"] for d in duplicates}
        
        # Get high-value transactions
        high_value = detect_high_value_transactions()
        high_value_ids = {h["transaction_id"] for h in high_value}
        
        for tx in transactions:
            flags = []
            
            # Check if duplicate
            if tx["id"] in duplicate_ids:
                flags.append("duplicate")
            
            # Check if high value
            if tx["id"] in high_value_ids:
                flags.append("high_value")
            
            # Check for unusual patterns
            if tx["category"] == "Uncategorized" and abs(tx["amount"]) > 50:
                flags.append("uncategorized_large")
            
            # Check for negative amounts that are unusually large
            if tx["amount"] < -500:
                flags.append("large_expense")
            
            if flags:
                suspicious.append({
                    "transaction": tx,
                    "flags": flags,
                    "severity": "high" if "duplicate" in flags else "medium"
                })
        
        return suspicious
    
    def get_merchant_insights(self, transactions: List[Dict]) -> Dict:
        """Get insights about merchants and spending patterns"""
        merchant_data = defaultdict(lambda: {
            "count": 0,
            "total": 0,
            "dates": [],
            "categories": set()
        })
        
        for tx in transactions:
            merchant = tx["description"][:40].strip()
            merchant_data[merchant]["count"] += 1
            merchant_data[merchant]["total"] += abs(tx["amount"]) if tx["amount"] < 0 else 0
            merchant_data[merchant]["dates"].append(tx["date"])
            merchant_data[merchant]["categories"].add(tx["category"])
        
        # Find top merchants
        top_merchants = sorted(
            merchant_data.items(),
            key=lambda x: x[1]["total"],
            reverse=True
        )[:10]
        
        # Find frequent merchants (potential subscriptions)
        frequent_merchants = [
            (merchant, data) for merchant, data in merchant_data.items()
            if data["count"] >= 3 and len(set(data["dates"])) >= 2
        ]
        
        return {
            "top_merchants": [
                {
                    "merchant": merchant,
                    "total_spent": round(data["total"], 2),
                    "transaction_count": data["count"],
                    "categories": list(data["categories"])
                }
                for merchant, data in top_merchants
            ],
            "frequent_merchants": [
                {
                    "merchant": merchant,
                    "count": data["count"],
                    "total": round(data["total"], 2),
                    "frequency": len(set(data["dates"]))
                }
                for merchant, data in frequent_merchants[:10]
            ]
        }
    
    def get_temporal_insights(self, transactions: List[Dict]) -> Dict:
        """Analyze spending patterns over time"""
        if not transactions:
            return {}
        
        # Group by week
        weekly_spending = defaultdict(float)
        monthly_spending = defaultdict(float)
        
        for tx in transactions:
            if tx["amount"] < 0:
                date_obj = datetime.strptime(tx["date"], "%Y-%m-%d")
                week_key = f"{date_obj.year}-W{date_obj.isocalendar()[1]}"
                month_key = f"{date_obj.year}-{date_obj.month:02d}"
                
                weekly_spending[week_key] += abs(tx["amount"])
                monthly_spending[month_key] += abs(tx["amount"])
        
        # Find trends
        weekly_trend = sorted(weekly_spending.items())[-4:]  # Last 4 weeks
        monthly_trend = sorted(monthly_spending.items())[-3:]  # Last 3 months
        
        return {
            "weekly_spending": [
                {"period": week, "total": round(amount, 2)}
                for week, amount in weekly_trend
            ],
            "monthly_spending": [
                {"period": month, "total": round(amount, 2)}
                for month, amount in monthly_trend
            ],
            "spending_velocity": self._calculate_velocity(weekly_trend)
        }
    
    def _calculate_velocity(self, weekly_data: List) -> str:
        """Calculate spending velocity trend"""
        if len(weekly_data) < 2:
            return "insufficient_data"
        
        amounts = [amt for _, amt in weekly_data]
        if amounts[-1] > amounts[0] * 1.2:
            return "increasing"
        elif amounts[-1] < amounts[0] * 0.8:
            return "decreasing"
        else:
            return "stable"
    
    def comprehensive_review(self, days: Optional[int] = None) -> Dict:
        """
        Perform comprehensive review of all transactions
        
        Args:
            days: Number of days to review (None = all transactions)
        
        Returns:
            Comprehensive review report
        """
        print("🔍 Starting comprehensive transaction review...")
        
        # Determine date range
        end_date = datetime.now().strftime("%Y-%m-%d")
        start_date = None
        if days:
            start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        
        # Get all transactions
        print(f"  📊 Loading transactions{' (last ' + str(days) + ' days)' if days else ' (all time)'}...")
        transactions = self.get_all_transactions(start_date=start_date, end_date=end_date)
        print(f"  ✅ Loaded {len(transactions)} transactions")
        
        if not transactions:
            return {
                "summary": "No transactions found",
                "transactions_count": 0
            }
        
        # Analyze patterns
        print("  🔎 Analyzing transaction patterns...")
        patterns = self.analyze_transaction_patterns(transactions)
        
        # Identify suspicious transactions
        print("  ⚠️  Identifying suspicious transactions...")
        suspicious = self.identify_suspicious_transactions(transactions)
        
        # Get merchant insights
        print("  🏪 Analyzing merchant patterns...")
        merchant_insights = self.get_merchant_insights(transactions)
        
        # Get temporal insights
        print("  📅 Analyzing temporal patterns...")
        temporal_insights = self.get_temporal_insights(transactions)
        
        # Get category stats
        print("  📂 Analyzing category distribution...")
        category_stats = get_category_stats()
        
        # Get subscriptions
        print("  🔔 Detecting subscriptions...")
        subscriptions = detect_subscriptions()
        
        # Get high-value transactions
        print("  💰 Detecting high-value transactions...")
        high_value = detect_high_value_transactions()
        
        # Get spending spikes
        print("  📈 Detecting spending spikes...")
        spikes = detect_spending_spikes()
        
        # Compile comprehensive review
        review = {
            "review_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "period": {
                "start_date": start_date or "all_time",
                "end_date": end_date,
                "days_covered": days or "all"
            },
            "summary": {
                "total_transactions": len(transactions),
                "total_income": round(patterns["income_vs_expenses"]["income"], 2),
                "total_expenses": round(patterns["income_vs_expenses"]["expenses"], 2),
                "net": round(patterns["income_vs_expenses"]["net"], 2),
                "average_transaction": patterns["amount_distribution"]["average"],
                "largest_transaction": patterns["amount_distribution"]["max"],
                "smallest_transaction": patterns["amount_distribution"]["min"]
            },
            "patterns": {
                "amount_distribution": patterns["amount_distribution"],
                "category_distribution": {
                    cat: round(amt, 2) 
                    for cat, amt in patterns["category_distribution"].items()
                },
                "top_categories": sorted(
                    patterns["category_distribution"].items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:5]
            },
            "anomalies": {
                "suspicious_transactions": len(suspicious),
                "duplicates": len(detect_duplicates()),
                "high_value": len(high_value),
                "spending_spikes": len(spikes),
                "suspicious_details": suspicious[:10]  # Top 10
            },
            "merchants": merchant_insights,
            "temporal": temporal_insights,
            "subscriptions": {
                "count": len(subscriptions),
                "total_monthly": round(
                    sum(s["average_amount"] * (30 / s["frequency_days"]) for s in subscriptions),
                    2
                ) if subscriptions else 0,
                "details": subscriptions[:10]  # Top 10
            },
            "insights": self._generate_insights(
                patterns, suspicious, merchant_insights, 
                temporal_insights, subscriptions, spikes
            ),
            "recommendations": self._generate_recommendations(
                patterns, suspicious, subscriptions, spikes
            )
        }
        
        print("  ✅ Review complete!")
        return review
    
    def _generate_insights(self, patterns, suspicious, merchants, temporal, 
                          subscriptions, spikes) -> List[str]:
        """Generate human-readable insights"""
        insights = []
        
        # Net income insights
        net = patterns["income_vs_expenses"]["net"]
        if net < 0:
            insights.append(
                f"⚠️  Negative cash flow: Spending exceeds income by ${abs(net):.2f}"
            )
        elif net > 0:
            insights.append(
                f"✅ Positive cash flow: Net savings of ${net:.2f}"
            )
        
        # Category insights
        if patterns.get("category_distribution"):
            cat_dist = patterns["category_distribution"]
            if cat_dist:
                top_category = max(cat_dist.items(), key=lambda x: x[1])
                if top_category:
                    cat, amount = top_category
                    insights.append(
                        f"💰 Top spending category: {cat} (${amount:.2f})"
                    )
        
        # Suspicious transactions
        if suspicious:
            insights.append(
                f"🔍 Found {len(suspicious)} transactions requiring attention"
            )
        
        # Subscriptions
        if subscriptions:
            total_monthly = sum(s["average_amount"] * (30 / s["frequency_days"]) for s in subscriptions)
            insights.append(
                f"📅 {len(subscriptions)} active subscriptions costing ~${total_monthly:.2f}/month"
            )
        
        # Spending velocity
        if temporal.get("spending_velocity") == "increasing":
            insights.append("📈 Spending trend is increasing")
        elif temporal.get("spending_velocity") == "decreasing":
            insights.append("📉 Spending trend is decreasing")
        
        # Top merchant
        if merchants.get("top_merchants"):
            top = merchants["top_merchants"][0]
            insights.append(
                f"🏪 Top merchant: {top['merchant'][:30]} (${top['total_spent']:.2f})"
            )
        
        return insights
    
    def _generate_recommendations(self, patterns, suspicious, subscriptions, spikes) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        # Negative cash flow
        if patterns["income_vs_expenses"]["net"] < 0:
            recommendations.append(
                "💡 Review expenses to identify areas for cost reduction"
            )
        
        # Suspicious transactions
        if suspicious:
            recommendations.append(
                f"🔍 Review {len(suspicious)} flagged transactions for duplicates or errors"
            )
        
        # Subscriptions
        if subscriptions:
            recommendations.append(
                f"📅 Review {len(subscriptions)} subscriptions - cancel any unused services"
            )
        
        # Spending spikes
        if spikes:
            for spike in spikes[:3]:
                recommendations.append(
                    f"📊 {spike['category']} spending increased {spike['increase_ratio']:.1f}x - review if necessary"
                )
        
        # Uncategorized transactions
        uncategorized_pct = (
            patterns["category_distribution"].get("Uncategorized", 0) /
            patterns["income_vs_expenses"]["expenses"] * 100
            if patterns["income_vs_expenses"]["expenses"] > 0 else 0
        )
        if uncategorized_pct > 10:
            recommendations.append(
                f"📂 {uncategorized_pct:.1f}% of spending is uncategorized - improve categorization rules"
            )
        
        return recommendations
    
    def generate_review_report(self, review: Dict) -> str:
        """Generate a markdown report from review data"""
        report = f"""# Comprehensive Transaction Review Report
Generated: {review['review_date']}

## Period
- **Start:** {review['period']['start_date']}
- **End:** {review['period']['end_date']}
- **Days Covered:** {review['period']['days_covered']}

## Summary
- **Total Transactions:** {review['summary']['total_transactions']}
- **Total Income:** ${review['summary']['total_income']:.2f}
- **Total Expenses:** ${review['summary']['total_expenses']:.2f}
- **Net:** ${review['summary']['net']:.2f}
- **Average Transaction:** ${review['summary']['average_transaction']:.2f}
- **Largest Transaction:** ${review['summary']['largest_transaction']:.2f}
- **Smallest Transaction:** ${review['summary']['smallest_transaction']:.2f}

## Spending by Category
"""
        
        for category, amount in review['patterns']['top_categories']:
            percentage = (amount / review['summary']['total_expenses'] * 100) if review['summary']['total_expenses'] > 0 else 0
            report += f"- **{category}:** ${amount:.2f} ({percentage:.1f}%)\n"
        
        report += "\n## Anomalies & Alerts\n\n"
        report += f"- **Suspicious Transactions:** {review['anomalies']['suspicious_transactions']}\n"
        report += f"- **Duplicates Detected:** {review['anomalies']['duplicates']}\n"
        report += f"- **High-Value Transactions:** {review['anomalies']['high_value']}\n"
        report += f"- **Spending Spikes:** {review['anomalies']['spending_spikes']}\n"
        
        if review['anomalies']['suspicious_details']:
            report += "\n### Suspicious Transaction Details\n\n"
            report += "| Date | Description | Amount | Flags |\n"
            report += "|------|-------------|--------|-------|\n"
            for item in review['anomalies']['suspicious_details'][:10]:
                tx = item['transaction']
                flags = ", ".join(item['flags'])
                report += f"| {tx['date']} | {tx['description'][:40]} | ${tx['amount']:.2f} | {flags} |\n"
        
        report += "\n## Top Merchants\n\n"
        report += "| Merchant | Total Spent | Transactions |\n"
        report += "|----------|-------------|--------------|\n"
        for merchant in review['merchants']['top_merchants'][:10]:
            report += f"| {merchant['merchant'][:40]} | ${merchant['total_spent']:.2f} | {merchant['transaction_count']} |\n"
        
        if review['subscriptions']['count'] > 0:
            report += "\n## Active Subscriptions\n\n"
            report += f"**Total:** {review['subscriptions']['count']} subscriptions\n"
            report += f"**Estimated Monthly Cost:** ${review['subscriptions']['total_monthly']:.2f}\n\n"
            report += "| Merchant | Amount | Frequency | Last Charge |\n"
            report += "|----------|--------|-----------|-------------|\n"
            for sub in review['subscriptions']['details']:
                report += f"| {sub['merchant']} | ${sub['average_amount']:.2f} | ~{sub['frequency_days']:.0f} days | {sub['last_charge_date']} |\n"
        
        if review['temporal'].get('weekly_spending'):
            report += "\n## Weekly Spending Trend\n\n"
            for week in review['temporal']['weekly_spending']:
                report += f"- **{week['period']}:** ${week['total']:.2f}\n"
        
        report += "\n## 💡 Key Insights\n\n"
        for insight in review['insights']:
            report += f"- {insight}\n"
        
        report += "\n## 💬 Recommendations\n\n"
        for rec in review['recommendations']:
            report += f"- {rec}\n"
        
        return report


def run_comprehensive_review(days: Optional[int] = None) -> Dict:
    """Run comprehensive transaction review"""
    agent = TransactionReviewAgent()
    return agent.comprehensive_review(days=days)


if __name__ == "__main__":
    import sys
    
    days = None
    if len(sys.argv) > 1:
        try:
            days = int(sys.argv[1])
        except ValueError:
            print("Usage: python -m agent.review [days]")
            sys.exit(1)
    
    review = run_comprehensive_review(days=days)
    
    # Print summary
    print("\n" + "=" * 60)
    print("📊 REVIEW SUMMARY")
    print("=" * 60)
    print(f"Transactions Reviewed: {review['summary']['total_transactions']}")
    print(f"Total Income: ${review['summary']['total_income']:.2f}")
    print(f"Total Expenses: ${review['summary']['total_expenses']:.2f}")
    print(f"Net: ${review['summary']['net']:.2f}")
    print(f"\nAnomalies Found: {review['anomalies']['suspicious_transactions']}")
    print(f"Subscriptions: {review['subscriptions']['count']}")
    print(f"\nInsights: {len(review['insights'])}")
    print(f"Recommendations: {len(review['recommendations'])}")
    
    # Generate and save report
    agent = TransactionReviewAgent()
    report = agent.generate_review_report(review)
    
    from pathlib import Path
    report_path = Path("data/reports/comprehensive_review.md")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    
    print(f"\n✅ Comprehensive report saved to {report_path}")

