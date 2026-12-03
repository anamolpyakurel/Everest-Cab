import re
import tkinter as tk
from tkinter import messagebox, ttk
from mysql.connector import Error
from ui_components import (
    RIGHT_BG, APP_BG, CRIMSON, CRIMSON_HOVER, INK, MUTED,
    BORDER_GREY, FONT, RoundedButton, OutlinedIconInput
)


class ProfileTab(tk.Frame):
    """Profile editor (name, email, phone, address, password) for Admin, Driver, and User."""
    def __init__(self, parent, db_conn, db_cursor, username, role, on_name_updated=None):
        super().__init__(parent, bg=APP_BG)
        self.db_conn = db_conn
        self.db_cursor = db_cursor
        self.username = username
        self.role = role
        self.on_name_updated = on_name_updated

        self._build_ui()
        self.load_profile()

    def _popup_add_file(self):
        win = tk.Toplevel(self)
        win.title("Files")
        win.geometry("320x145")
        win.resizable(False, False)
        win.configure(bg=RIGHT_BG)
        win.transient(self)
        win.grab_set()
        tk.Label(win, text="Add files here", bg=RIGHT_BG, fg=INK, font=(FONT, 12, "bold")).pack(pady=(26, 18))

        def done():
            win.destroy()

        RoundedButton(win, text="Done", command=done, width=120, height=34, radius=8, parent_bg=RIGHT_BG, font_size=9).pack()

    def on_tab_shown(self):
        self.load_profile()

    def _build_ui(self):
        card = tk.Frame(
            self, bg=RIGHT_BG, padx=24, pady=20,
            highlightbackground=BORDER_GREY, highlightthickness=1
        )
        card.pack(fill="both", expand=True)

        tk.Label(
            card, text="Account & Profile Settings", bg=RIGHT_BG, fg=INK,
            font=(FONT, 14, "bold"), anchor="w"
        ).pack(fill="x")
        tk.Label(
            card, text=f"Signed in as @{self.username}  •  Role: {self.role}",
            bg=RIGHT_BG, fg=MUTED, font=(FONT, 9), anchor="w"
        ).pack(fill="x", pady=(2, 18))

        grid = tk.Frame(card, bg=RIGHT_BG)
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        def make_box(row, col, label_text, placeholder, kind="none", is_password=False, colspan=1):
            cell = tk.Frame(grid, bg=RIGHT_BG)
            cell.grid(
                row=row, column=col, columnspan=colspan, sticky="ew",
                padx=(0, 12) if col == 0 else (12, 0), pady=8
            )
            tk.Label(cell, text=label_text, bg=RIGHT_BG, fg=INK,
                     font=(FONT, 9, "bold"), anchor="w").pack(fill="x", pady=(0, 4))
            inp = OutlinedIconInput(
                cell, placeholder=placeholder, kind=kind,
                is_password=is_password, width=420, height=40, radius=8, bg=RIGHT_BG
            )
            inp.pack(fill="x")
            return inp

        self.name_input = make_box(0, 0, "Full Name", "Your full name", kind="user")
        self.phone_input = make_box(0, 1, "Phone (97 / 98, 10 digits)", "98XXXXXXXX", kind="none")
        self.email_input = make_box(1, 0, "Email", "you@example.com", kind="none")
        self.address_input = make_box(1, 1, "Address", "City / Area", kind="pin")
        self.doc_input = None
        pass_row = 2
        self.pass_input = make_box(
            pass_row, 0, "New Password (leave blank to keep current)",
            "Enter new password", kind="lock", is_password=True, colspan=2
        )

        btn_row = tk.Frame(card, bg=RIGHT_BG)
        btn_row.pack(fill="x", pady=(18, 0))

        RoundedButton(
            btn_row, "Save Changes", self.save_profile,
            width=170, height=40, radius=8, bg=CRIMSON, hover=CRIMSON_HOVER,
            parent_bg=RIGHT_BG, font_size=10
        ).pack(side="left", padx=(0, 12))

        RoundedButton(
            btn_row, "Reload", self.load_profile,
            width=110, height=40, radius=8, bg="#374151", hover="#1F2937",
            parent_bg=RIGHT_BG, font_size=10
        ).pack(side="left")

    def load_profile(self):
        if self.db_cursor is None or self.db_conn is None:
            return
        try:
            self.db_conn.commit()
            self.db_cursor.execute(
                "SELECT full_name, email, phone, address, document_info, doc_status FROM users WHERE username = %s",
                (self.username,)
            )
            row = self.db_cursor.fetchone()
            if row:
                self.name_input.set_value(row[0] or "")
                self.email_input.set_value(row[1] or "")
                self.phone_input.set_value(row[2] or "")
                self.address_input.set_value(row[3] or "")

            else:
                self.name_input.set_value(self.username.capitalize())
        except Error as err:
            messagebox.showerror("Database Error", f"Could not load profile: {err}", parent=self)

    def save_profile(self):
        self.focus()
        self.update_idletasks()

        full_name = self.name_input.get()
        email = self.email_input.get()
        phone = self.phone_input.get()
        address = self.address_input.get()
        new_pass = self.pass_input.get()
        doc_val = self.doc_input.get() if self.doc_input is not None else ""

        if not full_name:
            messagebox.showwarning("Missing Name", "Full name cannot be empty.", parent=self)
            return

        if phone and not re.match(r"^(97|98)\d{8}$", phone):
            messagebox.showerror("Invalid Phone", "Phone must be 10 digits starting with 97 or 98.", parent=self)
            return

        if email and not re.match(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", email):
            messagebox.showerror("Invalid Email", "Please enter a valid email address.", parent=self)
            return

        if self.db_cursor is None or self.db_conn is None:
            if callable(self.on_name_updated):
                self.on_name_updated(full_name)
            messagebox.showinfo("Updated", "Display name updated for this session.", parent=self)
            return

        try:
            self.db_cursor.execute("SELECT id, doc_status FROM users WHERE username = %s", (self.username,))
            exists = self.db_cursor.fetchone()
            if exists:
                new_doc_status = exists[1]
                if self.role == "Driver" and doc_val:
                    new_doc_status = "Pending Review"
                if new_pass:
                    self.db_cursor.execute(
                        """
                        UPDATE users
                        SET full_name = %s, email = %s, phone = %s, address = %s,
                            document_info = %s, doc_status = %s, password = %s
                        WHERE username = %s
                        """,
                        (full_name, email, phone, address, doc_val, new_doc_status, new_pass, self.username)
                    )
                else:
                    self.db_cursor.execute(
                        """
                        UPDATE users
                        SET full_name = %s, email = %s, phone = %s, address = %s,
                            document_info = %s, doc_status = %s
                        WHERE username = %s
                        """,
                        (full_name, email, phone, address, doc_val, new_doc_status, self.username)
                    )
                self.db_conn.commit()
            self.pass_input.clear()
            if callable(self.on_name_updated):
                self.on_name_updated(full_name)
            messagebox.showinfo("Saved", "Your profile has been updated.", parent=self)
        except Error as err:
            messagebox.showerror("Database Error", f"Could not save profile: {err}", parent=self)


class UsersDirectoryTab(tk.Frame):
    """Admin-only tab to view and delete registered users & drivers."""
    def __init__(self, parent, db_conn, db_cursor, current_admin_username="admin"):
        super().__init__(parent, bg=APP_BG)
        self.db_conn = db_conn
        self.db_cursor = db_cursor
        self.current_admin_username = current_admin_username

        card = tk.Frame(
            self, bg=RIGHT_BG, padx=18, pady=14,
            highlightbackground=BORDER_GREY, highlightthickness=1
        )
        card.pack(fill="both", expand=True)

        top = tk.Frame(card, bg=RIGHT_BG)
        top.pack(fill="x", pady=(0, 10))
        tk.Label(top, text="Registered Accounts", bg=RIGHT_BG, fg=INK,
                 font=(FONT, 12, "bold")).pack(side="left")
        RoundedButton(
            top, "Refresh", self.load_users,
            width=96, height=32, radius=7, bg="#374151", hover="#1F2937",
            parent_bg=RIGHT_BG, font_size=9
        ).pack(side="right")

        tree_wrap = tk.Frame(card, bg=RIGHT_BG)
        tree_wrap.pack(fill="both", expand=True)

        cols = ("ID", "Username", "Full Name", "Role", "Phone", "Document", "Doc Status", "Address")
        self.tree = ttk.Treeview(tree_wrap, columns=cols, show="headings", height=11, style="Everest.Treeview")
        for col, w in zip(cols, [50, 110, 135, 80, 105, 150, 115, 130]):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w, anchor="center")

        scrollbar = ttk.Scrollbar(tree_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        action_bar = tk.Frame(card, bg=RIGHT_BG)
        action_bar.pack(fill="x", pady=(12, 0))

        RoundedButton(action_bar, "Verify Doc", lambda: self.set_doc_status("Verified"), width=115, height=35, radius=7, bg="#16A34A", hover="#15803D", parent_bg=RIGHT_BG, font_size=9).pack(side="left", padx=(0, 6))
        RoundedButton(action_bar, "Reject Doc", lambda: self.set_doc_status("Rejected"), width=105, height=35, radius=7, bg="#D97706", hover="#B45309", parent_bg=RIGHT_BG, font_size=9).pack(side="left", padx=(0, 12))
        self.delete_user_input = OutlinedIconInput(
            action_bar, placeholder="Or enter username to delete",
            kind="user", width=230, height=36, radius=7, bg=RIGHT_BG
        )
        self.delete_user_input.pack(side="left", padx=(0, 10))

        RoundedButton(
            action_bar, "Delete User", self.delete_user,
            width=155, height=36, radius=7, bg=CRIMSON, hover=CRIMSON_HOVER,
            parent_bg=RIGHT_BG, font_size=9
        ).pack(side="left")

        self.load_users()

    def _popup_add_file(self):
        win = tk.Toplevel(self)
        win.title("Files")
        win.geometry("320x145")
        win.resizable(False, False)
        win.configure(bg=RIGHT_BG)
        win.transient(self)
        win.grab_set()
        tk.Label(win, text="Add files here", bg=RIGHT_BG, fg=INK, font=(FONT, 12, "bold")).pack(pady=(26, 18))

        def done():
            win.destroy()

        RoundedButton(win, text="Done", command=done, width=120, height=34, radius=8, parent_bg=RIGHT_BG, font_size=9).pack()

    def on_tab_shown(self):
        self.load_users()

    def load_users(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        if self.db_cursor is None or self.db_conn is None:
            return
        try:
            self.db_conn.commit()
            self.db_cursor.execute(
                "SELECT id, username, full_name, role, phone, document_info, doc_status, address FROM users ORDER BY id DESC"
            )
            for row in self.db_cursor.fetchall():
                self.tree.insert("", tk.END, values=(row[0], row[1], row[2], row[3], row[4], row[5] or "—", row[6] or "Not Required", row[7]))
        except Error as err:
            messagebox.showerror("Database Error", f"Could not load users: {err}", parent=self)

    def set_doc_status(self, new_status):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Select a driver row first.", parent=self)
            return
        values = self.tree.item(selected[0])["values"]
        user_id = int(values[0])
        target_user = str(values[1])
        target_role = str(values[3])
        if target_role != "Driver":
            messagebox.showwarning("Driver Only", "Document verification applies to Driver accounts.", parent=self)
            return
        try:
            self.db_conn.commit()
            self.db_cursor.execute("UPDATE users SET doc_status = %s WHERE id = %s", (new_status, user_id))
            self.db_conn.commit()
            self.load_users()
            messagebox.showinfo("Document Status", f"Driver '@{target_user}' marked as {new_status}.", parent=self)
        except Error as err:
            self.db_conn.rollback()
            messagebox.showerror("Database Error", f"Could not update document status: {err}", parent=self)
    def delete_user(self):
        self.focus()
        self.update_idletasks()

        if self.db_cursor is None or self.db_conn is None:
            messagebox.showerror("Database Offline", "MySQL is not connected.", parent=self)
            return

        selected = self.tree.selection()
        typed_username = self.delete_user_input.get()

        try:
            self.db_conn.commit()

            if selected:
                values = self.tree.item(selected[0])["values"]
                user_id = int(values[0])
                target_username = str(values[1])
                target_role = str(values[3])
            elif typed_username:
                self.db_cursor.execute(
                    "SELECT id, username, role FROM users WHERE username = %s",
                    (typed_username,)
                )
                found = self.db_cursor.fetchone()
                if not found:
                    messagebox.showerror(
                        "Not Found",
                        f"No registered user found with username '{typed_username}'.",
                        parent=self
                    )
                    return
                user_id = int(found[0])
                target_username = str(found[1])
                target_role = str(found[2])
            else:
                messagebox.showwarning(
                    "No User Selected",
                    "Select a user row in the table or enter a username to delete.",
                    parent=self
                )
                return

            if target_username in ("admin", self.current_admin_username) or target_role == "Admin":
                messagebox.showwarning(
                    "Action Not Allowed",
                    "Admin accounts cannot be deleted.",
                    parent=self
                )
                return

            confirm = messagebox.askyesno(
                "Confirm Delete User",
                f"Delete user '@{target_username}' ({target_role})?",
                parent=self
            )
            if not confirm:
                return

            if target_role == "Driver":
                self.db_cursor.execute(
                    "UPDATE bookings SET driver_username = 'Unassigned', status = 'Pending' "
                    "WHERE driver_username = %s AND status IN ('Assigned', 'In Progress')",
                    (target_username,)
                )
            elif target_role == "User":
                self.db_cursor.execute(
                    "UPDATE bookings SET status = 'Cancelled' "
                    "WHERE customer_username = %s AND status IN ('Pending', 'Assigned', 'In Progress')",
                    (target_username,)
                )

            self.db_cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
            deleted_count = self.db_cursor.rowcount
            self.db_conn.commit()

            self.delete_user_input.clear()
            self.load_users()

            if deleted_count > 0:
                messagebox.showinfo("Deleted", f"User '@{target_username}' deleted.", parent=self)
            else:
                messagebox.showwarning("Not Deleted", "User record was not found in database.", parent=self)
        except Error as err:
            self.db_conn.rollback()
            messagebox.showerror("Database Error", f"Could not delete user: {err}", parent=self)
