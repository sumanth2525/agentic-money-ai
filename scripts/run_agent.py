"""
Main script to run the Agentic Money AI agent
One command to run everything: ingest → categorize → detect → decide → report
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.init_db import init_db
from scripts.config import DB_PATH
from agent.ingest import ingest_directory
from agent.categorize import categorize_all
from agent.detect import run_all_detections
from agent.decide import run_agent
from agent.report import save_reports
from agent.review import run_comprehensive_review
from agent.csv_review import CSVReviewAgent


def main():
    """Run the complete agent pipeline"""
    print("🤖 Agentic Money AI - Starting Agent Loop\n")
    print("=" * 60)
    
    # Step 1: Initialize database if needed
    print("\n[1/8] Initializing database...")
    init_db()
    
    # Step 2: Review CSV files before ingestion
    print("\n[2/8] Reviewing CSV files...")
    csv_agent = CSVReviewAgent()
    csv_review = csv_agent.review_all_csv_files()
    print(f"   📁 Found {csv_review['total_files']} CSV/Excel file(s)")
    if csv_review['total_files'] > 0:
        print(f"   📊 {csv_review['csv_summary']['total_transactions_in_files']} transactions in files")
        print(f"   💾 {csv_review['database_summary']['total_transactions']} transactions in database")
        coverage = csv_review['ingestion_gap']['coverage_percent']
        if coverage < 100:
            print(f"   ⚠️  Ingestion coverage: {coverage}% ({csv_review['ingestion_gap']['missing']} missing)")
        else:
            print(f"   ✅ Ingestion coverage: {coverage}%")
    
    # Step 3: Ingest new transactions
    print("\n[3/8] Ingesting transactions from data/raw/...")
    raw_dir = Path("data/raw")
    if raw_dir.exists():
        results = ingest_directory(str(raw_dir))
        total_ingested = sum(results.values())
        if total_ingested == 0:
            print("   ℹ️  No new transactions found")
        else:
            print(f"   ✅ Ingested {total_ingested} new transactions")
    else:
        print("   ⚠️  data/raw/ directory not found. Creating it...")
        raw_dir.mkdir(parents=True, exist_ok=True)
        print("   💡 Place your CSV/Excel bank statements in data/raw/")
    
    # Step 4: Categorize transactions
    print("\n[4/8] Categorizing transactions...")
    categorize_all()
    
    # Step 5: Detect anomalies
    print("\n[5/8] Detecting anomalies...")
    run_all_detections()
    
    # Step 6: Agent decides what matters
    print("\n[6/8] Agent analyzing and deciding...")
    findings = run_agent()
    
    print(f"\n   📊 Summary:")
    print(f"      - Alerts: {len(findings.get('alerts', []))}")
    print(f"      - Insights: {len(findings.get('insights', []))}")
    print(f"      - Recommendations: {len(findings.get('recommendations', []))}")
    
    if findings.get('summary'):
        summary = findings['summary']
        print(f"      - Transactions (30d): {summary.get('transaction_count', 0)}")
        print(f"      - Total Spent (30d): ${summary.get('total_spent', 0):.2f}")
        print(f"      - Net (30d): ${summary.get('net', 0):.2f}")
    
    # Step 7: Generate reports
    print("\n[7/8] Generating reports...")
    save_reports()
    
    # Save CSV review report
    csv_report = csv_agent.generate_csv_review_report(csv_review)
    csv_report_path = Path("data/reports/csv_review_report.md")
    with open(csv_report_path, "w", encoding="utf-8") as f:
        f.write(csv_report)
    print(f"   ✅ CSV review report saved")
    
    # Comprehensive transaction review
    print("\n[8/8] Running comprehensive transaction review...")
    review = run_comprehensive_review(days=30)  # Review last 30 days
    
    # Save comprehensive review report
    from agent.review import TransactionReviewAgent
    review_agent = TransactionReviewAgent()
    review_report = review_agent.generate_review_report(review)
    
    review_path = Path("data/reports/comprehensive_review.md")
    review_path.parent.mkdir(parents=True, exist_ok=True)
    with open(review_path, "w", encoding="utf-8") as f:
        f.write(review_report)
    
    print(f"   ✅ Comprehensive review complete: {review['summary']['total_transactions']} transactions analyzed")
    
    print("\n" + "=" * 60)
    print("✅ Agent loop complete!")
    print("\n📄 Reports available at:")
    print("   - data/reports/weekly_report.md")
    print("   - data/reports/monthly_report.md")
    print("   - data/reports/comprehensive_review.md")
    print("   - data/reports/csv_review_report.md")
    print("\n💡 Next steps:")
    print("   - Review the reports")
    print("   - Check for alerts and recommendations")
    print("   - Add new CSV files to data/raw/ and run again")


if __name__ == "__main__":
    main()

