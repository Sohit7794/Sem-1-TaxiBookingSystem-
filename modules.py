"""Application core and shared dashboard components."""

import tkinter as tk
import re
from tkinter import messagebox, simpledialog, ttk

from mysql.connector import Error, IntegrityError

from config import APP_TITLE, COLORS
from fare import FareError
from data_store import DataStore


def create_label(parent, text, size=10, color=None, bold=False, background=None):  # Builds reusable labels using shared styling.
    return tk.Label(
        parent,
        text=text,
        bg=background or COLORS["white"],
        fg=color or COLORS["text"],
        font=("Segoe UI", size, "bold" if bold else "normal"),
        anchor="w",
        justify="left",
    )


def create_button(parent, text, command, dark=False, accent=False):  # Creates shared form and navigation buttons.
    if accent:
        background, foreground = COLORS["accent"], COLORS["white"]
    elif dark:
        background, foreground = COLORS["navy"], COLORS["white"]
    else:
        background, foreground = COLORS["yellow"], COLORS["navy"]
    return tk.Button(
        parent,
        text=text,
        command=command,
        bg=background,
        fg=foreground,
        activebackground=COLORS["accent_dark"] if accent else background,
        activeforeground=foreground,
        font=("Segoe UI", 10, "bold"),
        relief="flat",
        cursor="hand2",
        padx=12,
        pady=9,
        borderwidth=0,
    )


def create_entry(parent, show=None):  # Creates spacious inputs with focus borders.
    return tk.Entry(
        parent,
        show=show or "",
        font=("Segoe UI", 10),
        bg=COLORS["input"],
        fg=COLORS["text"],
        insertbackground=COLORS["text"],
        relief="flat",
        highlightthickness=1,
        highlightbackground=COLORS["line"],
        highlightcolor=COLORS["accent"],
    )


def create_brand_logo(parent, background, size=17):  # Draws the reusable SawariGo logo.
    dark = background == COLORS["navy"]
    brand = tk.Frame(parent, bg=background)
    tk.Label(brand, text="S", bg=COLORS["accent"], fg=COLORS["white"],
             font=("Segoe UI", size, "bold"), width=2).pack(side="left", padx=(0, 10))
    words = tk.Frame(brand, bg=background)
    words.pack(side="left")
    create_label(words, "SawariGo", size=size, color=COLORS["white"] if dark else COLORS["navy"],
                 bold=True, background=background).pack(anchor="w")
    create_label(words, "YOUR CITY, YOUR RIDE", size=7,
                 color="#9BB2C1" if dark else COLORS["muted"], background=background).pack(anchor="w")
    return brand


def configure_tree_style(style):  # Styles tables for clear reading.
    style.configure(
        "Treeview",
        rowheight=34,
        font=("Segoe UI", 9),
        background=COLORS["white"],
        fieldbackground=COLORS["white"],
        foreground=COLORS["text"],
        borderwidth=0,
    )
    style.configure(
        "Treeview.Heading",
        background="#EDF2F5",
        foreground=COLORS["muted"],
        font=("Segoe UI", 9, "bold"),
        relief="flat",
        padding=(8, 9),
    )
    style.map(
        "Treeview",
        background=[("selected", "#DDF5EC")],
        foreground=[("selected", COLORS["navy"])],
    )
    style.map("Treeview.Heading", background=[("active", "#E5EDF1")])


def currency(value):  # Formats fares as Nepali rupees.
    return "Rs {:,.0f}".format(float(value or 0))


def valid_email(email):  # Checks email format before account lookup.
    return len(email) <= 255 and bool(re.fullmatch(r"[^@\s]+@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}", email))


def credential_error(values, role):  # Validates common and category fields.
    name, email = values["Full name"], values["Email"]
    phone, password = values["Phone number"], values["Password"]
    if role not in ("Customer", "Driver"):
        return "Choose Customer or Driver account type."
    if not 2 <= len(name) <= 100 or not any(c.isalpha() for c in name) or any(not (c.isalpha() or c in " .'-") for c in name):
        return "Name must contain 2–100 letters and spaces."
    if not valid_email(email):
        return "Enter a valid email address."
    digits = re.sub(r"\D", "", phone)
    if not re.fullmatch(r"\+?[0-9][0-9 -]*[0-9]", phone) or not 7 <= len(digits) <= 15:
        return "Enter a phone number with 7–15 digits."
    if not 8 <= len(password) <= 128 or not all((any(c.islower() for c in password), any(c.isupper() for c in password), any(c.isdigit() for c in password), any(not c.isalnum() for c in password))):
        return "Password needs upper/lowercase, number, and symbol."
    if password != values["Confirm password"]:
        return "Passwords do not match."
    if role == "Driver":
        license_id = re.sub(r"[\s/-]", "", values["License number"])
        vehicle = re.sub(r"[\s-]", "", values["Vehicle number"])
        if not 4 <= len(license_id) <= 30 or not license_id.isalnum():
            return "Driver license must be 4–30 letters or digits."
        if not 6 <= len(vehicle) <= 18 or not vehicle.isalnum() or not any(c.isalpha() for c in vehicle) or not any(c.isdigit() for c in vehicle):
            return "Vehicle number needs letters and digits."
    return ""


