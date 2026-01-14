import pandas as pd
import sqlite3
import hashlib
from pathlib import Path

DB = "finance.db"

def make_hash(date, desc, amt):
    raw = f"{date}|{desc}|{amt}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def read_any(path: str) -> pd.DataFrame:
    p = Path(path)
    if p.suffix.lower() == ".csv":
        return pd.read_csv(p)
    if p.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(p)
    raise ValueError(f"Unsupported file type: {p.suffix}")

def find_col(cols, *candidates):
    cols_lower = {c.lower().strip(): c for c in cols}
    for cand in candidates:
        for c_low, orig in cols_lower.items():
            if c_low == cand:
                return orig
    # fallback: partial contains
    for cand in candidates:
        for c_low, orig in cols_lower.items():
            if cand in c_low:
                return orig
    return None

def ingest_chase(file_path: str):
    df = read_any(file_path)
    df.columns = [c.strip() for c in df.columns]

    date_col = find_col(df.columns, "transaction date", "date")
    desc_col = find_col(df.columns, "description", "merchant", "name")
    amt_col  = find_col(df.columns, "amount", "amt")

    if not (date_col and desc_col and amt_col):
        raise RuntimeError(
            f"Could not detect required columns.\n"
            f"Found columns: {list(df.columns)}\n"
            f"Need something like: Transaction Date, Description, Amount"
        )

    df = df[[date_col, desc_col, amt_col]].copy()
    df[date_col] = pd.to_datetime(df[date_col]).dt.date.astype(str)
    df[desc_col] = df[desc_col].astype(str).str.strip()
    df[amt_col]  = pd.to_numeric(df[amt_col])

    con = sqlite3.connect(DB)
    cur = con.cursor()

    inserted = 0
    for _, r in df.iterrows():
        h = make_hash(r[date_col], r[desc_col], float(r[amt_col]))
        try:
            cur.execute("""
            INSERT INTO transactions (tx_date, description, amount, category, source, tx_hash)
            VALUES (?, ?, ?, NULL, 'chase', ?)
            """, (r[date_col], r[desc_col], float(r[amt_col]), h))
            inserted += 1
        except sqlite3.IntegrityError:
            pass

    con.commit()
    con.close()
    print(f"✅ Inserted {inserted} new transactions from {file_path}")

if __name__ == "__main__":
    # CHANGE THIS to your exact filename:
    ingest_chase("Chase1818_Activity_20260106.csv")
