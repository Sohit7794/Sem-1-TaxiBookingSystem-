"""Shared settings for the SawariGo desktop application."""

import os
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
ENV_FILE = ROOT_DIR / ".env"
if not ENV_FILE.exists():
    ENV_FILE = ROOT_DIR.parent / ".env"


def load_local_env():  # Loads private environment settings.
    env_path = ENV_FILE
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


load_local_env()

APP_TITLE = "SawariGo - Taxi Booking"
DB_NAME = "taxi_booking"
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
}
DEFAULT_ADMIN_PASSWORD = os.getenv("TAXI_ADMIN_PASSWORD", "admin12345")
DEMO_CUSTOMER_EMAIL = "customer.demo@sawarigo.test"
DEMO_CUSTOMER_PASSWORD = "RideDemo123!"
DEMO_DRIVER_EMAIL = "driver.demo@sawarigo.test"
DEMO_DRIVER_PASSWORD = "RideDriver123!"

# Change the Kathmandu fare per kilometer.
FARE_PER_KM = 55  # Sets the configurable kilometer rate.
FARE_CURRENCY = "NPR"

COLORS = {
    "navy": "#0E2538",
    "navy_light": "#16364E",
    "yellow": "#FFC857",
    "accent": "#13B789",
    "accent_dark": "#0E9A73",
    "background": "#F3F6F8",
    "white": "#FFFFFF",
    "text": "#172D3D",
    "muted": "#738494",
    "line": "#DFE7EC",
    "input": "#F7F9FB",
    "blue": "#2373B9",
    "danger": "#D85C5C",
}
