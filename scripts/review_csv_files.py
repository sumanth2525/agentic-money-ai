"""
Standalone script to review all CSV files comprehensively
Usage: python scripts/review_csv_files.py
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.init_db import init_db
from agent.csv_review import CSVReviewAgent


def main():
    """Run comprehensive CSV file review"""
    print("📁 Comprehensive CSV File Review Agent\n")
    print("=" * 60)
    
    # Initialize database if needed
    print("\n[1/2] Checking database...")
    init_db()
    
    # Run CSV review
    print("\n[2/2] Reviewing all CSV files...")
    agent = CSVReviewAgent()
    review = agent.review_all_csv_files()
    
    # Generate report
    report = agent.generate_csv_review_report(review)
    
    # Save report
    report_path = Path("data/reports/csv_review_report.md")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    
    # Print summary
    print("\n" + "=" * 60)
    print("📊 CSV REVIEW SUMMARY")
    print("=" * 60)
    print(f"Files Found: {review['total_files']}")
    
    if review['total_files'] > 0:
        print(f"\n📄 File Details:")
        for file_info in review['files']:
            status_icon = "✅" if file_info.get('has_required_columns') else "⚠️"
            if 'error' in file_info:
                status_icon = "❌"
            print(f"   {status_icon} {file_info['name']}")
            if 'total_transactions' in file_info:
                print(f"      Transactions: {file_info['total_transactions']}")
        
        print(f"\n📊 Summary:")
        print(f"   Total Transactions (in files): {review['csv_summary']['total_transactions_in_files']}")
        print(f"   Total Transactions (in DB): {review['database_summary']['total_transactions']}")
        print(f"   Ingestion Coverage: {review['ingestion_gap']['coverage_percent']}%")
        print(f"   Missing Transactions: {review['ingestion_gap']['missing']}")
        
        if review['ingestion_gap']['coverage_percent'] < 100:
            print(f"\n⚠️  Recommendation: Run ingestion to process missing transactions")
            print(f"   Command: python scripts/run_agent.py")
    else:
        print("\n⚠️  No CSV files found in data/raw/")
        print("   Place your bank statement CSV/Excel files in data/raw/")
    
    print(f"\n✅ CSV review report saved to {report_path}")


if __name__ == "__main__":
    main()

