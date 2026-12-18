"""MySQL connection factory for the SawariGo application."""

import mysql.connector

from config import DB_CONFIG, DB_NAME


def connect_db(include_database=True):  # Opens a MySQL connection with UTF-8 support.
    settings = DB_CONFIG.copy()
    settings.setdefault("charset", "utf8mb4")
    settings.setdefault("collation", "utf8mb4_unicode_ci")
    if include_database:
        settings["database"] = DB_NAME

    return mysql.connector.connect(**settings)