class LoginMixin:  # Builds sign-in and registration screens.

    def _add_role_selector(self, parent, variable, role_names, on_change=None):  # Creates selectable tabs for account roles.
        selector = tk.Frame(parent, bg="#EDF2F5", padx=3, pady=3)
        selector.pack(fill="x", pady=(5, 17))
        buttons = {}

        def update_style():  # Refreshes role styles and linked fields.
            for name, button in buttons.items():
                selected = variable.get() == name
                button.configure(
                    bg=COLORS["white"] if selected else "#EDF2F5",
                    fg=COLORS["navy"] if selected else COLORS["muted"],
                    relief="flat",
                )
            if on_change:
                on_change()

        for name in role_names:
            button = tk.Radiobutton(
                selector,
                text=name,
                variable=variable,
                value=name,
                indicatoron=False,
                command=update_style,
                font=("Segoe UI", 9, "bold"),
                padx=8,
                pady=8,
                bd=0,
                highlightthickness=0,
                selectcolor=COLORS["white"],
                activebackground=COLORS["white"],
            )
            button.pack(side="left", fill="x", expand=True)
            buttons[name] = button
        update_style()
        return selector

    def _form_field(self, parent, title, show=None, size=9, spacing=10, padding=7, label_gap=4):  # Adds labeled account detail entry fields.
        block = tk.Frame(parent, bg=COLORS["white"])
        block.pack(fill="x", pady=(0, spacing))
        create_label(block, title, size=size, color=COLORS["text"], bold=True).pack(anchor="w", pady=(0, label_gap))
        entry = create_entry(block, show=show)
        entry.pack(fill="x", ipady=padding)
        return entry

    def show_login(self):  # Builds the branded sign-in form.
        _, form_area = self._auth_shell()
        panel = self._make_panel(form_area)
        create_label(panel, "Welcome back", size=22, color=COLORS["navy"], bold=True).pack(anchor="w")
        create_label(panel, "Sign in to find your next ride.", size=9, color=COLORS["muted"]).pack(anchor="w", pady=(4, 13))

        self.login_role = tk.StringVar(value="Customer")
        self._add_role_selector(
            panel, self.login_role, ("Customer", "Driver", "Admin")
        )
        self.email_entry = self._form_field(panel, "Email address")
        self.password_entry = self._form_field(panel, "Password", show="*")
        create_button(panel, "Continue", self.login, accent=True).pack(fill="x", pady=(3, 9))
        create_label(panel, "By continuing, you agree to use the app responsibly.",
                     size=8, color=COLORS["muted"]).pack(anchor="w", pady=(0, 16))
        tk.Frame(panel, bg=COLORS["line"], height=1).pack(fill="x", pady=(0, 12))
        tk.Button(panel, text="New to SawariGo?  Create an account", command=self.show_register,
                  bg=COLORS["white"], fg=COLORS["blue"], activebackground=COLORS["white"],
                  relief="flat", cursor="hand2", font=("Segoe UI", 9, "bold"), borderwidth=0).pack(anchor="center")
        self.email_entry.focus_set()
        self.password_entry.bind("<Return>", lambda event: self.login())

    def show_register(self):  # Builds customer and driver signup.
        _, form_area = self._auth_shell()
        panel = self._make_panel(form_area)
        create_label(panel, "Create your account", size=21, color=COLORS["navy"], bold=True).pack(anchor="w")
        create_label(panel, "Join SawariGo and get moving.", size=9, color=COLORS["muted"]).pack(anchor="w", pady=(4, 12))

        self.register_role = tk.StringVar(value="Customer")
        self.registration_form = tk.Frame(panel, bg=COLORS["white"])
        self.registration_entries = {}
        self._add_role_selector(
            panel,
            self.register_role,
            ("Customer", "Driver"),
            on_change=self._refresh_registration_fields,
        )
        self._refresh_registration_fields()
        create_button(panel, "Create account", self.register, accent=True).pack(fill="x", pady=(7, 9))
        footer = tk.Frame(panel, bg=COLORS["white"])
        footer.pack()
        create_label(footer, "Already have an account?", size=9, color=COLORS["muted"]).pack(side="left", padx=(0, 4))
        tk.Button(footer, text="Sign in", command=self.show_login, bg=COLORS["white"], fg=COLORS["blue"],
                  activebackground=COLORS["white"], relief="flat", cursor="hand2",
                  font=("Segoe UI", 9, "bold"), borderwidth=0).pack(side="left")
        for entry in self.registration_entries.values():
            entry.bind("<Return>", lambda event: self.register())

    def _refresh_registration_fields(self):  # Shows fields matching selected role.
        for widget in self.registration_form.winfo_children():
            widget.destroy()
        self.registration_entries.clear()
        fields = [
            ("Full name", None),
            ("Email address", None),
            ("Phone number", None),
        ]
        if self.register_role.get() == "Driver":
            fields.extend([("License number", None), ("Vehicle number", None)])
        fields.extend([("Password", "*"), ("Confirm password", "*")])
        for title, show in fields:
            key = title.replace(" address", "")
            entry = self._form_field(self.registration_form, title, show, size=8, spacing=7, padding=5, label_gap=3)
            entry.bind("<Return>", lambda event: self.register())
            self.registration_entries[key] = entry
        self.registration_form.pack(fill="x")

    def login(self):  # Authenticates credentials and opens dashboard.
        email = self.email_entry.get().strip().lower()
        password = self.password_entry.get().strip()
        if not valid_email(email) or not password:
            messagebox.showwarning("Sign in", "Enter a valid email and password.", parent=self.root)
            return
        try:
            user = self.db.authenticate(email, password, self.login_role.get())
        except Error as error:
            self.show_database_error(error)
            return
        if not user:
            messagebox.showerror("Sign in", "Email, password, or role is incorrect.", parent=self.root)
            return
        self.open_dashboard(user)

    def register(self):  # Validates and saves new accounts.
        values = {
            name: entry.get().strip()
            for name, entry in self.registration_entries.items()
        }
        role = self.register_role.get()
        error = credential_error(values, role)
        if error:
            messagebox.showwarning("Registration", error, parent=self.root)
            return
        email = values["Email"].lower()
        phone = values["Phone number"]
        password = values["Password"]
        license_number = values.get("License number", "")
        vehicle = values.get("Vehicle number", "")
        try:
            self.db.create_user(
                values["Full name"],
                email,
                phone,
                password,
                role,
                license_number,
                vehicle,
            )
        except IntegrityError:
            messagebox.showerror("Registration", "This email is already registered.", parent=self.root)
            return
        except Error as error:
            self.show_database_error(error)
            return
        messagebox.showinfo("Registration", "Account created. You can sign in now.", parent=self.root)
        self.show_login()


