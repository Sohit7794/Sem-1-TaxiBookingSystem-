"""Administrator dashboard, account management, and fare reports."""

from tkinter import messagebox

from modules import DashboardBase


class AdminDashboard(DashboardBase):  # Handles admin accounts, rides, and reports.

    def __init__(self, app, user):  # Builds administrator dashboard and actions.
        super().__init__(
            app, user, "Administrator Dashboard",
            ["Customers", "Drivers", "Bookings", "Cancelled"],
        )
        self.add_actions(
            [
                ("All Bookings", self.show_bookings),
                ("Customers", self.show_customers),
                ("Drivers", self.show_drivers),
                ("Delete Selected User", self.delete_selected_user),
                ("Cancel Selected Booking", self.cancel_selected_booking),
                ("Driver Report", self.show_report),
                ("Logout", self.app.show_login),
            ]
        )
        self.build_table()
        self.show_bookings()

    def refresh_stats(self):  # Loads system users and booking totals.
        row = self.fetch_one(
            """SELECT
               (SELECT COUNT(*) FROM users WHERE role='Customer') AS customers,
               (SELECT COUNT(*) FROM users WHERE role='Driver') AS drivers,
               (SELECT COUNT(*) FROM bookings) AS bookings,
               (SELECT COUNT(*) FROM bookings WHERE status='Cancelled') AS cancelled"""
        )
        if row:
            self.update_stats(
                [row["customers"], row["drivers"], row["bookings"], row["cancelled"]]
            )

    def show_bookings(self):  # Lists system rides with fares.
        self._load_table(
            "bookings", """SELECT b.booking_id AS id, c.name AS customer, d.name AS driver,
               b.pickup AS pickup, b.dropoff AS dropoff,
               b.distance_km AS distance, b.fare AS fare, b.status AS status
               FROM bookings b
               LEFT JOIN users c ON c.user_id=b.customer_id
               LEFT JOIN users d ON d.user_id=b.driver_id
               ORDER BY b.booking_id DESC""",
            [
                ("id", "ID"), ("customer", "Customer"), ("driver", "Driver"),
                ("pickup", "Pickup"), ("dropoff", "Drop-off"),
                ("distance", "Distance km"), ("fare", "Fare Rs"),
                ("status", "Status"),
            ],
            "All bookings",
        )

    def show_customers(self):  # Lists customer account contact details.
        self._load_table(
            "customers", """SELECT user_id AS id, name AS name, email AS email, phone AS phone
               FROM users WHERE role='Customer' ORDER BY name""",
            [("id", "ID"), ("name", "Name"), ("email", "Email"), ("phone", "Phone")],
            "Customer accounts",
        )

    def show_drivers(self):  # Lists driver contact and vehicle details.
        self._load_table(
            "drivers", """SELECT user_id AS id, name AS name, email AS email,
               phone AS phone, license AS license, vehicle AS vehicle
               FROM users WHERE role='Driver' ORDER BY name""",
            [
                ("id", "ID"), ("name", "Name"), ("email", "Email"),
                ("phone", "Phone"), ("license", "License"), ("vehicle", "Vehicle"),
            ],
            "Driver accounts",
        )

    def show_report(self):  # Summarizes driver bookings, fares, and ratings.
        self._load_table(
            "report", """SELECT u.user_id AS id, u.name AS driver,
               COUNT(b.booking_id) AS bookings,
               COALESCE(SUM(b.status='Accepted'),0) AS accepted,
               COALESCE(SUM(b.status='Cancelled'),0) AS cancelled,
               COALESCE(ROUND(AVG(NULLIF(b.rating,0)),1),'-') AS rating,
               COALESCE(SUM(CASE WHEN b.status='Accepted' THEN b.fare ELSE 0 END),0) AS earned
               FROM users u LEFT JOIN bookings b ON b.driver_id=u.user_id
               WHERE u.role='Driver'
               GROUP BY u.user_id,u.name ORDER BY u.name""",
            [
                ("id", "ID"), ("driver", "Driver"), ("bookings", "Bookings"),
                ("accepted", "Accepted"), ("cancelled", "Cancelled"),
                ("rating", "Avg rating"), ("earned", "Earned Rs"),
            ],
            "Driver performance",
        )

    def delete_selected_user(self):  # Removes selected users and related bookings.
        if self.mode not in ("customers", "drivers"):
            messagebox.showwarning(
                "Users", "Open Customers or Drivers and select a user first.",
                parent=self.app.root,
            )
            return
        user_id = self.selected_id()
        if user_id is None:
            return
        row = self.fetch_one(
            "SELECT role FROM users WHERE user_id=%s",
            (user_id,),
        )
        if row is False:
            return
        if not row or row["role"] == "Admin":
            messagebox.showwarning(
                "Users", "Only customer and driver accounts can be deleted.",
                parent=self.app.root,
            )
            return
        if messagebox.askyesno(
            "Delete user",
            "Delete this user and all related bookings?",
            parent=self.app.root,
        ):
            try:
                self.db.delete_user(user_id)
            except Exception as error:
                self.app.show_database_error(error)
                return
            self.refresh()

    def cancel_selected_booking(self):  # Cancels eligible bookings across accounts.
        self.change_booking_status("Cancelled", ("Pending", "Accepted"))

    def refresh(self):  # Reloads the active administrator list.
        if self.mode == "customers":
            self.show_customers()
        elif self.mode == "drivers":
            self.show_drivers()
        elif self.mode == "report":
            self.show_report()
        else:
            self.show_bookings()

