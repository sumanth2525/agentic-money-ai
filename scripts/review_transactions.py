"""
Standalone script to run comprehensive transaction review
Usage: python scripts/review_transactions.py [days]
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.init_db import init_db
from agent.review import TransactionReviewAgent


def main():
    """Run comprehensive transaction review"""
    print("🔍 Comprehensive Transaction Review Agent\n")
    print("=" * 60)
    
    # Initialize database if needed
    print("\n[1/2] Checking database...")
    init_db()
    
    # Get days parameter
    days = None
    if len(sys.argv) > 1:
        try:
            days = int(sys.argv[1])
            print(f"   Reviewing last {days} days")
        except ValueError:
            print("   ⚠️  Invalid days parameter, reviewing all transactions")
    else:
        print("   Reviewing all transactions")
    
    # Run comprehensive review
    print("\n[2/2] Running comprehensive review...")
    agent = TransactionReviewAgent()
    review = agent.comprehensive_review(days=days)
    
    # Generate report
    report = agent.generate_review_report(review)
    
    # Save report
    from pathlib import Path
    report_path = Path("data/reports/comprehensive_review.md")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    
    # Print summary
    print("\n" + "=" * 60)
    print("📊 REVIEW SUMMARY")
    print("=" * 60)
    print(f"Transactions Reviewed: {review['summary']['total_transactions']}")
    print(f"Total Income: ${review['summary']['total_income']:.2f}")
    print(f"Total Expenses: ${review['summary']['total_expenses']:.2f}")
    print(f"Net: ${review['summary']['net']:.2f}")
    print(f"\n⚠️  Anomalies Found: {review['anomalies']['suspicious_transactions']}")
    print(f"   - Duplicates: {review['anomalies']['duplicates']}")
    print(f"   - High-value: {review['anomalies']['high_value']}")
    print(f"   - Spending spikes: {review['anomalies']['spending_spikes']}")
    print(f"\n📅 Subscriptions: {review['subscriptions']['count']} (${review['subscriptions']['total_monthly']:.2f}/month)")
    print(f"\n💡 Insights: {len(review['insights'])}")
    print(f"💬 Recommendations: {len(review['recommendations'])}")
    
    print(f"\n✅ Comprehensive report saved to {report_path}")
    print("\n💡 Review the report for detailed analysis and recommendations")


if __name__ == "__main__":
    main()