class RideFormMixin:  # Builds route inputs and fare estimates.

    def _build_trip_form(self):  # Creates pickup and destination inputs.
        form = tk.Frame(self.workspace, bg=COLORS["white"], padx=16, pady=13,
                        highlightbackground=COLORS["line"], highlightthickness=1)
        form.pack(fill="x", pady=(0, 12))
        create_label(form, "Plan your ride", size=12, color=COLORS["navy"], bold=True).pack(anchor="w")
        create_label(form, "Enter your route to see an upfront fare estimate.", size=8,
                     color=COLORS["muted"]).pack(anchor="w", pady=(2, 8))

        fields = tk.Frame(form, bg=COLORS["white"])
        fields.pack(fill="x")
        fields.columnconfigure(1, weight=1)
        fields.columnconfigure(3, weight=1)
        tk.Label(fields, text="A", bg="#E3F7EE", fg=COLORS["accent_dark"],
                 font=("Segoe UI", 9, "bold"), width=3).grid(row=0, column=0, rowspan=2, sticky="n", padx=(0, 8), pady=(17, 0))
        create_label(fields, "PICKUP", size=7, color=COLORS["muted"], bold=True).grid(row=0, column=1, sticky="w", pady=(0, 3), padx=(0, 14))
        create_label(fields, "DROP-OFF", size=7, color=COLORS["muted"], bold=True).grid(row=0, column=3, sticky="w", pady=(0, 3))
        self.pickup_entry = create_entry(fields)
        self._set_placeholder(self.pickup_entry, "Enter pickup address")
        self.pickup_entry.grid(row=1, column=1, sticky="ew", ipady=6, padx=(0, 14))
        self.dropoff_entry = create_entry(fields)
        self._set_placeholder(self.dropoff_entry, "Enter drop-off address")
        self.dropoff_entry.grid(row=1, column=3, sticky="ew", ipady=6)

        footer = tk.Frame(form, bg=COLORS["white"])
        footer.pack(fill="x", pady=(8, 0))
        self.fare_label = create_label(footer, "Your estimated distance and fare will appear here.", size=8, color=COLORS["muted"])
        self.fare_label.pack(side="left", fill="x", expand=True)
        create_button(footer, "Estimate fare", self.calculate_fare, accent=True).pack(side="right", padx=(10, 0))
        create_label(form, "Map data © OpenStreetMap contributors · Route estimates by OSRM",
                     size=7, color=COLORS["muted"]).pack(anchor="w", pady=(7, 0))

    def _set_placeholder(self, entry, text):  # Adds guidance text to location fields.
        entry.placeholder_text = text
        entry.insert(0, text)
        entry.config(fg=COLORS["muted"])
        entry.bind("<FocusIn>", self._clear_placeholder)
        entry.bind("<FocusOut>", self._restore_placeholder)

    def _clear_placeholder(self, event):  # Removes hint when location receives focus.
        entry = event.widget
        if entry.get() == entry.placeholder_text:
            entry.delete(0, "end")
            entry.config(fg=COLORS["text"])

    def _restore_placeholder(self, event):  # Restores empty location guidance text.
        entry = event.widget
        if not entry.get():
            entry.insert(0, entry.placeholder_text)
            entry.config(fg=COLORS["muted"])

    def _location_value(self, entry):  # Returns typed address without hint text.
        value = entry.get().strip()
        return "" if value == entry.placeholder_text else value

    def calculate_fare(self):  # Calculates route distance and upfront fare.
        pickup = self._location_value(self.pickup_entry)
        dropoff = self._location_value(self.dropoff_entry)
        if not pickup or not dropoff:
            messagebox.showwarning(
                "Locations", "Enter both pickup and drop-off locations.",
                parent=self.app.root,
            )
            return None
        if pickup.casefold() == dropoff.casefold():
            messagebox.showwarning(
                "Locations", "Pickup and drop-off must be different.",
                parent=self.app.root,
            )
            return None
        if len(pickup) > 200 or len(dropoff) > 200:
            messagebox.showwarning(
                "Locations", "Each location must be 200 characters or less.",
                parent=self.app.root,
            )
            return None
        self.fare_label.config(text="Calculating route distance and fare...")
        self.update_idletasks()
        try:
            result = self.calculator.estimate(pickup, dropoff)
        except FareError as error:
            self.trip_estimate = None
            self.fare_label.config(text="Fare estimate unavailable.")
            messagebox.showerror("Fare estimate", str(error), parent=self.app.root)
            return None
        self.trip_estimate = {
            **result,
            "pickup": pickup,
            "dropoff": dropoff,
        }
        self.fare_label.config(
            text=(
                "Estimated distance: {:.2f} km   |   Fare: {}"
                "   |   Rate: Rs {}/km"
            ).format(
                result["distance_km"],
                currency(result["fare"]),
                result["rate_per_km"],
            )
        )
        return self.trip_estimate


