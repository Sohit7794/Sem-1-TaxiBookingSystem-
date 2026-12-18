"""Customer dashboard views and booking summaries."""

from fare import FareCalculator
from modules import DashboardBase, RideActionsMixin, RideFormMixin


class CustomerDashboard(RideFormMixin, RideActionsMixin, DashboardBase):  # Handles customer rides and fare estimates.

    def __init__(self, app, user):  # Builds customer ride form and actions.
        super().__init__(
            app, user, "Customer Dashboard",
            ["Bookings", "Pending", "Accepted", "Cancelled"],
        )
        self.calculator = FareCalculator()
        self.trip_estimate = None
        self._build_trip_form()
        self.add_actions(
            [
                ("Find Drivers", self.show_drivers),
                ("Book Selected Taxi", self.book_selected),
                ("My Bookings", self.show_bookings),
                ("Cancel Booking", self.cancel_booking),
                ("Rate Driver", self.rate_driver),
                ("Logout", self.app.show_login),
            ]
        )
        self.build_table()
        self.show_drivers()

    def refresh_stats(self):  # Loads customer booking status totals.
        row = self.fetch_one(
            """SELECT COUNT(*) AS total,
               COALESCE(SUM(status='Pending'),0) AS pending,
               COALESCE(SUM(status='Accepted'),0) AS accepted,
               COALESCE(SUM(status='Cancelled'),0) AS cancelled
               FROM bookings WHERE customer_id=%s""",
            (self.user["user_id"],),
        )
        if row:
            self.update_stats(
                [row["total"], row["pending"], row["accepted"], row["cancelled"]]
            )

    def show_drivers(self):  # Lists drivers with average ratings.
        self._load_table(
            "drivers", """SELECT u.user_id AS id, u.name AS driver, u.vehicle AS vehicle,
               COALESCE(ROUND(AVG(NULLIF(b.rating,0)),1),'-') AS rating
               FROM users u LEFT JOIN bookings b ON b.driver_id=u.user_id
               WHERE u.role='Driver' GROUP BY u.user_id,u.name,u.vehicle""",
            [("id", "ID"), ("driver", "Driver"), ("vehicle", "Vehicle"), ("rating", "Rating")],
            "Nearby drivers",
        )

    def show_bookings(self):  # Lists customer trips with fares.
        self._load_table(
            "bookings", """SELECT b.booking_id AS id, d.name AS driver, b.pickup AS pickup,
               b.dropoff AS dropoff, b.distance_km AS distance,
               b.fare AS fare, b.status AS status,
               IF(b.rating=0,'-',b.rating) AS rating
               FROM bookings b LEFT JOIN users d ON d.user_id=b.driver_id
               WHERE b.customer_id=%s ORDER BY b.booking_id DESC""",
            [
                ("id", "ID"), ("driver", "Driver"), ("pickup", "Pickup"),
                ("dropoff", "Drop-off"), ("distance", "Distance km"),
                ("fare", "Fare Rs"), ("status", "Status"), ("rating", "Rating"),
            ],
            "Your bookings", (self.user["user_id"],),
        )

    def refresh(self):  # Reloads the selected customer list.
        if self.mode == "bookings":
            self.show_bookings()
        else:
            self.show_drivers()

