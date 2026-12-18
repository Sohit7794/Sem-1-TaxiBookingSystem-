"""MySQL schema, queries, and account operations."""

import hashlib
from dataclasses import dataclass
from mysql.connector import Error

from config import (
    DB_NAME,
    DEFAULT_ADMIN_PASSWORD,
    DEMO_CUSTOMER_EMAIL,
    DEMO_CUSTOMER_PASSWORD,
    DEMO_DRIVER_EMAIL,
    DEMO_DRIVER_PASSWORD,
)
from database import connect_db


def _open_connection(include_database=True):  # Rejects missing database connections immediately.
    connection = connect_db(include_database)
    if connection is None:
        raise Error("Could not connect to MySQL.")
    return connection


@dataclass(frozen=True)
class UserAccount:  # Stores account fields for MySQL.
    name: str
    email: str
    phone: str
    password: str
    role: str
    license_number: str = ""
    vehicle: str = ""

    def database_values(self, password_hash):  # Returns normalized database field values.
        return (self.name, self.email.strip().lower(), self.phone, password_hash,
                self.role, self.license_number, self.vehicle)


class DataStore:  # Manages MySQL data and account operations.

    @staticmethod
    def hash_password(password):  # Hashes passwords for account matching.
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    @classmethod
    def setup(cls):  # Creates tables, migrates fields, seeds accounts.
        with _open_connection(include_database=False) as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute("CREATE DATABASE IF NOT EXISTS " + DB_NAME)
            connection.commit()

        store = cls()
        with _open_connection() as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute("""CREATE TABLE IF NOT EXISTS users (
                    user_id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    email VARCHAR(255) NOT NULL UNIQUE,
                    phone VARCHAR(20) NOT NULL,
                    password VARCHAR(64) NOT NULL,
                    role VARCHAR(20) NOT NULL,
                    license VARCHAR(100), vehicle VARCHAR(100))""")
                cursor.execute("""CREATE TABLE IF NOT EXISTS bookings (
                    booking_id INT AUTO_INCREMENT PRIMARY KEY,
                    customer_id INT NOT NULL, driver_id INT NOT NULL,
                    pickup VARCHAR(200) NOT NULL, dropoff VARCHAR(200) NOT NULL,
                    distance_km DECIMAL(8,2) NOT NULL DEFAULT 0,
                    fare DECIMAL(10,2) NOT NULL DEFAULT 0,
                    status VARCHAR(20) NOT NULL DEFAULT 'Pending',
                    rating INT NOT NULL DEFAULT 0)""")
                cursor.execute("SHOW COLUMNS FROM bookings")
                columns = {row["Field"] for row in cursor.fetchall()}
                # Migrates missing trip fields safely.
                if "distance_km" not in columns:
                    cursor.execute(
                        "ALTER TABLE bookings ADD COLUMN distance_km "
                        "DECIMAL(8,2) NOT NULL DEFAULT 0"
                    )
                if "fare" not in columns:
                    cursor.execute(
                        "ALTER TABLE bookings ADD COLUMN fare "
                        "DECIMAL(10,2) NOT NULL DEFAULT 0"
                    )
                # Adds starter administrator and demo accounts.
                accounts = [
                    UserAccount("Admin", "admin@taxi.com", "0000000000", DEFAULT_ADMIN_PASSWORD, "Admin"),
                    UserAccount("Demo Customer", DEMO_CUSTOMER_EMAIL, "0000000001", DEMO_CUSTOMER_PASSWORD, "Customer"),
                    UserAccount("Demo Driver", DEMO_DRIVER_EMAIL, "0000000002", DEMO_DRIVER_PASSWORD, "Driver", "DEMO-LIC-001", "BA 01 PA 0001"),
                ]
                query = """INSERT IGNORE INTO users
                           (name,email,phone,password,role,license,vehicle)
                           VALUES (%s,%s,%s,%s,%s,%s,%s)"""
                rows = [account.database_values(cls.hash_password(account.password)) for account in accounts]
                cursor.executemany(query, rows)
            connection.commit()
        return store

    def fetch_all(self, sql, parameters=()):  # Fetches matching rows as dictionaries.
        with _open_connection() as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(sql, parameters)
                return cursor.fetchall()

    def fetch_one(self, sql, parameters=()):  # Fetches the first matching row.
        with _open_connection() as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(sql, parameters)
                return cursor.fetchone()

    def execute(self, sql, parameters=()):  # Executes writes and commits changes.
        with _open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(sql, parameters)
                changed = cursor.rowcount
            connection.commit()
        return changed

    def insert(self, sql, parameters=()):  # Inserts records and returns an identifier.
        with _open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(sql, parameters)
                identifier = cursor.lastrowid
            connection.commit()
        return identifier

    def authenticate(self, email, password, role):  # Checks credentials against email and role.
        return self.fetch_one(
            """SELECT user_id, name, email, role FROM users
               WHERE email=%s AND password=%s AND role=%s""",
            (email.lower(), self.hash_password(password), role),
        )

    def create_user(self, name, email, phone, password, role, license_number="", vehicle=""):  # Stores validated customer or driver accounts.
        account = UserAccount(name, email, phone, password, role, license_number, vehicle)
        return self.insert(
            """INSERT INTO users
               (name,email,phone,password,role,license,vehicle)
               VALUES (%s,%s,%s,%s,%s,%s,%s)""",
            account.database_values(self.hash_password(password)),
        )

    def delete_user(self, user_id):  # Deletes users and bookings transactionally.
        with _open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM bookings WHERE customer_id=%s OR driver_id=%s",
                    (user_id, user_id),
                )
                cursor.execute("DELETE FROM users WHERE user_id=%s", (user_id,))
            connection.commit()