class RideActionsMixin:  # Provides booking and driver-rating actions.

    def book_selected(self):  # Confirms fare and saves selected ride.
        if self.mode != "drivers":
            messagebox.showwarning(
                "Drivers", "Open Find Drivers and select a driver first.",
                parent=self.app.root,
            )
            return
        driver_id = self.selected_id()
        if driver_id is None:
            return
        pickup = self._location_value(self.pickup_entry)
        dropoff = self._location_value(self.dropoff_entry)
        estimate = self.trip_estimate
        if (
            not estimate
            or estimate["pickup"] != pickup
            or estimate["dropoff"] != dropoff
        ):
            estimate = self.calculate_fare()
        if not estimate:
            return
        confirm = messagebox.askyesno(
            "Confirm booking",
            "Distance: {:.2f} km\nRate: Rs {}/km\nEstimated fare: {}\n\nBook this ride?".format(
                estimate["distance_km"],
                estimate["rate_per_km"],
                currency(estimate["fare"]),
            ),
            parent=self.app.root,
        )
        if not confirm:
            return
        try:
            booking_id = self.insert(
                """INSERT INTO bookings
                   (customer_id,driver_id,pickup,dropoff,distance_km,fare)
                   VALUES (%s,%s,%s,%s,%s,%s)""",
                (
                    self.user["user_id"],
                    driver_id,
                    pickup,
                    dropoff,
                    estimate["distance_km"],
                    estimate["fare"],
                ),
            )
        except Error as error:
            self.app.show_database_error(error)
            return
        if booking_id is None:
            return
        messagebox.showinfo(
            "Booking", "Booking sent to the selected driver.",
            parent=self.app.root,
        )
        self.show_bookings()

    def cancel_booking(self):  # Cancels eligible customer ride bookings.
        self.change_booking_status(
            "Cancelled", ("Pending", "Accepted"), owner_column="customer_id"
        )

    def rate_driver(self):  # Records customer rating for accepted rides.
        if self.mode != "bookings":
            messagebox.showwarning(
                "Bookings", "Open My Bookings and select an accepted ride.",
                parent=self.app.root,
            )
            return
        booking_id = self.selected_id()
        if booking_id is None:
            return
        row = self.fetch_one(
            """SELECT status FROM bookings
               WHERE booking_id=%s AND customer_id=%s""",
            (booking_id, self.user["user_id"]),
        )
        if row is False:
            return
        if not row or row["status"] != "Accepted":
            messagebox.showwarning(
                "Rating", "Only accepted bookings can be rated.",
                parent=self.app.root,
            )
            return
        stars = simpledialog.askinteger(
            "Rate driver",
            "Choose a rating from 1 to 5:",
            minvalue=1,
            maxvalue=5,
            parent=self.app.root,
        )
        if stars:
            self.execute(
                "UPDATE bookings SET rating=%s WHERE booking_id=%s AND customer_id=%s",
                (stars, booking_id, self.user["user_id"]),
            )
            self.show_bookings()


