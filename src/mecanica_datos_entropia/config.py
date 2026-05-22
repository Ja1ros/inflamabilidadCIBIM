from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"
STREAMLIT_APP_DIR = PROJECT_ROOT / "app_streamlit"
DESKTOP_APP_DIR = PROJECT_ROOT / "app_desktop"

