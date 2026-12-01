import os
import sys
from pathlib import Path as pt

APP_NAME = "YST"
APP_VERSION = "1.0.0"
APP_TITLE = "YouTube Subscription Tracker"

def data_directory():
    if sys.platform == "win32":
        base_dir = pt(
            os.environ.get("APPDATA", pt.home())
        )
    else:
        base_dir = pt(
            os.environ.get(
                "XDG_DATA_HOME",
                pt.home() / ".local" / "share"
            )
        )

    data_dir = base_dir / APP_NAME
    data_dir.mkdir(parents=True, exist_ok=True)

    return data_dir

DATA_DIR = data_directory()
DB_PATH = DATA_DIR / "youtube.db"

WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 720

MIN_WIDTH = 850
MIN_HEIGHT = 550

FONT_FAMILY = "Segoe UI"
FONT_SIZE = 10

COLORS = {
    "background": "#F5F6F8",
    "surface": "#FFFFFF",
    "primary": "#253858",
    "secondary": "#64748B",
    "accent": "#2563EB",
    "success": "#16A34A",
    "danger": "#DC2626",
    "border": "#E2E8F0",
    "text": "#1E293B",
    "muted": "#94A3B8",
}