class DashboardBase(tk.Frame):  # Shares dashboard shell and record tools.

    def __init__(self, app, user, heading, stat_titles):  # Builds shared dashboard layout.
        super().__init__(app.root, bg=COLORS["background"])
        self.app = app
        self.db = app.db
        self.user = user
        self.tree = None
        self.mode = ""
        self.current_rows = []
        self.current_columns = []
        self.action_buttons = {}
        self.pack(fill="both", expand=True)
        self._build_topbar()
        self._build_shell()
        self._build_heading(heading)
        self._build_stats(stat_titles)

    def _build_topbar(self):  # Shows brand and signed-in account.
        header = tk.Frame(self, bg=COLORS["white"], height=72,
                          highlightbackground=COLORS["line"], highlightthickness=1)
        header.pack(fill="x")
        header.pack_propagate(False)
        create_brand_logo(header, COLORS["white"], size=16).pack(side="left", padx=22)
        profile = tk.Frame(header, bg=COLORS["white"])
        profile.pack(side="right", padx=24)
        create_label(profile, "SIGNED IN AS", size=7, color=COLORS["muted"]).pack(anchor="e")
        name = "{}  ·  {}".format(self.user["name"], self.user["role"])
        create_label(profile, name, size=10, color=COLORS["navy"], bold=True).pack(anchor="e", pady=(2, 0))

    def _build_shell(self):  # Places navigation beside dashboard workspace.
        body = tk.Frame(self, bg=COLORS["background"])
        body.pack(fill="both", expand=True)
        self.sidebar = tk.Frame(body, bg=COLORS["navy"], width=206, padx=12, pady=18)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        create_label(self.sidebar, "WORKSPACE", size=8, color="#91A9B9", bold=True,
                     background=COLORS["navy"]).pack(anchor="w", padx=10, pady=(2, 10))
        tk.Frame(self.sidebar, bg=COLORS["navy_light"], height=1).pack(fill="x", padx=8, pady=(0, 12))
        self.workspace = tk.Frame(body, bg=COLORS["background"], padx=22, pady=18)
        self.workspace.pack(side="left", fill="both", expand=True)

    def _build_heading(self, heading):  # Shows dashboard title and greeting.
        create_label(self.workspace, heading, size=21, color=COLORS["navy"], bold=True,
                     background=COLORS["background"]).pack(anchor="w")
        create_label(self.workspace, "Your rides, requests, and account activity in one place.",
                     size=9, color=COLORS["muted"], background=COLORS["background"]).pack(anchor="w", pady=(3, 11))

    def _build_stats(self, stat_titles):  # Builds summary cards for role metrics.
        self.stats_frame = tk.Frame(self.workspace, bg=COLORS["background"])
        self.stats_frame.pack(fill="x", pady=(0, 12))
        self.stat_labels = []
        for index, text in enumerate(stat_titles):
            self.stats_frame.columnconfigure(index, weight=1, uniform="stats")
            card = tk.Frame(self.stats_frame, bg=COLORS["white"], highlightbackground=COLORS["line"], highlightthickness=1)
            card.grid(row=0, column=index, sticky="ew", padx=(0, 8))
            tk.Frame(card, bg=COLORS["accent"], width=4).pack(
                side="left", fill="y"
            )
            content = tk.Frame(card, bg=COLORS["white"], padx=12, pady=9)
            content.pack(side="left", fill="both", expand=True)
            value = create_label(content, "0", size=18, color=COLORS["navy"], bold=True)
            value.pack(anchor="w")
            create_label(content, text.upper(), size=7, color=COLORS["muted"], bold=True).pack(anchor="w", pady=(2, 0))
            self.stat_labels.append(value)

    def update_stats(self, values):  # Updates summary cards from live queries.
        for label, value in zip(self.stat_labels, values):
            label.config(text=str(value or 0))

    def _run_db(self, operation, fallback):  # Handles dashboard query errors centrally.
        try:
            return operation()
        except (Error, RuntimeError) as error:
            self.app.show_database_error(error)
            return fallback

    def fetch_all(self, sql, parameters=()):  # Fetches dashboard rows and reports errors.
        return self._run_db(lambda: self.db.fetch_all(sql, parameters), [])

    def fetch_one(self, sql, parameters=()):  # Fetches one row and reports failures.
        return self._run_db(lambda: self.db.fetch_one(sql, parameters), False)

    def execute(self, sql, parameters=()):  # Runs dashboard writes with error handling.
        return self._run_db(lambda: self.db.execute(sql, parameters), 0)

    def insert(self, sql, parameters=()):  # Inserts dashboard rows with error handling.
        return self._run_db(lambda: self.db.insert(sql, parameters), None)

    def add_actions(self, actions):  # Adds role buttons to dashboard navigation.
        for text, command in actions:
            if text == "Logout":
                tk.Frame(self.sidebar, bg=COLORS["navy_light"], height=1).pack(
                    fill="x", padx=8, pady=(12, 10)
                )
            color = "#E6EFF4" if text != "Logout" else "#FFC1BB"
            button = tk.Button(self.sidebar, text=text, command=command, anchor="w", bg=COLORS["navy"],
                               fg=color, activebackground=COLORS["navy_light"], activeforeground=COLORS["white"],
                               font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2",
                               padx=13, pady=10, borderwidth=0)
            if text == "Logout":
                button.pack(side="bottom", fill="x", padx=3, pady=5)
            else:
                button.pack(fill="x", padx=3, pady=2)
            self.action_buttons[text] = button

    def build_table(self, title="Records", height=9):  # Builds searchable tables with scrolling.
        panel = tk.Frame(self.workspace, bg=COLORS["white"], highlightbackground=COLORS["line"], highlightthickness=1)
        panel.pack(fill="both", expand=True)
        toolbar = tk.Frame(panel, bg=COLORS["white"], padx=14, pady=10)
        toolbar.pack(fill="x")
        self.table_title = create_label(toolbar, title, size=12, color=COLORS["navy"], bold=True)
        self.table_title.pack(side="left")
        self.result_count = create_label(toolbar, "0 records", size=8, color=COLORS["muted"])
        self.result_count.pack(side="right", padx=(10, 0))
        self.search_var = tk.StringVar()
        search = tk.Entry(toolbar, textvariable=self.search_var, width=24, font=("Segoe UI", 9),
                          bg=COLORS["input"], fg=COLORS["text"], relief="flat", highlightthickness=1,
                          highlightbackground=COLORS["line"], highlightcolor=COLORS["accent"])
        search.pack(side="right", ipady=6, padx=4)
        search.insert(0, "Search this list")
        search.config(fg=COLORS["muted"])
        search.bind("<FocusIn>", self._clear_search_hint)
        search.bind("<FocusOut>", self._restore_search_hint)
        search.bind("<KeyRelease>", self._render_rows)

        frame = tk.Frame(panel, bg=COLORS["white"])
        frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        style = ttk.Style(self)
        configure_tree_style(style)
        self.tree = ttk.Treeview(frame, show="headings", selectmode="browse", height=height)
        yscroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        xscroll = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        for status, foreground, background in (
            ("Pending", "#946300", "#FFF4D7"),
            ("Accepted", "#147A50", "#E2F6ED"),
            ("Rejected", "#B34545", "#FCEAEA"),
            ("Cancelled", "#B34545", "#FCEAEA"),
        ):
            self.tree.tag_configure(status, foreground=foreground, background=background)
        self.tree.tag_configure("empty", foreground=COLORS["muted"])
        self.search_entry = search

    def _clear_search_hint(self, event):  # Clears placeholder before searching.
        if self.search_entry.get() == "Search this list":
            self.search_entry.delete(0, "end")
            self.search_entry.config(fg=COLORS["text"])

    def _restore_search_hint(self, event):  # Restores placeholder when search clears.
        if not self.search_entry.get():
            self.search_entry.insert(0, "Search this list")
            self.search_entry.config(fg=COLORS["muted"])
            self._render_rows()

    def display_rows(self, mode, rows, columns, title=None):  # Refreshes table headings, rows, and navigation.
        previous_mode = self.mode
        self.mode = mode
        self.current_rows = rows or []
        self.current_columns = columns
        if previous_mode != mode and self.search_entry.get() != "Search this list":
            self.search_entry.delete(0, "end")
            self.search_entry.insert(0, "Search this list")
            self.search_entry.config(fg=COLORS["muted"])
        if title:
            self.table_title.config(text=title)
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = [key for key, _ in columns]
        for key, heading in columns:
            width = 70 if key == "id" else max(100, min(190, len(heading) * 11))
            self.tree.heading(key, text=heading, anchor="w")
            self.tree.column(key, width=width, minwidth=65, anchor="w", stretch=True)
        self._set_active_navigation()
        self._render_rows()

    def _render_rows(self, event=None):  # Filters records and displays empty-state guidance.
        if self.tree is None:
            return
        self.tree.delete(*self.tree.get_children())
        query = self.search_entry.get().strip().casefold()
        if query == "search this list":
            query = ""
        matching_rows = [row for row in self.current_rows if not query or query in
                         " ".join(str(row.get(key, "")) for key, _ in self.current_columns).casefold()]
        count = len(matching_rows)
        self.result_count.config(text="{} record{}".format(count, "" if count == 1 else "s"))
        if not matching_rows:
            values = ["No records yet" if i == 0 else "" for i in range(len(self.current_columns))]
            if query:
                values[0] = "No matching records"
            self.tree.insert("", "end", iid="__empty__", values=values, tags=("empty",))
            return
        self.tree.tag_configure("even", background="#FFFFFF")
        self.tree.tag_configure("odd", background="#F8FAFB")
        for index, row in enumerate(matching_rows):
            values = ["" if row.get(key) is None else row.get(key) for key, _ in self.current_columns]
            status_tags = tuple(str(v) for v in values if v in ("Pending", "Accepted", "Rejected", "Cancelled"))
            tags = status_tags or (("even",) if index % 2 == 0 else ("odd",))
            self.tree.insert("", "end", iid=str(row["id"]), values=values, tags=tags)

    def _load_table(self, mode, sql, columns, title, parameters=()):  # Loads role records and refreshes metrics.
        rows = self.fetch_all(sql, parameters)
        self.display_rows(mode, rows, columns, title)
        self.refresh_stats()

    def _set_active_navigation(self):  # Highlights navigation for selected view.
        role = self.user["role"]
        if self.mode == "drivers":
            labels = ("Drivers",) if role == "Admin" else ("Find Drivers",)
        elif self.mode == "bookings":
            labels = {
                "Customer": ("My Bookings",),
                "Driver": ("Refresh Requests",),
                "Admin": ("All Bookings",),
            }.get(role, ())
        elif self.mode == "customers":
            labels = ("Customers",)
        elif self.mode == "report":
            labels = ("Driver Report",)
        else:
            labels = ()
        for label, button in self.action_buttons.items():
            active = label in labels
            button.configure(
                bg=COLORS["navy_light"] if active else COLORS["navy"],
                fg=COLORS["white"] if active else (
                    "#FFC1BB" if label == "Logout" else "#E6EFF4"
                ),
            )

    def selected_id(self):  # Returns selected row identifier or warns.
        selection = self.tree.selection()
        if not selection or selection[0] == "__empty__":
            messagebox.showwarning(
                "Select a record",
                "Select a row from the table first.",
                parent=self.app.root,
            )
            return None
        return int(selection[0])

    def change_booking_status(self, new_status, allowed, owner_column=None):  # Checks status and updates scoped booking.
        if self.mode != "bookings":
            messagebox.showwarning(
                "Bookings",
                "Open the bookings list and select a booking first.",
                parent=self.app.root,
            )
            return False
        booking_id = self.selected_id()
        if booking_id is None:
            return False
        scope = ""
        parameters = [booking_id]
        if owner_column:
            scope = " AND " + owner_column + "=%s"
            parameters.append(self.user["user_id"])
        row = self.fetch_one(
            "SELECT status FROM bookings WHERE booking_id=%s" + scope,
            tuple(parameters),
        )
        if row is False:
            return False
        if not row:
            messagebox.showerror(
                "Booking",
                "This booking was not found for your account.",
                parent=self.app.root,
            )
            return False
        if row["status"] not in allowed:
            messagebox.showwarning(
                "Booking",
                "This booking's current status cannot be changed.",
                parent=self.app.root,
            )
            return False

        update_parameters = [new_status, booking_id]
        update_scope = ""
        if owner_column:
            update_scope = " AND " + owner_column + "=%s"
            update_parameters.append(self.user["user_id"])
        self.execute(
            "UPDATE bookings SET status=%s WHERE booking_id=%s" + update_scope,
            tuple(update_parameters),
        )
        self.refresh()
        return True

    def refresh(self):  # Reloads dashboard records and metrics.
        raise NotImplementedError("Role dashboards provide their own refresh method.")


