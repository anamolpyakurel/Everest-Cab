import os
import tkinter as tk
from tkinter import ttk, messagebox
from mysql.connector import Error
from ui_components import (
    RIGHT_BG, APP_BG, CRIMSON, CRIMSON_HOVER, INK, MUTED,
    BORDER_GREY, FONT, RoundedButton, OutlinedIconInput, StatCard
)

ACTIVE_STATUSES = ("Pending", "Assigned", "In Progress")
PAST_STATUSES = ("Completed", "Cancelled")
PAYMENT_METHODS = ("Cash", "eSewa", "Khalti", "Card")
VEHICLE_TYPES = ("Car", "Bike")
PROMO_CODES = {"EVEREST10": 10.0, "CAB20": 20.0, "RIDE5": 5.0}


def _compute_promo_fare(vehicle_type, pickup, dropoff, promo_code):
    base = 300.0 if vehicle_type == "Car" else 140.0
    rate = 14.0 if vehicle_type == "Car" else 8.0
    raw = base + (len(pickup) + len(dropoff)) * rate
    code = (promo_code or "").strip().upper()
    pct = PROMO_CODES.get(code, 0.0)
    disc_amt = round(raw * (pct / 100.0), 2)
    final_fare = round(raw - disc_amt, 2)
    return raw, pct, disc_amt, final_fare


def _format_rating_stars(rating_val):
    if rating_val is None or str(rating_val).strip() == "":
        return "—"
    try:
        r_int = max(1, min(5, int(float(rating_val))))
        return f"{'★' * r_int}{'☆' * (5 - r_int)} ({r_int}/5)"
    except (ValueError, TypeError):
        return "—"


def _build_ride_table(parent, height=4):
    wrap = tk.Frame(parent, bg=RIGHT_BG)
    wrap.pack(fill="both", expand=True)
    cols = ("ID", "Customer", "Driver", "Vehicle", "Pickup", "Drop-off", "Fare (NPR)", "Payment", "Pay Status", "Rating", "Status")
    tree = ttk.Treeview(wrap, columns=cols, show="headings", height=height, style="Everest.Treeview")
    widths = [42, 85, 85, 65, 115, 115, 82, 72, 75, 95, 88]
    for col, w in zip(cols, widths):
        tree.heading(col, text=col)
        tree.column(col, width=w, anchor="center")
    sb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    tree.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    tree.tag_configure("Pending", foreground="#B45309", background="#FFFBEB")
    tree.tag_configure("Assigned", foreground="#1D4ED8", background="#EFF6FF")
    tree.tag_configure("In Progress", foreground="#6D28D9", background="#F5F3FF")
    tree.tag_configure("Completed", foreground="#15803D", background="#F0FDF4")
    tree.tag_configure("Cancelled", foreground="#6B7280", background="#F9FAFB")
    return tree


def _row_to_tuple(row):
    fare_val = float(row[6]) if row[6] is not None else 0.0
    return (
        row[0], row[1], row[2] or "Unassigned", row[3] or "Car",
        row[4], row[5], f"{fare_val:,.2f}", row[7] or "Cash",
        row[8] or "Unpaid", _format_rating_stars(row[9]), row[10] or "Pending"
    )


def _fill_tree(tree, rows):
    for item in tree.get_children():
        tree.delete(item)
    for r in rows:
        tag = r[10] if r[10] in ("Pending", "Assigned", "In Progress", "Completed", "Cancelled") else ""
        tree.insert("", tk.END, values=_row_to_tuple(r), tags=(tag,))


