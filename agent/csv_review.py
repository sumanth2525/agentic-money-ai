"""
Comprehensive CSV Review Agent
Reviews all CSV files, tracks ingestion status, and provides complete analysis
"""
import sqlite3
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from collections import defaultdict
from scripts.config import DB_PATH
from agent.ingest import ingest_chase, read_any, find_col
from agent.review import TransactionReviewAgent


class CSVReviewAgent:
    """
    Agent that reviews all CSV files comprehensively
    """
    
    def __init__(self):
        self.db_path = DB_PATH
        self.raw_dir = Path("data/raw")
    
    def discover_csv_files(self) -> List[Dict]:
        """Discover all CSV/Excel files in data/raw directory"""
        files = []
        
        if not self.raw_dir.exists():
            return files
        
        # Find all CSV files
        for csv_file in self.raw_dir.glob("*.csv"):
            files.append({
                "path": str(csv_file),
                "name": csv_file.name,
                "type": "CSV",
                "size": csv_file.stat().st_size,
                "modified": datetime.fromtimestamp(csv_file.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            })
        
        # Find all Excel files
        for xls_file in self.raw_dir.glob("*.xlsx"):
            files.append({
                "path": str(xls_file),
                "name": xls_file.name,
                "type": "Excel",
                "size": xls_file.stat().st_size,
                "modified": datetime.fromtimestamp(xls_file.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            })
        
        for xls_file in self.raw_dir.glob("*.xls"):
            files.append({
                "path": str(xls_file),
                "name": xls_file.name,
                "type": "Excel",
                "size": xls_file.stat().st_size,
                "modified": datetime.fromtimestamp(xls_file.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            })
        
        return sorted(files, key=lambda x: x["modified"], reverse=True)
    
    def analyze_csv_file(self, file_path: str) -> Dict:
        """
        Analyze a single CSV/Excel file without ingesting
        
        Returns:
            Analysis of the file contents
        """
        try:
            df = read_any(file_path)
            df.columns = [c.strip() for c in df.columns]
            
            # Try to identify columns
            date_col = find_col(df.columns, "transaction date", "posting date", "date", "post date")
            desc_col = find_col(df.columns, "description", "merchant", "name", "details")
            amt_col = find_col(df.columns, "amount", "amt")
            
            analysis = {
                "file": Path(file_path).name,
                "total_rows": len(df),
                "columns": list(df.columns),
                "date_column": date_col,
                "description_column": desc_col,
                "amount_column": amt_col,
                "has_required_columns": bool(date_col and desc_col and amt_col),
                "sample_data": []
            }
            
            # If we have required columns, analyze the data
            if analysis["has_required_columns"]:
                # Get sample transactions
                sample_df = df[[date_col, desc_col, amt_col]].head(5)
                
                # Try to parse amounts
                try:
                    amounts = pd.to_numeric(df[amt_col], errors='coerce')
                    valid_amounts = amounts.dropna()
                    
                    analysis["total_transactions"] = len(valid_amounts)
                    analysis["date_range"] = {
                        "earliest": str(df[date_col].min()) if date_col else None,
                        "latest": str(df[date_col].max()) if date_col else None
                    }
                    analysis["amount_stats"] = {
                        "min": float(valid_amounts.min()) if len(valid_amounts) > 0 else 0,
                        "max": float(valid_amounts.max()) if len(valid_amounts) > 0 else 0,
                        "total": float(valid_amounts.sum()) if len(valid_amounts) > 0 else 0,
                        "average": float(valid_amounts.mean()) if len(valid_amounts) > 0 else 0
                    }
                    
                    # Income vs expenses
                    income = valid_amounts[valid_amounts > 0].sum()
                    expenses = abs(valid_amounts[valid_amounts < 0].sum())
                    
                    analysis["income_expenses"] = {
                        "income": float(income),
                        "expenses": float(expenses),
                        "net": float(income - expenses)
                    }
                    
                    # Sample transactions
                    for _, row in sample_df.iterrows():
                        analysis["sample_data"].append({
                            "date": str(row[date_col]),
                            "description": str(row[desc_col])[:50],
                            "amount": float(row[amt_col]) if pd.notna(row[amt_col]) else 0
                        })
                except Exception as e:
                    analysis["error"] = f"Error analyzing amounts: {str(e)}"
            else:
                analysis["error"] = "Missing required columns (date, description, amount)"
            
            return analysis
            
        except Exception as e:
            return {
                "file": Path(file_path).name,
                "error": f"Error reading file: {str(e)}"
            }
    
    def check_ingestion_status(self, file_path: str) -> Dict:
        """
        Check if a file has been ingested and how many transactions from it
        
        Returns:
            Ingestion status information
        """
        con = sqlite3.connect(self.db_path)
        cur = con.cursor()
        
        file_name = Path(file_path).name
        
        # Check if we can identify transactions from this file
        # (This is approximate since we don't track source file directly)
        # We'll check by date range if possible
        
        try:
            df = read_any(file_path)
            df.columns = [c.strip() for c in df.columns]
            date_col = find_col(df.columns, "transaction date", "posting date", "date", "post date")
            
            if date_col:
                # Get date range from file
                import warnings
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    dates = pd.to_datetime(df[date_col], errors='coerce').dropna()
                if len(dates) > 0:
                    min_date = dates.min().strftime("%Y-%m-%d")
                    max_date = dates.max().strftime("%Y-%m-%d")
                    
                    # Count transactions in database for this date range
                    cur.execute("""
                        SELECT COUNT(*) 
                        FROM transactions 
                        WHERE tx_date >= ? AND tx_date <= ?
                    """, (min_date, max_date))
                    
                    count = cur.fetchone()[0]
                    con.close()
                    
                    return {
                        "file": file_name,
                        "date_range": {"min": min_date, "max": max_date},
                        "transactions_in_db": count,
                        "transactions_in_file": len(df),
                        "ingestion_status": "partial" if count > 0 and count < len(df) else 
                                           "complete" if count >= len(df) else "not_ingested"
                    }
        except:
            pass
        
        con.close()
        return {
            "file": file_name,
            "ingestion_status": "unknown"
        }
    
    def review_all_csv_files(self) -> Dict:
        """
        Comprehensive review of all CSV files
        
        Returns:
            Complete analysis of all CSV files
        """
        print("📁 Discovering CSV files...")
        files = self.discover_csv_files()
        
        if not files:
            return {
                "review_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "total_files": 0,
                "files": [],
                "summary": "No CSV files found in data/raw/"
            }
        
        print(f"   Found {len(files)} file(s)")
        
        file_analyses = []
        total_transactions = 0
        total_income = 0
        total_expenses = 0
        
        print("\n📊 Analyzing each file...")
        for file_info in files:
            print(f"   Analyzing: {file_info['name']}")
            
            # Analyze file
            analysis = self.analyze_csv_file(file_info["path"])
            analysis.update(file_info)
            
            # Check ingestion status
            ingestion_status = self.check_ingestion_status(file_info["path"])
            analysis["ingestion_status"] = ingestion_status
            
            file_analyses.append(analysis)
            
            # Aggregate totals
            if "total_transactions" in analysis:
                total_transactions += analysis.get("total_transactions", 0)
            if "income_expenses" in analysis:
                total_income += analysis["income_expenses"].get("income", 0)
                total_expenses += analysis["income_expenses"].get("expenses", 0)
        
        # Get database summary
        print("\n💾 Checking database status...")
        con = sqlite3.connect(self.db_path)
        cur = con.cursor()
        
        cur.execute("SELECT COUNT(*) FROM transactions")
        db_total = cur.fetchone()[0]
        
        cur.execute("""
            SELECT 
                MIN(tx_date) as earliest,
                MAX(tx_date) as latest,
                COUNT(*) as count,
                SUM(CASE WHEN amount > 0 THEN amount ELSE 0 END) as income,
                SUM(CASE WHEN amount < 0 THEN ABS(amount) ELSE 0 END) as expenses
            FROM transactions
        """)
        
        db_stats = cur.fetchone()
        con.close()
        
        review = {
            "review_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_files": len(files),
            "files": file_analyses,
            "csv_summary": {
                "total_transactions_in_files": total_transactions,
                "total_income_in_files": round(total_income, 2),
                "total_expenses_in_files": round(total_expenses, 2),
                "net_in_files": round(total_income - total_expenses, 2)
            },
            "database_summary": {
                "total_transactions": db_total,
                "earliest_date": db_stats[0] if db_stats[0] else None,
                "latest_date": db_stats[1] if db_stats[1] else None,
                "total_income": round(db_stats[3] or 0, 2),
                "total_expenses": round(db_stats[4] or 0, 2),
                "net": round((db_stats[3] or 0) - (db_stats[4] or 0), 2)
            },
            "ingestion_gap": {
                "files_transactions": total_transactions,
                "db_transactions": db_total,
                "missing": max(0, total_transactions - db_total),
                "coverage_percent": round((db_total / total_transactions * 100) if total_transactions > 0 else 0, 1)
            }
        }
        
        return review
    
    def generate_csv_review_report(self, review: Dict) -> str:
        """Generate markdown report for CSV review"""
        report = f"""# Comprehensive CSV File Review Report
Generated: {review['review_date']}

## Overview
- **Total CSV/Excel Files Found:** {review['total_files']}
- **Review Date:** {review['review_date']}

## File Summary

### CSV Files Analysis
- **Total Transactions in Files:** {review['csv_summary']['total_transactions_in_files']}
- **Total Income (from files):** ${review['csv_summary']['total_income_in_files']:.2f}
- **Total Expenses (from files):** ${review['csv_summary']['total_expenses_in_files']:.2f}
- **Net (from files):** ${review['csv_summary']['net_in_files']:.2f}

### Database Status
- **Total Transactions in Database:** {review['database_summary']['total_transactions']}
- **Earliest Date:** {review['database_summary']['earliest_date'] or 'N/A'}
- **Latest Date:** {review['database_summary']['latest_date'] or 'N/A'}
- **Total Income (in DB):** ${review['database_summary']['total_income']:.2f}
- **Total Expenses (in DB):** ${review['database_summary']['total_expenses']:.2f}
- **Net (in DB):** ${review['database_summary']['net']:.2f}

### Ingestion Status
- **Coverage:** {review['ingestion_gap']['coverage_percent']}%
- **Missing Transactions:** {review['ingestion_gap']['missing']}
- **Status:** {'✅ Complete' if review['ingestion_gap']['coverage_percent'] >= 95 else '⚠️ Incomplete' if review['ingestion_gap']['coverage_percent'] > 0 else '❌ Not Ingested'}

## Detailed File Analysis

"""
        
        for file_info in review['files']:
            report += f"### {file_info['name']}\n\n"
            report += f"- **Type:** {file_info['type']}\n"
            report += f"- **Size:** {file_info['size']:,} bytes\n"
            report += f"- **Modified:** {file_info['modified']}\n"
            
            if 'error' in file_info:
                report += f"- **Status:** ❌ Error - {file_info['error']}\n\n"
                continue
            
            if file_info.get('has_required_columns'):
                report += f"- **Total Rows:** {file_info.get('total_transactions', 'N/A')}\n"
                
                if 'date_range' in file_info:
                    report += f"- **Date Range:** {file_info['date_range'].get('earliest', 'N/A')} to {file_info['date_range'].get('latest', 'N/A')}\n"
                
                if 'amount_stats' in file_info:
                    stats = file_info['amount_stats']
                    report += f"- **Amount Range:** ${stats['min']:.2f} to ${stats['max']:.2f}\n"
                    report += f"- **Total Amount:** ${stats['total']:.2f}\n"
                    report += f"- **Average:** ${stats['average']:.2f}\n"
                
                if 'income_expenses' in file_info:
                    ie = file_info['income_expenses']
                    report += f"- **Income:** ${ie['income']:.2f}\n"
                    report += f"- **Expenses:** ${ie['expenses']:.2f}\n"
                    report += f"- **Net:** ${ie['net']:.2f}\n"
            else:
                report += f"- **Status:** ⚠️ Missing required columns\n"
                report += f"- **Found Columns:** {', '.join(file_info.get('columns', []))}\n"
            
            # Ingestion status
            if 'ingestion_status' in file_info:
                status = file_info['ingestion_status']
                ingestion = status.get('ingestion_status', 'unknown')
                if ingestion == 'complete':
                    report += f"- **Ingestion:** ✅ Complete ({status.get('transactions_in_db', 0)} transactions)\n"
                elif ingestion == 'partial':
                    report += f"- **Ingestion:** ⚠️ Partial ({status.get('transactions_in_db', 0)}/{status.get('transactions_in_file', 0)} transactions)\n"
                elif ingestion == 'not_ingested':
                    report += f"- **Ingestion:** ❌ Not ingested\n"
                else:
                    report += f"- **Ingestion:** ❓ Unknown\n"
            
            # Sample data
            if file_info.get('sample_data'):
                report += f"\n**Sample Transactions:**\n\n"
                report += "| Date | Description | Amount |\n"
                report += "|------|-------------|--------|\n"
                for sample in file_info['sample_data'][:5]:
                    report += f"| {sample['date']} | {sample['description']} | ${sample['amount']:.2f} |\n"
            
            report += "\n---\n\n"
        
        # Recommendations
        report += "## 💡 Recommendations\n\n"
        
        if review['ingestion_gap']['coverage_percent'] < 100:
            report += f"- ⚠️ **Ingestion Incomplete:** {review['ingestion_gap']['missing']} transactions missing. Run `python scripts/run_agent.py` to ingest.\n"
        
        not_ingested = [f for f in review['files'] if f.get('ingestion_status', {}).get('ingestion_status') == 'not_ingested']
        if not_ingested:
            report += f"- 📁 **{len(not_ingested)} file(s) not ingested yet.** Process them to include in analysis.\n"
        
        has_errors = [f for f in review['files'] if 'error' in f]
        if has_errors:
            report += f"- ❌ **{len(has_errors)} file(s) have errors.** Check file formats and column names.\n"
        
        missing_columns = [f for f in review['files'] if not f.get('has_required_columns') and 'error' not in f]
        if missing_columns:
            report += f"- ⚠️ **{len(missing_columns)} file(s) missing required columns.** Ensure files have date, description, and amount columns.\n"
        
        if review['ingestion_gap']['coverage_percent'] >= 95:
            report += "- ✅ **Ingestion looks complete!** All transactions appear to be in the database.\n"
        
        return report


def run_csv_review() -> Dict:
    """Run comprehensive CSV review"""
    agent = CSVReviewAgent()
    return agent.review_all_csv_files()


if __name__ == "__main__":
    import sys
    from pathlib import Path
    
    print("📁 Comprehensive CSV Review Agent\n")
    print("=" * 60)
    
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
    print(f"Total Transactions (in files): {review['csv_summary']['total_transactions_in_files']}")
    print(f"Total Transactions (in DB): {review['database_summary']['total_transactions']}")
    print(f"Ingestion Coverage: {review['ingestion_gap']['coverage_percent']}%")
    print(f"Missing Transactions: {review['ingestion_gap']['missing']}")
    
    print(f"\n✅ CSV review report saved to {report_path}")