class TaxiApp(LoginMixin):  # Runs authentication and role dashboards.

    def __init__(self, root, data_store):  # Configures window and displays login.
        self.root = root
        self.db = data_store
        self.current_screen = None
        self.root.title(APP_TITLE)
        self.root.geometry("1120x780")
        self.root.minsize(960, 700)
        self.root.configure(bg=COLORS["background"])
        self.root.option_add("*Font", ("Segoe UI", 10))
        style = ttk.Style(self.root)
        style.theme_use("clam")
        configure_tree_style(style)
        self.show_login()

    def clear_screen(self):  # Replaces the current application screen.
        if self.current_screen is not None:
            self.current_screen.destroy()
        self.current_screen = tk.Frame(self.root, bg=COLORS["background"])
        self.current_screen.pack(fill="both", expand=True)
        return self.current_screen

    def _auth_shell(self):  # Builds split welcome and account areas.
        page = self.clear_screen()
        body = tk.Frame(page, bg=COLORS["background"], padx=18, pady=16)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=11, minsize=390)
        body.columnconfigure(1, weight=9, minsize=380)
        body.rowconfigure(0, weight=1)
        hero = tk.Frame(body, bg=COLORS["navy"], padx=34, pady=28)
        hero.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        form_area = tk.Frame(body, bg=COLORS["background"], padx=14)
        form_area.grid(row=0, column=1, sticky="nsew")
        self._build_auth_hero(hero)
        tk.Label(page, text="SAFE RIDES  ·  CLEAR FARES  ·  ON YOUR TIME", bg=COLORS["background"],
                 fg=COLORS["muted"], font=("Segoe UI", 8, "bold")).pack(side="bottom", pady=(0, 8))
        return page, form_area

    def _build_auth_hero(self, parent):  # Draws welcome panel and route art.
        create_brand_logo(parent, COLORS["navy"]).pack(anchor="w")
        create_label(parent, "Go where life\ntakes you.", size=29, color=COLORS["white"], bold=True,
                     background=COLORS["navy"]).pack(anchor="w", pady=(36, 7))
        create_label(parent, "Reliable local rides, upfront estimates,\nand a smoother way to get around.",
                     size=10, color="#B5C8D4", background=COLORS["navy"]).pack(anchor="w")

        self.route_canvas = tk.Canvas(parent, height=230, bg=COLORS["navy_light"], highlightthickness=0, bd=0)
        self.route_canvas.pack(fill="x", pady=(25, 20))
        self.route_canvas.bind("<Configure>", self._draw_route)
        self._draw_route()

        for title, subtitle in (
            ("Upfront estimates", "Know the route fare before you book"),
            ("Local drivers", "Choose who takes you there"),
            ("Simple booking", "Keep your rides in one place"),
        ):
            row = tk.Frame(parent, bg=COLORS["navy"])
            row.pack(anchor="w", pady=5)
            tk.Label(row, text="✓", bg="#1E493F", fg="#68E0B3", font=("Segoe UI", 10, "bold"), width=3).pack(side="left", padx=(0, 10))
            detail = tk.Frame(row, bg=COLORS["navy"])
            detail.pack(side="left")
            create_label(detail, title, size=9, color=COLORS["white"], bold=True, background=COLORS["navy"]).pack(anchor="w")
            create_label(detail, subtitle, size=8, color="#9BB2C1", background=COLORS["navy"]).pack(anchor="w")

    def _draw_route(self, event=None):  # Draws the decorative welcome route map.
        if not hasattr(self, "route_canvas"):
            return
        canvas = self.route_canvas
        width = max(300, canvas.winfo_width())
        height = max(170, canvas.winfo_height())
        canvas.delete("all")
        for x in range(-20, width + 40, 76):
            canvas.create_line(
                x, 0, x + 100, height, fill="#23465D", width=11, smooth=True
            )
        for y in range(20, height, 66):
            canvas.create_line(
                0, y, width, y - 25, fill="#1F4258", width=8, smooth=True
            )
        points = (
            int(width * 0.15), int(height * 0.74),
            int(width * 0.36), int(height * 0.68),
            int(width * 0.50), int(height * 0.43),
            int(width * 0.73), int(height * 0.49),
            int(width * 0.86), int(height * 0.25),
        )
        canvas.create_line(
            *points,
            fill="#55E0B0",
            width=5,
            smooth=True,
            capstyle="round",
            joinstyle="round",
        )
        start_x, start_y = points[0], points[1]
        end_x, end_y = points[-2], points[-1]
        for x, y, fill in (
            (start_x, start_y, "#FFFFFF"),
            (end_x, end_y, "#FFC857"),
        ):
            canvas.create_oval(
                x - 9, y - 9, x + 9, y + 9,
                fill=fill, outline=COLORS["navy_light"], width=3,
            )
        car_x = int(width * 0.51)
        car_y = int(height * 0.42)
        canvas.create_oval(
            car_x - 22, car_y - 22, car_x + 22, car_y + 22,
            fill=COLORS["white"], outline="#BCEEDD", width=3,
        )
        canvas.create_text(
            car_x, car_y, text="S", fill=COLORS["accent_dark"],
            font=("Segoe UI", 13, "bold"),
        )
        canvas.create_text(
            start_x + 10, start_y + 25, text="PICKUP",
            fill="#D8E7EE", anchor="w", font=("Segoe UI", 7, "bold"),
        )
        canvas.create_text(
            end_x - 4, end_y - 20, text="DROP-OFF",
            fill="#D8E7EE", anchor="e", font=("Segoe UI", 7, "bold"),
        )

    def _make_panel(self, parent):  # Builds white card for account forms.
        panel = tk.Frame(parent, bg=COLORS["white"], padx=28, pady=25,
                         highlightbackground=COLORS["line"], highlightthickness=1)
        panel.pack(fill="x", expand=True, anchor="center", pady=20)
        return panel

    def open_dashboard(self, user):  # Opens dashboard matching account role.
        from admin import AdminDashboard
        from customer import CustomerDashboard
        from driver import DriverDashboard

        if self.current_screen is not None:
            self.current_screen.destroy()
        self.current_screen = None
        dashboards = {"Customer": CustomerDashboard, "Driver": DriverDashboard, "Admin": AdminDashboard}
        self.current_screen = dashboards[user["role"]](self, user)

    def show_database_error(self, error):  # Shows MySQL error and settings guidance.
        messagebox.showerror(
            "Database error",
            "Could not complete the database operation.\n"
            "Check MySQL is running and review the .env settings.\n\n"
            + str(error),
            parent=self.root,
        )


def main():  # Starts database and application event loop.
    root = tk.Tk()
    try:
        store = DataStore.setup()
    except (Error, RuntimeError) as error:
        messagebox.showerror(
            "Database setup",
            "Could not connect to MySQL.\n"
            "Start MySQL and set DB_PASSWORD in .env.\n\n"
            + str(error),
            parent=root,
        )
        root.destroy()
        return
    TaxiApp(root, store)
    root.mainloop()


if __name__ == "__main__":
    main()
