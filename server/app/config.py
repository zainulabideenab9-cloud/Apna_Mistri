"""Application configuration for the Apna Mistri TCP backend."""
from __future__ import annotations

import os
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
SERVER_DIR = APP_DIR.parent
PROJECT_DIR = SERVER_DIR.parent
DATA_DIR = SERVER_DIR / "data"
SEED_DIR = DATA_DIR / "seed"

DB_PATH = Path(
    os.environ.get("APNA_MISTRI_DB_PATH", str(DATA_DIR / "apna_mistri.sqlite3"))
).expanduser()

HOST = os.environ.get("APNA_MISTRI_HOST", "127.0.0.1")
PORT = int(os.environ.get("APNA_MISTRI_PORT", "5050"))

MAX_MESSAGE_BYTES = int(os.environ.get("APNA_MISTRI_MAX_MESSAGE_BYTES", "65536"))
SOCKET_TIMEOUT_SECONDS = float(os.environ.get("APNA_MISTRI_SOCKET_TIMEOUT", "60"))

PBKDF2_ITERATIONS = int(os.environ.get("APNA_MISTRI_PBKDF2_ITERATIONS", "600000"))

# This is an initial development limit. Tune it for the deployment environment.
if not 1 <= PORT <= 65535:
    raise ValueError("APNA_MISTRI_PORT must be between 1 and 65535.")

if MAX_MESSAGE_BYTES < 1024:
    raise ValueError("APNA_MISTRI_MAX_MESSAGE_BYTES must be at least 1024.")

MODELS_DIR = DATA_DIR / "models"
PRICE_MODEL_PATH = Path(
    os.environ.get(
        "APNA_MISTRI_PRICE_MODEL_PATH",
        str(MODELS_DIR / "price_model.pkl"),
    )
).expanduser()
