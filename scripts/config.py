"""
Configuration settings for Agentic Money AI
"""

# Database path
DB_PATH = "data/processed/finance.db"

# Detection thresholds
DUPLICATE_TIME_WINDOW_DAYS = 7  # Days within which duplicates are detected
SPENDING_SPIKE_THRESHOLD = 2.0  # 2x normal spending triggers alert
SUBSCRIPTION_MIN_FREQUENCY_DAYS = 20  # Minimum days between charges to be subscription
SUBSCRIPTION_MAX_FREQUENCY_DAYS = 35  # Maximum days between charges to be subscription
SUBSCRIPTION_MIN_OCCURRENCES = 3  # Minimum number of occurrences to be subscription

# Report settings
WEEKLY_REPORT_PATH = "data/reports/weekly_report.md"
MONTHLY_REPORT_PATH = "data/reports/monthly_report.md"

# Alert thresholds
HIGH_VALUE_THRESHOLD = 100.0  # Transactions above this amount get flagged
UNUSUAL_MERCHANT_THRESHOLD = 0.1  # Merchant appearing <10% of time is unusual

# Categories for auto-categorization
CATEGORIES = {
    "Food & Drink": ["STARBUCKS", "CHIPOTLE", "UBER", "LYFT", "RESTAURANT", "CAFE", "FOOD"],
    "Groceries": ["PUBLIX", "WALMART", "WMT", "GROCERY", "SUPERMARKET"],
    "Transportation": ["UBER", "LYFT", "GAS", "PARKING", "TRANSIT"],
    "Shopping": ["AMAZON", "TARGET", "WALMART", "ONLINE"],
    "Bills & Utilities": ["ELECTRIC", "WATER", "INTERNET", "PHONE", "UTILITY"],
    "Entertainment": ["NETFLIX", "SPOTIFY", "MOVIE", "THEATER", "CONCERT"],
    "Healthcare": ["CVS", "WALGREENS", "PHARMACY", "DOCTOR", "HOSPITAL"],
    "Travel": ["HOTEL", "AIRLINE", "AIRBNB", "TRAVEL"],
    "Other": []
}

