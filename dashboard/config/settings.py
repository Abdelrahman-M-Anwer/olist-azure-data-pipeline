import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# Olist Official Brand Guidelines Palette
PALETTE = {
    "primary_blue": "#0C29D0",
    "secondary_blue": "#364EF7",
    "light_blue": "#E6EEFF",
    "soft_blue": "#ABC6FF",
    "deep_navy": "#0B134A",
    "white": "#FFFFFF",
    "neutral_gray": "#E5E5F2",
    "border_gray": "#D1D1E3",
    "muted_text": "#696D8C",
    "body_text": "#50557C",
    "title_text": "#312F4F",
}

CHART_SEQUENCE = [
    "#0C29D0",
    "#364EF7",
    "#0B134A",
    "#ABC6FF",
    "#50557C",
    "#696D8C",
]

# Storage Configuration
DATA_SOURCE_MODE = os.getenv("DATA_SOURCE_MODE", "adls").strip().lower()
STORAGE_ACCOUNT = os.getenv("AZURE_STORAGE_ACCOUNT", "olistdatalakedepi26").strip()
BRONZE_CONTAINER = os.getenv("BRONZE_CONTAINER", "bronze").strip()
GOLD_CONTAINER = os.getenv("GOLD_CONTAINER", "gold").strip()

STORAGE_ACCOUNT_KEY = os.getenv("AZURE_STORAGE_ACCOUNT_KEY", "").strip()
STORAGE_SAS_TOKEN = os.getenv("AZURE_STORAGE_SAS_TOKEN", "").strip()

LOCAL_SNAPSHOT_DIR = BASE_DIR / os.getenv("LOCAL_SNAPSHOT_DIR", "data/snapshot")
LOGO_PATH = BASE_DIR / "assets" / "logo" / "olist_logo.png"
CSS_PATH = BASE_DIR / "assets" / "styles" / "olist.css"

# Exact Delta Table Paths
BRONZE_STREAM_PATH = f"abfss://{BRONZE_CONTAINER}@{STORAGE_ACCOUNT}.dfs.core.windows.net/orders_stream"
GOLD_BASE_URI = f"abfss://{GOLD_CONTAINER}@{STORAGE_ACCOUNT}.dfs.core.windows.net"

GOLD_TABLES = [
    "fact_orders",
    "fact_order_items",
    "fact_payments",
    "dim_customer",
    "dim_product",
    "dim_seller",
    "dim_date",
]