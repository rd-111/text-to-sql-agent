"""Application configuration."""

import os

from dotenv import load_dotenv

load_dotenv()

DB_PATH = "data/chinook.db"
MAX_RETRIES = 3
ROW_LIMIT = 100
EXPLAIN_ROWS = 20
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "sarvam")
SARVAM_BASE_URL = "https://api.sarvam.ai/v2"
SARVAM_MODEL = "sarvam-105b-conversations"
GEMINI_MODEL = "gemini-3.8-flash"
