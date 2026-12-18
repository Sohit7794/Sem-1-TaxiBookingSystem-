"""Driver dashboard and booking response actions."""

from modules import DashboardBase


class DriverDashboard(DashboardBase):  # Handles driver requests and responses.

    def __init__(self, app, user):  # Builds driver request screen and controls.
        super().__init__(app, user, "Driver Dashboard", ["Requests", "Pending", "Accepted", "Rejected"])
        self.add_actions([("Refresh Requests", self.show_requests), ("Accept Booking", self.accept_booking),
                          ("Reject Booking", self.reject_booking), ("Logout", self.app.show_login)])
        self.build_table()
        self.show_requests()

    def refresh_stats(self):  # Loads driver booking status totals.
        row = self.fetch_one("""SELECT COUNT(*) AS total,
            COALESCE(SUM(status='Pending'),0) AS pending,
            COALESCE(SUM(status='Accepted'),0) AS accepted,
            COALESCE(SUM(status='Rejected'),0) AS rejected
            FROM bookings WHERE driver_id=%s""", (self.user["user_id"],))
        if row:
            self.update_stats([row[key] for key in ("total", "pending", "accepted", "rejected")])

    def show_requests(self):  # Lists assigned rides with customer details.
        self._load_table(
            "bookings", """SELECT b.booking_id AS id, c.name AS customer, c.phone AS phone,
               b.pickup AS pickup, b.dropoff AS dropoff,
               b.distance_km AS distance, b.fare AS fare, b.status AS status
               FROM bookings b JOIN users c ON c.user_id=b.customer_id
               WHERE b.driver_id=%s ORDER BY b.booking_id DESC""",
            [
                ("id", "ID"), ("customer", "Customer"), ("phone", "Phone"),
                ("pickup", "Pickup"), ("dropoff", "Drop-off"),
                ("distance", "Distance km"), ("fare", "Fare Rs"),
                ("status", "Status"),
            ],
            "Ride requests", (self.user["user_id"],),
        )

    def refresh(self):  # Reloads driver requests and status totals.
        self.show_requests()

    def accept_booking(self):  # Accepts a pending ride assigned here.
        self.change_booking_status("Accepted", ("Pending",), owner_column="driver_id")

    def reject_booking(self):  # Rejects a pending ride assigned here.
        self.change_booking_status("Rejected", ("Pending",), owner_column="driver_id")

