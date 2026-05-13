"""
Amigo Bot — Конфигурация
Firebase, Gemini AI настройки.
"""

import os
from dotenv import load_dotenv
import firebase_admin
from firebase_admin import credentials, firestore

load_dotenv()

# ──────────────────────────────────────────────
# Telegram
# ──────────────────────────────────────────────
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")

# ──────────────────────────────────────────────
# Firebase / Firestore
# ──────────────────────────────────────────────
FIREBASE_CREDENTIALS_PATH: str = os.getenv(
    "FIREBASE_CREDENTIALS_PATH", "serviceAccountKey.json"
)
FIREBASE_PROJECT_ID: str = os.getenv("FIREBASE_PROJECT_ID", "amigo")

_cred = credentials.Certificate(FIREBASE_CREDENTIALS_PATH)
firebase_admin.initialize_app(_cred, {"projectId": FIREBASE_PROJECT_ID})

db = firestore.client()

# ──────────────────────────────────────────────
# Gemini AI
# ──────────────────────────────────────────────
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL: str = "gemini-3-flash-preview"

# ──────────────────────────────────────────────
# Поддерживаемые языки
# ──────────────────────────────────────────────
SUPPORTED_LANGUAGES: list[str] = ["ky", "ru", "en"]
DEFAULT_LANGUAGE: str = "ky"
