# Agentic Money AI

A personal, privacy-first agentic AI system that continuously monitors bank transactions, detects financial risks, and provides actionable insights to improve financial health — all with minimal user intervention.

## 🎯 Overview

Unlike traditional budgeting apps that only report past activity, this system acts autonomously: it remembers historical behavior, identifies anomalies, and decides when to alert the user.

## 🤖 Why This Is Agentic AI

The system follows an agent loop:

1. **Observe**: Ingest new transactions
2. **Analyze**: Compare with historical behavior
3. **Decide**: Determine what is risky or important
4. **Act**: Alert the user or generate reports
5. **Remember**: Store outcomes for future runs

The agent decides what matters instead of reporting everything.

## 🔑 Key Features

- ✅ Automated ingestion of Chase bank CSV/Excel statements
- ✅ Duplicate transaction detection
- ✅ Subscription identification
- ✅ Spending spike alerts
- ✅ Historical comparisons (week/month)
- ✅ Privacy-first local storage (SQLite)
- ✅ Human-readable weekly and monthly reports

## 🏗️ Architecture

- **Python** for agent logic
- **SQLite** as long-term memory
- **Pandas** for data processing
- Rule-based + AI-assisted decisions
- Markdown reports for transparency
- **No cloud storage. No third-party data sharing.**

## 📦 Installation

1. Clone or download this repository

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Initialize the database:
```bash
python scripts/init_db.py
```

## 🚀 Quick Start

1. **Place your bank statements** in `data/raw/`:
   - Supported formats: CSV, Excel (.xlsx, .xls)
   - Chase bank statements are automatically detected

2. **Run the agent**:
```bash
python scripts/run_agent.py
```

That's it! The agent will:
- Ingest all transactions from `data/raw/`
- Categorize them automatically
- Detect duplicates, subscriptions, and spikes
- Generate weekly and monthly reports
- **Review all transactions comprehensively**
- Provide actionable insights

3. **Run comprehensive review only** (optional):
```bash
python scripts/review_transactions.py [days]
# Example: python scripts/review_transactions.py 30  # Review last 30 days
```

3. **Review reports**:
   - `data/reports/weekly_report.md`
   - `data/reports/monthly_report.md`
   - `data/reports/comprehensive_review.md` - Detailed analysis of all transactions
   - `data/reports/csv_review_report.md` - Complete CSV file analysis

4. **Review CSV files only** (optional):
```bash
python scripts/review_csv_files.py
```
This reviews all CSV/Excel files without ingesting, showing file status and ingestion coverage.

## 📁 Project Structure

```
Agentic Money AI/
│
├── data/
│   ├── raw/              # Place CSV/Excel files here
│   ├── processed/        # SQLite database
│   └── reports/          # Generated reports
│
├── agent/
│   ├── ingest.py         # CSV/Excel → DB
│   ├── categorize.py     # Auto-categorization
│   ├── detect.py         # Anomaly detection
│   ├── decide.py         # Agent decision logic
│   ├── report.py         # Report generation
│   ├── review.py         # Comprehensive transaction review
│   ├── csv_review.py     # CSV file review and analysis
│   └── learn.py          # Learning from corrections
│
├── scripts/
│   ├── init_db.py        # Initialize database
│   ├── run_agent.py      # Main orchestration script
│   └── config.py         # Configuration settings
│
└── requirements.txt
```

## 🔧 Configuration

Edit `scripts/config.py` to customize:
- Detection thresholds
- Spending spike sensitivity
- Subscription detection parameters
- Report paths
- Category definitions

## 📊 Example Use Cases

- **Detect unused subscriptions** and save money
- **Catch duplicate or suspicious charges** early
- **Receive early warnings** about overspending
- **Reduce time** spent reviewing bank statements
- **Improve long-term** financial habits

## 🔒 Privacy & Security

- ✅ All data processed locally
- ✅ No bank credentials stored
- ✅ No data sent to external services by default
- ✅ Designed for personal use
- ✅ SQLite database stored locally

## 🧪 Testing

Run tests (when available):
```bash
python -m pytest tests/
```

## 🚀 Future Enhancements

- [ ] Multi-bank support
- [ ] Credit score monitoring
- [ ] Budget goal tracking
- [ ] Investment nudges
- [ ] LLM-based explanations and learning
- [ ] Notification integration
- [ ] Web dashboard
- [ ] Mobile app

## 📝 License

This project is for personal use. Feel free to modify and adapt to your needs.

## 🤝 Contributing

This is a personal project, but suggestions and improvements are welcome!

## ⚠️ Disclaimer

This tool is for informational purposes only. Always verify important financial decisions independently. The authors are not responsible for any financial losses or decisions made based on this software.

---

**Built with ❤️ for personal financial empowerment**