class DriverRidesView(tk.Frame):
    """Simple side-by-side view for Drivers showing Available Rides and Current Ride."""
    def __init__(self, parent, db_conn, db_cursor, username):
        super().__init__(parent, bg=APP_BG)
        self.db_conn = db_conn
        self.db_cursor = db_cursor
        self.username = username
        self._build_ui()
        self.refresh_rides()

    def on_tab_shown(self):
        self.refresh_rides()

    def _build_ui(self):
        top = tk.Frame(self, bg=APP_BG)
        top.pack(fill="x", pady=(0, 8))
        tk.Label(top, text="Available Rides & Current Ride", bg=APP_BG, fg=INK, font=(FONT, 13, "bold")).pack(side="left")
        RoundedButton(top, "Refresh", self.refresh_rides, width=90, height=30, radius=7, bg="#374151", hover="#1F2937", parent_bg=APP_BG, font_size=9).pack(side="right")

        split = tk.Frame(self, bg=APP_BG)
        split.pack(fill="both", expand=True)
        split.columnconfigure(0, weight=1)
        split.columnconfigure(1, weight=1)

        avail_box = tk.Frame(split, bg=RIGHT_BG, padx=14, pady=12, highlightbackground=BORDER_GREY, highlightthickness=1)
        avail_box.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        tk.Label(avail_box, text="Available Rides", bg=RIGHT_BG, fg=INK, font=(FONT, 11, "bold")).pack(anchor="w", pady=(0, 6))
        self.avail_tree = _build_ride_table(avail_box, height=10)
        RoundedButton(avail_box, "Accept Ride", self.accept_ride, width=130, height=34, radius=7, parent_bg=RIGHT_BG, font_size=9).pack(anchor="w", pady=(10, 0))

        cur_box = tk.Frame(split, bg=RIGHT_BG, padx=14, pady=12, highlightbackground=BORDER_GREY, highlightthickness=1)
        cur_box.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        tk.Label(cur_box, text="Current Ride", bg=RIGHT_BG, fg=INK, font=(FONT, 11, "bold")).pack(anchor="w", pady=(0, 6))
        self.current_tree = _build_ride_table(cur_box, height=10)
        btn_bar = tk.Frame(cur_box, bg=RIGHT_BG)
        btn_bar.pack(anchor="w", pady=(10, 0))
        RoundedButton(btn_bar, "Start Ride", lambda: self._set_ride_status("In Progress"), width=115, height=34, radius=7, bg="#2563EB", hover="#1D4ED8", parent_bg=RIGHT_BG, font_size=9).pack(side="left", padx=(0, 8))
        RoundedButton(btn_bar, "Complete Ride", lambda: self._set_ride_status("Completed"), width=130, height=34, radius=7, bg="#16A34A", hover="#15803D", parent_bg=RIGHT_BG, font_size=9).pack(side="left")

    def refresh_rides(self):
        if self.db_cursor is None or self.db_conn is None:
            return
        try:
            self.db_conn.commit()
            sql = "SELECT id, customer_username, driver_username, vehicle_type, pickup_location, dropoff_location, fare, payment_method, payment_status, rating, status "
            self.db_cursor.execute(f"{sql} FROM bookings WHERE status = 'Pending' AND driver_username = 'Unassigned' ORDER BY id DESC")
            avail_rows = self.db_cursor.fetchall()
            self.db_cursor.execute(f"{sql} FROM bookings WHERE driver_username = %s AND status IN ('Assigned', 'In Progress') ORDER BY id DESC", (self.username,))
            cur_rows = self.db_cursor.fetchall()
            _fill_tree(self.avail_tree, avail_rows)
            _fill_tree(self.current_tree, cur_rows)
        except Error as err:
            messagebox.showerror("Database Error", f"Could not load rides: {err}", parent=self)

    def _get_selected(self, tree):
        sel = tree.selection()
        if not sel:
            messagebox.showwarning("No Selection", "Select a ride first.", parent=self)
            return None
        return tree.item(sel[0])["values"]

    def accept_ride(self):
        if self.db_cursor is None or self.db_conn is None:
            return
        try:
            self.db_conn.commit()
            self.db_cursor.execute("SELECT id FROM bookings WHERE driver_username = %s AND status IN ('Assigned', 'In Progress') LIMIT 1", (self.username,))
            if self.db_cursor.fetchone():
                messagebox.showwarning("Active Ride", "Complete your current ride before accepting another.", parent=self)
                return
            row = self._get_selected(self.avail_tree)
            if not row:
                return
            ride_id = int(row[0])
            self.db_cursor.execute(
                """
                UPDATE bookings
                SET driver_username = %s, status = 'Assigned'
                WHERE id = %s
                  AND status = 'Pending'
                  AND (driver_username IS NULL OR driver_username = '' OR driver_username = 'Unassigned' OR driver_username = %s)
                  AND NOT EXISTS (
                      SELECT 1 FROM (
                          SELECT id FROM bookings
                          WHERE driver_username = %s AND status IN ('Assigned', 'In Progress')
                      ) AS active_rides
                  )
                """,
                (self.username, ride_id, self.username, self.username)
            )
            done = self.db_cursor.rowcount
            self.db_conn.commit()
            self.refresh_rides()
            if done == 0:
                self.db_cursor.execute("SELECT id FROM bookings WHERE driver_username = %s AND status IN ('Assigned', 'In Progress') LIMIT 1", (self.username,))
                if self.db_cursor.fetchone():
                    messagebox.showwarning("Active Ride", "Complete your current ride before accepting another.", parent=self)
                else:
                    messagebox.showinfo("Taken", "Another driver already accepted this ride.", parent=self)
            else:
                messagebox.showinfo("Accepted", f"Ride #{ride_id} moved to Current Ride.", parent=self)
        except Error as err:
            self.db_conn.rollback()
            messagebox.showerror("Database Error", f"Could not accept ride: {err}", parent=self)

    def _set_ride_status(self, new_status):
        row = self._get_selected(self.current_tree)
        if not row:
            return
        try:
            self.db_conn.commit()
            if new_status == "Completed" and str(row[7]) == "Cash":
                self.db_cursor.execute("UPDATE bookings SET status = 'Completed', payment_status = 'Paid' WHERE id = %s", (int(row[0]),))
            else:
                self.db_cursor.execute("UPDATE bookings SET status = %s WHERE id = %s", (new_status, int(row[0])))
            self.db_conn.commit()
            self.refresh_rides()
        except Error as err:
            self.db_conn.rollback()
            messagebox.showerror("Database Error", f"Could not update ride: {err}", parent=self)


