"""Local settings. Provider calls require explicit opt-in and a model name."""

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
SAMPLE_DIR = BASE_DIR / "sample_data"
DATABASE_PATH = BASE_DIR / os.getenv("DATABASE_PATH", "memory/insightflow.db")
SECRET = os.getenv("SESSION_SECRET") or secrets.token_urlsafe(32)
MAX_BYTES = 5 * 1024 * 1024
MAX_RETRIES = 1
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "") if os.getenv("ENABLE_GEMINI") == "1" else ""
LLM_MODEL_NAME = os.getenv("LLM_MODEL_NAME", "")
ALLOW_UPLOADS = os.getenv("ALLOW_UPLOADS", "1") == "1"
