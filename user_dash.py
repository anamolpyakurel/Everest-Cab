from ui_components import DashboardShell
from bookings import BookingFrame
from profile_tab import ProfileTab


class UserDashboard(DashboardShell):
    def __init__(self, master, db_conn, db_cursor, username, display_name):
        self.db_conn = db_conn
        self.db_cursor = db_cursor
        self.username = username

        super().__init__(
            master=master,
            window_title="Everest Cab - Customer Portal",
            portal_label="CUSTOMER PORTAL",
            user_badge=f"Customer: {display_name}",
            tabs=[
                ("bookings", "Rides (RN & Past)", self._build_bookings),
                ("profile", "Profile", self._build_profile),
            ],
            on_logout=self.logout,
        )

    def _build_bookings(self, parent):
        self.booking_panel = BookingFrame(
            parent, self.db_conn, self.db_cursor, username=self.username, role="User"
        )
        return self.booking_panel

    def _build_profile(self, parent):
        return ProfileTab(
            parent, self.db_conn, self.db_cursor,
            username=self.username, role="User",
            on_name_updated=lambda new_name: self.set_user_badge(f"Customer: {new_name}")
        )

    def logout(self):
        self.destroy()
        self.master.deiconify()
