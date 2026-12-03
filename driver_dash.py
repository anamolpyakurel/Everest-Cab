from ui_components import DashboardShell
from bookings import BookingFrame, DriverRidesView
from profile_tab import ProfileTab


class DriverDashboard(DashboardShell):
    def __init__(self, master, db_conn, db_cursor, username, display_name):
        self.db_conn = db_conn
        self.db_cursor = db_cursor
        self.username = username
        self.display_name = display_name

        super().__init__(
            master=master,
            window_title="Everest Cab - Driver Portal",
            portal_label="DRIVER PORTAL",
            user_badge=f"Driver: {display_name}",
            tabs=[
                ("live_rides", "Available & Current Rides", self._build_live_rides),
                ("bookings", "All Rides (RN & Past)", self._build_bookings),
                ("profile", "Profile", self._build_profile),
            ],
            on_logout=self.logout,
        )

    def _build_live_rides(self, parent):
        return DriverRidesView(parent, self.db_conn, self.db_cursor, username=self.username)

    def _build_bookings(self, parent):
        self.booking_panel = BookingFrame(
            parent, self.db_conn, self.db_cursor, username=self.username, role="Driver"
        )
        return self.booking_panel

    def _build_profile(self, parent):
        return ProfileTab(
            parent, self.db_conn, self.db_cursor,
            username=self.username, role="Driver",
            on_name_updated=lambda new_name: self.set_user_badge(f"Driver: {new_name}")
        )

    def logout(self):
        self.destroy()
        self.master.deiconify()
