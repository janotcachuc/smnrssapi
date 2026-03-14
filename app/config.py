from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "alerts.db"
SCHEMA_PATH = BASE_DIR / "models" / "schema.sql"

RSS_FEED_URL = "https://ssl.smn.gob.ar/feeds/CAP/rss_alertaCAP_nuevo.xml"
REQUEST_TIMEOUT = 20