class BookingFrame(tk.Frame):
    def __init__(self, parent, db_conn, db_cursor, username, role):
        super().__init__(parent, bg=APP_BG)
        self.db_conn = db_conn
        self.db_cursor = db_cursor
        self.username = username
        self.role = role
        self._build_ui()
        self.load_bookings()

    def on_tab_shown(self):
        self.load_bookings()

    def _has_active_customer_ride(self, customer_username):
        if not customer_username:
            return None
        self.db_cursor.execute(
            "SELECT id, pickup_location, dropoff_location, status FROM bookings "
            "WHERE customer_username = %s AND status IN ('Pending', 'Assigned', 'In Progress') "
            "ORDER BY id DESC LIMIT 1",
            (customer_username,)
        )
        return self.db_cursor.fetchone()

    def _has_active_driver_ride(self, driver_username, exclude_booking_id=None):
        if not driver_username or driver_username == "Unassigned":
            return False
        if exclude_booking_id is not None:
            self.db_cursor.execute(
                "SELECT id, pickup_location, dropoff_location, status FROM bookings "
                "WHERE driver_username = %s AND status IN ('Assigned', 'In Progress') AND id != %s LIMIT 1",
                (driver_username, exclude_booking_id)
            )
        else:
            self.db_cursor.execute(
                "SELECT id, pickup_location, dropoff_location, status FROM bookings "
                "WHERE driver_username = %s AND status IN ('Assigned', 'In Progress') LIMIT 1",
                (driver_username,)
            )
        return self.db_cursor.fetchone()

    def _build_ui(self):
        stats_row = tk.Frame(self, bg=APP_BG)
        stats_row.pack(fill="x", pady=(0, 8))
        for i in range(4):
            stats_row.columnconfigure(i, weight=1, uniform="stat")
        self.card_total = StatCard(stats_row, "Total Rides", "0", accent=CRIMSON)
        self.card_total.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.card_active = StatCard(stats_row, "Current (RN)", "0", accent="#F59E0B")
        self.card_active.grid(row=0, column=1, sticky="ew", padx=6)
        self.card_done = StatCard(stats_row, "Past / Completed", "0", accent="#16A34A")
        self.card_done.grid(row=0, column=2, sticky="ew", padx=6)
        fourth_title = "Avg Rating" if self.role == "Driver" else ("Total Revenue" if self.role == "Admin" else "Total Spent")
        self.card_fare = StatCard(stats_row, fourth_title, "0", accent="#2563EB")
        self.card_fare.grid(row=0, column=3, sticky="ew", padx=(6, 0))

        if self.role == "User":
            book_card = tk.Frame(self, bg=RIGHT_BG, padx=14, pady=9, highlightbackground=BORDER_GREY, highlightthickness=1)
            book_card.pack(fill="x", pady=(0, 8))
            tk.Label(book_card, text="Request a Ride — Vehicle, Promocode & Payment Method (Codes: EVEREST10, CAB20, RIDE5)", bg=RIGHT_BG, fg=INK, font=(FONT, 10, "bold")).pack(anchor="w", pady=(0, 6))
            inputs_row = tk.Frame(book_card, bg=RIGHT_BG)
            inputs_row.pack(fill="x")
            self.pickup_input = OutlinedIconInput(inputs_row, placeholder="Pickup", kind="pin", width=155, height=34, radius=7, bg=RIGHT_BG)
            self.pickup_input.pack(side="left", padx=(0, 6))
            self.dropoff_input = OutlinedIconInput(inputs_row, placeholder="Drop-off", kind="pin", width=155, height=34, radius=7, bg=RIGHT_BG)
            self.dropoff_input.pack(side="left", padx=(0, 6))
            tk.Label(inputs_row, text="Vehicle:", bg=RIGHT_BG, fg=INK, font=(FONT, 8, "bold")).pack(side="left", padx=(0, 4))
            self.vehicle_var = tk.StringVar(value="Car")
            ttk.Combobox(inputs_row, textvariable=self.vehicle_var, values=VEHICLE_TYPES, state="readonly", width=7, font=(FONT, 9, "bold")).pack(side="left", padx=(0, 6))
            self.promo_input = OutlinedIconInput(inputs_row, placeholder="Promocode", kind="none", width=120, height=34, radius=7, bg=RIGHT_BG)
            self.promo_input.pack(side="left", padx=(0, 6))
            tk.Label(inputs_row, text="Pay:", bg=RIGHT_BG, fg=INK, font=(FONT, 8, "bold")).pack(side="left", padx=(0, 4))
            self.payment_var = tk.StringVar(value="Cash")
            ttk.Combobox(inputs_row, textvariable=self.payment_var, values=PAYMENT_METHODS, state="readonly", width=8, font=(FONT, 9, "bold")).pack(side="left", padx=(0, 6))
            RoundedButton(inputs_row, "Book Taxi", self.create_booking, width=105, height=34, radius=7, parent_bg=RIGHT_BG, font_size=9).pack(side="left")

        if self.role == "Admin":
            table_card = tk.Frame(self, bg=RIGHT_BG, padx=16, pady=12, highlightbackground=BORDER_GREY, highlightthickness=1)
            table_card.pack(fill="both", expand=True)
            top_bar = tk.Frame(table_card, bg=RIGHT_BG)
            top_bar.pack(fill="x", pady=(0, 8))
            tk.Label(top_bar, text="All System Bookings, Payments & Ratings", bg=RIGHT_BG, fg=INK, font=(FONT, 12, "bold")).pack(side="left")
            RoundedButton(top_bar, "Refresh", self.load_bookings, width=96, height=30, radius=7, bg="#374151", hover="#1F2937", parent_bg=RIGHT_BG, font_size=9).pack(side="right")
            self.admin_tree = _build_ride_table(table_card, height=11)
            action_bar = tk.Frame(table_card, bg=RIGHT_BG)
            action_bar.pack(fill="x", pady=(10, 0))
            self.driver_assign_input = OutlinedIconInput(action_bar, placeholder="Driver username", kind="user", width=210, height=35, radius=7, bg=RIGHT_BG)
            self.driver_assign_input.pack(side="left", padx=(0, 8))
            RoundedButton(action_bar, "Assign Driver", self.admin_assign_driver, width=135, height=35, radius=7, parent_bg=RIGHT_BG, font_size=9).pack(side="left", padx=(0, 8))
            RoundedButton(action_bar, "Mark Paid", lambda: self.set_payment_status(self.admin_tree, "Paid"), width=110, height=35, radius=7, bg="#16A34A", hover="#15803D", parent_bg=RIGHT_BG, font_size=9).pack(side="left", padx=(0, 8))
            RoundedButton(action_bar, "Cancel Ride", lambda: self.update_status(self.admin_tree, "Cancelled"), width=115, height=35, radius=7, bg="#6B7280", hover="#4B5563", parent_bg=RIGHT_BG, font_size=9).pack(side="left")

        elif self.role == "User":
            current_card = tk.Frame(self, bg=RIGHT_BG, padx=14, pady=8, highlightbackground=BORDER_GREY, highlightthickness=1)
            current_card.pack(fill="both", expand=True, pady=(0, 8))
            cur_top = tk.Frame(current_card, bg=RIGHT_BG)
            cur_top.pack(fill="x", pady=(0, 4))
            tk.Label(cur_top, text="Current Rides (Right Now)", bg=RIGHT_BG, fg=INK, font=(FONT, 10, "bold")).pack(side="left")
            RoundedButton(cur_top, "Refresh", self.load_bookings, width=85, height=28, radius=6, bg="#374151", hover="#1F2937", parent_bg=RIGHT_BG, font_size=8).pack(side="right")
            self.user_current_tree = _build_ride_table(current_card, height=3)
            cur_actions = tk.Frame(current_card, bg=RIGHT_BG)
            cur_actions.pack(fill="x", pady=(6, 0))
            tk.Label(cur_actions, text="Payment Method:", bg=RIGHT_BG, fg=INK, font=(FONT, 8, "bold")).pack(side="left", padx=(0, 5))
            self.change_pay_var = tk.StringVar(value="Cash")
            ttk.Combobox(cur_actions, textvariable=self.change_pay_var, values=PAYMENT_METHODS, state="readonly", width=9, font=(FONT, 9)).pack(side="left", padx=(0, 6))
            RoundedButton(cur_actions, "Update Method", self.user_change_payment_method, width=115, height=29, radius=6, bg="#2563EB", hover="#1D4ED8", parent_bg=RIGHT_BG, font_size=8).pack(side="left", padx=(0, 6))
            RoundedButton(cur_actions, "Pay Now", self.user_pay_ride, width=90, height=29, radius=6, bg="#16A34A", hover="#15803D", parent_bg=RIGHT_BG, font_size=8).pack(side="left", padx=(0, 6))
            RoundedButton(cur_actions, "Receipt", lambda: self.show_receipt(self.user_current_tree), width=85, height=29, radius=6, bg="#0F766E", hover="#115E59", parent_bg=RIGHT_BG, font_size=8).pack(side="left", padx=(0, 6))
            RoundedButton(cur_actions, "Cancel Ride", self.user_cancel_booking, width=100, height=29, radius=6, bg="#6B7280", hover="#4B5563", parent_bg=RIGHT_BG, font_size=8).pack(side="left")

            past_card = tk.Frame(self, bg=RIGHT_BG, padx=14, pady=8, highlightbackground=BORDER_GREY, highlightthickness=1)
            past_card.pack(fill="both", expand=True)
            tk.Label(past_card, text="Past Rides (Before)", bg=RIGHT_BG, fg=INK, font=(FONT, 10, "bold")).pack(anchor="w", pady=(0, 4))
            self.user_past_tree = _build_ride_table(past_card, height=3)
            rate_bar = tk.Frame(past_card, bg=RIGHT_BG)
            rate_bar.pack(fill="x", pady=(6, 0))
            tk.Label(rate_bar, text="Stars:", bg=RIGHT_BG, fg=INK, font=(FONT, 8, "bold")).pack(side="left", padx=(0, 5))
            self.rating_var = tk.StringVar(value="5")
            ttk.Combobox(rate_bar, textvariable=self.rating_var, values=("5", "4", "3", "2", "1"), state="readonly", width=5, font=(FONT, 9, "bold")).pack(side="left", padx=(0, 6))
            self.rating_note_input = OutlinedIconInput(rate_bar, placeholder="Optional review comment", kind="none", width=190, height=29, radius=6, bg=RIGHT_BG)
            self.rating_note_input.pack(side="left", padx=(0, 6))
            RoundedButton(rate_bar, "Submit Rating", self.user_submit_rating, width=115, height=29, radius=6, bg="#D97706", hover="#B45309", parent_bg=RIGHT_BG, font_size=8).pack(side="left", padx=(0, 6))
            RoundedButton(rate_bar, "Pay Past Ride", self.user_pay_past_ride, width=105, height=29, radius=6, bg="#16A34A", hover="#15803D", parent_bg=RIGHT_BG, font_size=8).pack(side="left", padx=(0, 6))
            RoundedButton(rate_bar, "Receipt", lambda: self.show_receipt(self.user_past_tree), width=85, height=29, radius=6, bg="#0F766E", hover="#115E59", parent_bg=RIGHT_BG, font_size=8).pack(side="left")

        elif self.role == "Driver":
            top_split = tk.Frame(self, bg=APP_BG)
            top_split.pack(fill="both", expand=True, pady=(0, 8))
            top_split.columnconfigure(0, weight=1)
            top_split.columnconfigure(1, weight=1)
            cur_card = tk.Frame(top_split, bg=RIGHT_BG, padx=12, pady=8, highlightbackground=BORDER_GREY, highlightthickness=1)
            cur_card.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
            cur_hdr = tk.Frame(cur_card, bg=RIGHT_BG)
            cur_hdr.pack(fill="x", pady=(0, 4))
            tk.Label(cur_hdr, text="Current Ride (RN — Max 1)", bg=RIGHT_BG, fg=INK, font=(FONT, 10, "bold")).pack(side="left")
            self.driver_slot_lbl = tk.Label(cur_hdr, text="Slot: Open", bg="#F0FDF4", fg="#15803D", font=(FONT, 8, "bold"), padx=8, pady=2)
            self.driver_slot_lbl.pack(side="right")
            self.driver_current_tree = _build_ride_table(cur_card, height=3)
            cur_btns = tk.Frame(cur_card, bg=RIGHT_BG)
            cur_btns.pack(fill="x", pady=(6, 0))
            RoundedButton(cur_btns, "Start Trip", lambda: self.update_status(self.driver_current_tree, "In Progress"), width=105, height=30, radius=6, bg="#2563EB", hover="#1D4ED8", parent_bg=RIGHT_BG, font_size=8).pack(side="left", padx=(0, 6))
            RoundedButton(cur_btns, "Complete Trip", lambda: self.update_status(self.driver_current_tree, "Completed"), width=120, height=30, radius=6, bg="#16A34A", hover="#15803D", parent_bg=RIGHT_BG, font_size=8).pack(side="left")

            avail_card = tk.Frame(top_split, bg=RIGHT_BG, padx=12, pady=8, highlightbackground=BORDER_GREY, highlightthickness=1)
            avail_card.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
            avail_hdr = tk.Frame(avail_card, bg=RIGHT_BG)
            avail_hdr.pack(fill="x", pady=(0, 4))
            tk.Label(avail_hdr, text="Available Pending Rides", bg=RIGHT_BG, fg=INK, font=(FONT, 10, "bold")).pack(side="left")
            RoundedButton(avail_hdr, "Refresh", self.load_bookings, width=80, height=26, radius=6, bg="#374151", hover="#1F2937", parent_bg=RIGHT_BG, font_size=8).pack(side="right")
            self.driver_available_tree = _build_ride_table(avail_card, height=3)
            avail_btns = tk.Frame(avail_card, bg=RIGHT_BG)
            avail_btns.pack(fill="x", pady=(6, 0))
            RoundedButton(avail_btns, "Accept Ride", self.driver_accept_ride, width=130, height=30, radius=6, parent_bg=RIGHT_BG, font_size=8).pack(side="left")

            past_card = tk.Frame(self, bg=RIGHT_BG, padx=14, pady=8, highlightbackground=BORDER_GREY, highlightthickness=1)
            past_card.pack(fill="both", expand=True)
            past_hdr = tk.Frame(past_card, bg=RIGHT_BG)
            past_hdr.pack(fill="x", pady=(0, 4))
            tk.Label(past_hdr, text="Past Rides (Before)", bg=RIGHT_BG, fg=INK, font=(FONT, 10, "bold")).pack(side="left")
            RoundedButton(past_hdr, "Extract", self.show_extracted_popup, width=105, height=26, radius=6, bg="#0F766E", hover="#115E59", parent_bg=RIGHT_BG, font_size=8).pack(side="right")
            self.driver_past_tree = _build_ride_table(past_card, height=4)

    def load_bookings(self):
        if self.db_cursor is None or self.db_conn is None:
            return
        try:
            self.db_conn.commit()
            select_sql = (
                "SELECT id, customer_username, driver_username, vehicle_type, "
                "pickup_location, dropoff_location, fare, payment_method, payment_status, rating, status "
            )
            if self.role == "Admin":
                self.db_cursor.execute(f"{select_sql} FROM bookings ORDER BY id DESC")
                rows = self.db_cursor.fetchall()
                _fill_tree(self.admin_tree, rows)
                total_rides = len(rows)
                active_rides = sum(1 for r in rows if r[10] in ACTIVE_STATUSES)
                done_rides = sum(1 for r in rows if r[10] in PAST_STATUSES)
                total_fare = sum(float(r[6]) for r in rows if r[10] != "Cancelled")
                fourth_val = f"NPR {total_fare:,.0f}"
            elif self.role == "User":
                self.db_cursor.execute(f"{select_sql} FROM bookings WHERE customer_username = %s ORDER BY id DESC", (self.username,))
                rows = self.db_cursor.fetchall()
                current_rows = [r for r in rows if r[10] in ACTIVE_STATUSES]
                past_rows = [r for r in rows if r[10] in PAST_STATUSES]
                _fill_tree(self.user_current_tree, current_rows)
                _fill_tree(self.user_past_tree, past_rows)
                total_rides = len(rows)
                active_rides = len(current_rows)
                done_rides = len(past_rows)
                total_fare = sum(float(r[6]) for r in rows if r[10] != "Cancelled")
                fourth_val = f"NPR {total_fare:,.0f}"
            elif self.role == "Driver":
                self.db_cursor.execute(f"{select_sql} FROM bookings WHERE driver_username = %s ORDER BY id DESC", (self.username,))
                my_rows = self.db_cursor.fetchall()
                self.db_cursor.execute(f"{select_sql} FROM bookings WHERE status = 'Pending' AND driver_username = 'Unassigned' ORDER BY id DESC")
                pending_rows = self.db_cursor.fetchall()
                current_rows = [r for r in my_rows if r[10] in ACTIVE_STATUSES]
                past_rows = [r for r in my_rows if r[10] in PAST_STATUSES]
                _fill_tree(self.driver_current_tree, current_rows)
                _fill_tree(self.driver_available_tree, pending_rows)
                _fill_tree(self.driver_past_tree, past_rows)
                if len(current_rows) >= 1:
                    self.driver_slot_lbl.config(text=f"Slot: Busy (#{current_rows[0][0]})", bg="#FEF2F2", fg=CRIMSON)
                else:
                    self.driver_slot_lbl.config(text="Slot: Open", bg="#F0FDF4", fg="#15803D")
                rated = [float(r[9]) for r in my_rows if r[9] is not None]
                total_rides = len(my_rows)
                active_rides = len(current_rows)
                done_rides = len(past_rows)
                fourth_val = f"{sum(rated) / len(rated):.1f} ★ ({len(rated)})" if rated else "No Ratings"

            self.card_total.set_value(total_rides)
            self.card_active.set_value(active_rides)
            self.card_done.set_value(done_rides)
            self.card_fare.set_value(fourth_val)
        except Error as err:
            messagebox.showerror("Database Error", f"Failed to load bookings: {err}", parent=self)

    def create_booking(self):
        self.focus()
        self.update_idletasks()
        pickup = self.pickup_input.get()
        dropoff = self.dropoff_input.get()
        vehicle_type = self.vehicle_var.get() or "Car"
        promo_raw = self.promo_input.get().strip().upper()
        pay_method = self.payment_var.get() or "Cash"
        if not pickup or not dropoff:
            messagebox.showwarning("Missing Details", "Enter both pickup and drop-off locations.", parent=self)
            return
        if promo_raw and promo_raw not in PROMO_CODES:
            messagebox.showwarning("Invalid Promocode", "Valid codes: EVEREST10 (10%), CAB20 (20%), RIDE5 (5%).", parent=self)
            return
        try:
            self.db_conn.commit()
            active_ride = self._has_active_customer_ride(self.username)
            if active_ride:
                messagebox.showwarning(
                    "One Active Ride Limit",
                    f"You already have an active ride (#{active_ride[0]}: {active_ride[1]} -> {active_ride[2]}, "
                    f"Status: {active_ride[3]}). Complete or cancel it before booking another.",
                    parent=self
                )
                return
            _, pct, disc_amt, final_fare = _compute_promo_fare(vehicle_type, pickup, dropoff, promo_raw)
            receipt_code = f"EC-{self.username.upper()[:6]}-{os.urandom(2).hex().upper()}"
            self.db_cursor.execute(
                "INSERT INTO bookings (customer_username, driver_username, vehicle_type, pickup_location, dropoff_location, fare, promo_code, discount_amt, payment_method, payment_status, receipt_code, status) "
                "VALUES (%s, 'Unassigned', %s, %s, %s, %s, %s, %s, %s, 'Unpaid', %s, 'Pending')",
                (self.username, vehicle_type, pickup, dropoff, final_fare, promo_raw, disc_amt, pay_method, receipt_code)
            )
            self.db_conn.commit()
            self.pickup_input.clear()
            self.dropoff_input.clear()
            self.promo_input.clear()
            self.load_bookings()
            promo_note = f" | Promo {promo_raw} (-NPR {disc_amt:.2f})" if promo_raw else ""
            messagebox.showinfo("Ride Requested", f"{vehicle_type} ride booked! Fare: NPR {final_fare:.2f}{promo_note} via {pay_method}.", parent=self)
        except Error as err:
            messagebox.showerror("Booking Error", f"Could not create booking: {err}", parent=self)

    def _get_selected_row(self, tree):
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a ride row first.", parent=self)
            return None
        return tree.item(selected[0])["values"]

    def driver_accept_ride(self):
        if self.db_cursor is None or self.db_conn is None:
            return
        try:
            self.db_conn.commit()
            active = self._has_active_driver_ride(self.username)
            if active:
                messagebox.showwarning("One Active Ride Limit", f"You already have active ride #{active[0]}. Complete it first.", parent=self)
                return
            row = self._get_selected_row(self.driver_available_tree)
            if not row:
                return
            booking_id = int(row[0])
            self.db_cursor.execute(
                """
                UPDATE bookings
                SET driver_username = %s, status = 'Assigned'
                WHERE id = %s
                  AND status = 'Pending'
                  AND (driver_username IS NULL OR driver_username = '' OR driver_username = 'Unassigned' OR driver_username = %s)
                  AND NOT EXISTS (
                      SELECT 1 FROM (
                          SELECT id FROM bookings
                          WHERE driver_username = %s AND status IN ('Assigned', 'In Progress')
                      ) AS active_rides
                  )
                """,
                (self.username, booking_id, self.username, self.username)
            )
            updated = self.db_cursor.rowcount
            self.db_conn.commit()
            self.load_bookings()
            if updated == 0:
                active_now = self._has_active_driver_ride(self.username)
                if active_now:
                    messagebox.showwarning("One Active Ride Limit", f"You already have active ride #{active_now[0]}. Complete it first.", parent=self)
                else:
                    messagebox.showinfo("Ride Unavailable", "That ride was already accepted by another driver.", parent=self)
            else:
                messagebox.showinfo("Ride Accepted", f"Ride #{booking_id} is now in your Current Ride section.", parent=self)
        except Error as err:
            self.db_conn.rollback()
            messagebox.showerror("Database Error", f"Could not accept ride: {err}", parent=self)

    def admin_assign_driver(self):
        self.focus()
        self.update_idletasks()
        row = self._get_selected_row(self.admin_tree)
        if not row:
            return
        if row[10] in PAST_STATUSES:
            messagebox.showwarning("Action Not Allowed", f"Cannot assign a driver to a {row[10]} ride.", parent=self)
            return
        driver_user = self.driver_assign_input.get()
        if not driver_user:
            messagebox.showwarning("Missing Driver", "Enter a driver username to assign.", parent=self)
            return
        booking_id = int(row[0])
        try:
            self.db_conn.commit()
            active_ride = self._has_active_driver_ride(driver_user, exclude_booking_id=booking_id)
            if active_ride:
                messagebox.showwarning(
                    "Driver Busy",
                    f"@{driver_user} already has active ride #{active_ride[0]} "
                    f"({active_ride[1]} -> {active_ride[2]}, Status: {active_ride[3]}). "
                    "Complete or unassign that ride first.",
                    parent=self
                )
                return
            self.db_cursor.execute(
                "UPDATE bookings SET driver_username = %s, status = 'Assigned' WHERE id = %s",
                (driver_user, booking_id)
            )
            self.db_conn.commit()
            self.driver_assign_input.clear()
            self.load_bookings()
            messagebox.showinfo("Driver Assigned", f"Ride #{booking_id} assigned to @{driver_user}.", parent=self)
        except Error as err:
            self.db_conn.rollback()
            messagebox.showerror("Update Error", f"Could not assign driver: {err}", parent=self)

    def update_status(self, tree, new_status):
        row = self._get_selected_row(tree)
        if not row:
            return
        current_status = row[10]
        if new_status == "Cancelled" and current_status in PAST_STATUSES:
            messagebox.showwarning("Action Not Allowed", f"Cannot cancel a ride that is already {current_status}.", parent=self)
            return
        try:
            self.db_conn.commit()
            if new_status == "Completed" and str(row[7]) == "Cash":
                self.db_cursor.execute("UPDATE bookings SET status = 'Completed', payment_status = 'Paid' WHERE id = %s", (int(row[0]),))
            else:
                self.db_cursor.execute("UPDATE bookings SET status = %s WHERE id = %s", (new_status, int(row[0])))
            self.db_conn.commit()
            self.load_bookings()
        except Error as err:
            self.db_conn.rollback()
            messagebox.showerror("Status Error", f"Could not update status: {err}", parent=self)

    def set_payment_status(self, tree, pay_status):
        row = self._get_selected_row(tree)
        if not row:
            return
        try:
            self.db_conn.commit()
            self.db_cursor.execute("UPDATE bookings SET payment_status = %s WHERE id = %s", (pay_status, int(row[0])))
            self.db_conn.commit()
            self.load_bookings()
            messagebox.showinfo("Payment Updated", f"Ride #{row[0]} marked as {pay_status}.", parent=self)
        except Error as err:
            self.db_conn.rollback()
            messagebox.showerror("Payment Error", f"Could not update payment status: {err}", parent=self)

    def user_change_payment_method(self):
        row = self._get_selected_row(self.user_current_tree)
        if not row:
            return
        if str(row[8]) == "Paid":
            messagebox.showinfo("Already Paid", "This ride is already paid.", parent=self)
            return
        method = self.change_pay_var.get() or "Cash"
        try:
            self.db_conn.commit()
            self.db_cursor.execute("UPDATE bookings SET payment_method = %s WHERE id = %s", (method, int(row[0])))
            self.db_conn.commit()
            self.load_bookings()
            messagebox.showinfo("Payment Method", f"Ride #{row[0]} payment method set to {method}.", parent=self)
        except Error as err:
            self.db_conn.rollback()
            messagebox.showerror("Payment Error", f"Could not update payment method: {err}", parent=self)

    def user_pay_ride(self):
        row = self._get_selected_row(self.user_current_tree)
        if not row:
            return
        if str(row[8]) == "Paid":
            messagebox.showinfo("Already Paid", f"Ride #{row[0]} is already paid via {row[7]}.", parent=self)
            return
        if messagebox.askyesno("Confirm Payment", f"Pay NPR {row[6]} for Ride #{row[0]} using {row[7]}?", parent=self):
            self.set_payment_status(self.user_current_tree, "Paid")

    def user_pay_past_ride(self):
        row = self._get_selected_row(self.user_past_tree)
        if not row:
            return
        if str(row[10]) == "Cancelled":
            messagebox.showwarning("Cancelled Ride", "Cancelled rides do not require payment.", parent=self)
            return
        if str(row[8]) == "Paid":
            messagebox.showinfo("Already Paid", f"Ride #{row[0]} is already paid via {row[7]}.", parent=self)
            return
        if messagebox.askyesno("Confirm Payment", f"Pay NPR {row[6]} for Ride #{row[0]} using {row[7]}?", parent=self):
            self.set_payment_status(self.user_past_tree, "Paid")

    def user_cancel_booking(self):
        row = self._get_selected_row(self.user_current_tree)
        if not row:
            return
        if row[10] not in ("Pending", "Assigned"):
            messagebox.showwarning("Cannot Cancel", "Only Pending or Assigned rides can be cancelled.", parent=self)
            return
        self.update_status(self.user_current_tree, "Cancelled")

    def user_submit_rating(self):
        self.focus()
        self.update_idletasks()
        row = self._get_selected_row(self.user_past_tree)
        if not row:
            return
        if str(row[10]) != "Completed":
            messagebox.showwarning("Cannot Rate", "You can only rate Completed rides.", parent=self)
            return
        try:
            stars = int(self.rating_var.get())
            if stars < 1 or stars > 5:
                raise ValueError()
        except ValueError:
            messagebox.showwarning("Invalid Rating", "Choose a rating between 1 and 5 stars.", parent=self)
            return
        note = self.rating_note_input.get()
        try:
            self.db_conn.commit()
            self.db_cursor.execute(
                "UPDATE bookings SET rating = %s, rating_comment = %s WHERE id = %s AND customer_username = %s",
                (stars, note, int(row[0]), self.username)
            )
            self.db_conn.commit()
            self.rating_note_input.clear()
            self.load_bookings()
            messagebox.showinfo("Rating Saved", f"Thanks! You rated Ride #{row[0]} {stars}/5 stars.", parent=self)
        except Error as err:
            self.db_conn.rollback()
            messagebox.showerror("Rating Error", f"Could not save rating: {err}", parent=self)

    def show_receipt(self, tree):
        row = self._get_selected_row(tree)
        if not row:
            return
        booking_id = int(row[0])
        receipt_code = f"EC-RIDE-{booking_id:05d}"
        promo_str, disc_amt, comment_val = "", 0.0, ""
        try:
            self.db_conn.commit()
            self.db_cursor.execute("SELECT receipt_code, promo_code, discount_amt, rating_comment FROM bookings WHERE id = %s", (booking_id,))
            extra = self.db_cursor.fetchone()
            if extra:
                receipt_code = str(extra[0] or receipt_code)
                promo_str = str(extra[1] or "")
                disc_amt = float(extra[2] or 0.0)
                comment_val = str(extra[3] or "")
        except Error:
            pass
        promo_line = f"{promo_str} (-NPR {disc_amt:.2f})" if promo_str else "None"
        lines = [
            "EVEREST CAB — RIDE RECEIPT",
            "============================",
            f"Receipt ID : {receipt_code}",
            f"Booking ID : #{row[0]}",
            f"Customer   : @{row[1]}",
            f"Driver     : @{row[2]}",
            f"Vehicle    : {row[3]}",
            f"Route      : {row[4]} -> {row[5]}",
            f"Promocode  : {promo_line}",
            f"Total Fare : NPR {row[6]}",
            f"Payment    : {row[7]} ({row[8]})",
            f"Status     : {row[10]}",
            f"Rating     : {row[9]}" + (f" — {comment_val}" if comment_val else ""),
        ]
        messagebox.showinfo("Ride Receipt", "\n".join(lines), parent=self)

    def show_extracted_popup(self):
        messagebox.showinfo("Extracted", "Things extracted", parent=self)
