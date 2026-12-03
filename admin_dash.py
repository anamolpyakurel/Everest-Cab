from ui_components import DashboardShell
from bookings import BookingFrame
from profile_tab import ProfileTab, UsersDirectoryTab


class AdminDashboard(DashboardShell):
    def __init__(self, master, db_conn, db_cursor, username, display_name):
        self.db_conn = db_conn
        self.db_cursor = db_cursor
        self.username = username

        super().__init__(
            master=master,
            window_title="Everest Cab - Admin Portal",
            portal_label="ADMIN PORTAL",
            user_badge=f"Admin: {display_name}",
            tabs=[
                ("bookings", "All Bookings", self._build_bookings),
                ("users", "Users & Drivers", self._build_users),
                ("profile", "Profile", self._build_profile),
            ],
            on_logout=self.logout,
        )

    def _build_bookings(self, parent):
        self.booking_panel = BookingFrame(
            parent, self.db_conn, self.db_cursor, username=self.username, role="Admin"
        )
        return self.booking_panel

    def _build_users(self, parent):
        return UsersDirectoryTab(
            parent, self.db_conn, self.db_cursor, current_admin_username=self.username
        )

    def _build_profile(self, parent):
        return ProfileTab(
            parent, self.db_conn, self.db_cursor,
            username=self.username, role="Admin",
            on_name_updated=lambda new_name: self.set_user_badge(f"Admin: {new_name}")
        )

    def logout(self):
        self.destroy()
        self.master.deiconify()
