"""إعدادات التطبيق"""
from zoneinfo import ZoneInfo
import os

BASE = os.path.dirname(os.path.abspath(__file__))
LEGACY_DB = os.path.join(BASE, "data", "albait.db")
DB_PATH = os.environ.get("DB_PATH") or os.path.join(BASE, "database", "storage", "albait.db")
TZ = ZoneInfo("Africa/Cairo")
