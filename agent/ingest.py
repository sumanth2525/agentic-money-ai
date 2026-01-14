"""
Ingest bank statements (CSV/Excel) into the database
"""
import pandas as pd
import sqlite3
import hashlib
from pathlib import Path
from scripts.config import DB_PATH


def make_hash(date: str, desc: str, amt: float) -> str:
    """Create a unique hash for a transaction to detect duplicates"""
    raw = f"{date}|{desc}|{amt}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def read_any(path: str) -> pd.DataFrame:
    """Read CSV or Excel file"""
    p = Path(path)
    if p.suffix.lower() == ".csv":
        return pd.read_csv(p)
    if p.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(p)
    raise ValueError(f"Unsupported file type: {p.suffix}")


def find_col(cols: list, *candidates: str) -> str:
    """Find a column by name (case-insensitive, flexible matching)"""
    cols_lower = {c.lower().strip(): c for c in cols}
    
    # Exact match first
    for cand in candidates:
        cand_lower = cand.lower().strip()
        if cand_lower in cols_lower:
            return cols_lower[cand_lower]
    
    # Partial match
    for cand in candidates:
        cand_lower = cand.lower().strip()
        for c_low, orig in cols_lower.items():
            if cand_lower in c_low or c_low in cand_lower:
                return orig
    
    return None


def normalize_date(date_str) -> str:
    """Normalize date string to YYYY-MM-DD format"""
    try:
        # Try parsing with pandas
        date_obj = pd.to_datetime(date_str)
        return date_obj.strftime("%Y-%m-%d")
    except:
        # Fallback: try common formats
        for fmt in ["%m/%d/%Y", "%Y-%m-%d", "%m-%d-%Y"]:
            try:
                from datetime import datetime
                return datetime.strptime(str(date_str), fmt).strftime("%Y-%m-%d")
            except:
                continue
        return str(date_str)


def ingest_chase(file_path: str, source: str = "chase") -> int:
    """
    Ingest Chase bank statement (CSV/Excel) into database
    
    Args:
        file_path: Path to the CSV/Excel file
        source: Source identifier (default: "chase")
    
    Returns:
        Number of new transactions inserted
    """
    df = read_any(file_path)
    df.columns = [c.strip() for c in df.columns]

    # Try to find date column (multiple possible names)
    date_col = find_col(df.columns, "transaction date", "posting date", "date", "post date")
    desc_col = find_col(df.columns, "description", "merchant", "name", "details")
    amt_col = find_col(df.columns, "amount", "amt")

    if not (date_col and desc_col and amt_col):
        raise RuntimeError(
            f"Could not detect required columns.\n"
            f"Found columns: {list(df.columns)}\n"
            f"Need something like: Transaction Date, Description, Amount"
        )

    # Extract and clean data
    df = df[[date_col, desc_col, amt_col]].copy()
    df[date_col] = df[date_col].apply(normalize_date)
    df[desc_col] = df[desc_col].astype(str).str.strip()
    df[amt_col] = pd.to_numeric(df[amt_col], errors='coerce')
    
    # Remove rows with invalid amounts
    df = df.dropna(subset=[amt_col])

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    inserted = 0
    skipped = 0
    
    for _, r in df.iterrows():
        date = str(r[date_col])
        desc = str(r[desc_col])
        amt = float(r[amt_col])
        
        # Skip zero amounts
        if amt == 0:
            continue
            
        h = make_hash(date, desc, amt)
        
        try:
            cur.execute("""
            INSERT INTO transactions (tx_date, description, amount, category, source, tx_hash)
            VALUES (?, ?, ?, NULL, ?, ?)
            """, (date, desc, amt, source, h))
            inserted += 1
        except sqlite3.IntegrityError:
            skipped += 1
            # Duplicate transaction, skip

    con.commit()
    con.close()
    
    print(f"✅ Inserted {inserted} new transactions from {file_path}")
    if skipped > 0:
        print(f"   (Skipped {skipped} duplicate transactions)")
    
    return inserted


def ingest_directory(directory: str, source: str = "chase") -> dict:
    """
    Ingest all CSV/Excel files from a directory
    
    Args:
        directory: Path to directory containing statement files
        source: Source identifier
    
    Returns:
        Dictionary with file paths and insertion counts
    """
    dir_path = Path(directory)
    results = {}
    
    for file_path in dir_path.glob("*.csv"):
        try:
            count = ingest_chase(str(file_path), source)
            results[str(file_path)] = count
        except Exception as e:
            print(f"❌ Error processing {file_path}: {e}")
            results[str(file_path)] = 0
    
    for file_path in dir_path.glob("*.xlsx"):
        try:
            count = ingest_chase(str(file_path), source)
            results[str(file_path)] = count
        except Exception as e:
            print(f"❌ Error processing {file_path}: {e}")
            results[str(file_path)] = 0
    
    for file_path in dir_path.glob("*.xls"):
        try:
            count = ingest_chase(str(file_path), source)
            results[str(file_path)] = count
        except Exception as e:
            print(f"❌ Error processing {file_path}: {e}")
            results[str(file_path)] = 0
    
    return results


if __name__ == "__main__":
    # Example usage
    import sys
    if len(sys.argv) > 1:
        file_path = sys.argv[1]
        ingest_chase(file_path)
    else:
        print("Usage: python -m agent.ingest <file_path>")

