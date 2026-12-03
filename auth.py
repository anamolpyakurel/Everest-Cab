from datetime import date, datetime
import os
import re
import tkinter as tk
from tkinter import messagebox
from mysql.connector import Error

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

from db import DB_CONFIG, get_db_connection
from ui_components import (
    LEFT_BG, LEFT_EDGE_RED, RIGHT_BG, CRIMSON, CRIMSON_HOVER,
    INK, MUTED, PLACEHOLDER, TAXI_YELLOW, MTN_LIGHT, MTN_MID,
    MTN_DARK, SNOW_WHITE, FONT, rounded_rect, calculate_age,
    RoundedButton, OutlinedIconInput
)
from admin_dash import AdminDashboard
from user_dash import UserDashboard
from driver_dash import DriverDashboard

SIDE_IMAGE_PATH = "image_88b944.jpg"


class LoginPage(tk.Tk):
    W, H = 960, 560

    def __init__(self):
        super().__init__()
        self.title("Everest Cab - Login")
        self.configure(bg=RIGHT_BG)
        self.resizable(False, False)
        x = (self.winfo_screenwidth() - self.W) // 2
        y = (self.winfo_screenheight() - self.H) // 2
        self.geometry(f"{self.W}x{self.H}+{x}+{y}")

        try:
            self.db_conn, self.db_cursor = get_db_connection()
        except Error as err:
            self.db_conn, self.db_cursor = None, None
            messagebox.showerror(
                "MySQL Connection Error",
                f"Could not connect to MySQL as '{DB_CONFIG['user']}':\n{err}\n\n"
                "Check DB_CONFIG['password'] and make sure MySQL is running."
            )

        self.side_img = None
        self.build_left()
        self.build_right()
        self.bind("<Return>", lambda e: self.login())

    def _resolve_side_image_path(self):
        if os.path.isabs(SIDE_IMAGE_PATH):
            return SIDE_IMAGE_PATH
        script_dir = os.path.dirname(os.path.abspath(__file__))
        for name in (SIDE_IMAGE_PATH, "image_88b944.jpg", "side_banner.png", "side_banner.jpg"):
            candidate = os.path.join(script_dir, name)
            if os.path.exists(candidate):
                return candidate
        return SIDE_IMAGE_PATH

    @staticmethod
    def _hex_to_rgb(hex_color):
        hex_color = hex_color.lstrip("#")
        return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))

    def _load_side_image(self, target_w, target_h):
        img_path = self._resolve_side_image_path()
        if not os.path.exists(img_path):
            return None

        if HAS_PIL:
            src = Image.open(img_path).convert("RGB")
            if src.width > 40:
                left_strip = src.crop((0, 0, 6, src.height))
                avg_left = tuple(
                    sum(px[ch] for px in left_strip.getdata()) / left_strip.width / left_strip.height
                    for ch in range(3)
                )
                if sum(avg_left) / 3 < 130:
                    src = src.crop((8, 0, src.width, src.height))

            scale = max(target_w / src.width, target_h / src.height)
            scaled_w = max(1, round(src.width * scale))
            scaled_h = max(1, round(src.height * scale))
            smooth_img = src.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS)

            if scale > 1.05:
                smooth_img = smooth_img.filter(ImageFilter.SMOOTH)

            crop_x = max(0, (scaled_w - target_w) // 2)
            crop_y = max(0, (scaled_h - target_h) // 2)
            fitted = smooth_img.crop((crop_x, crop_y, crop_x + target_w, crop_y + target_h))

            bg_rgb = self._hex_to_rgb(LEFT_BG)
            bg_layer = Image.new("RGB", (target_w, target_h), bg_rgb)
            feather = max(8, min(target_w, target_h) // 24)
            mask = Image.new("L", (target_w, target_h), 255)
            draw = ImageDraw.Draw(mask)
            for step in range(feather):
                alpha = int(255 * ((step + 1) / feather))
                draw.rectangle(
                    [step, step, target_w - 1 - step, target_h - 1 - step],
                    outline=alpha
                )
            mask = mask.filter(ImageFilter.GaussianBlur(radius=max(1.5, feather / 3)))
            blended = Image.composite(fitted, bg_layer, mask)
            return ImageTk.PhotoImage(blended)

        try:
            photo = tk.PhotoImage(file=img_path)
            scale_x = max(1, round(photo.width() / target_w))
            scale_y = max(1, round(photo.height() / target_h))
            factor = max(scale_x, scale_y)
            if factor > 1:
                photo = photo.subsample(factor, factor)
            return photo
        except tk.TclError:
            return None

    def build_left(self):
        left_w = int(self.W * 0.46)
        c = tk.Canvas(self, width=left_w, height=self.H, bg=LEFT_BG, highlightthickness=0)
        c.pack(side="left", fill="y")

        self.side_img = self._load_side_image(left_w, self.H)
        if self.side_img is not None:
            c.create_image(left_w / 2, self.H / 2, image=self.side_img, anchor="center")
            return

        c.create_rectangle(0, 0, 5, self.H, fill=LEFT_EDGE_RED, outline="")
        bx, by = 52, 42
        c.create_polygon(bx, by + 44, bx + 28, by + 2, bx + 56, by + 44,
                         outline=INK, width=1.6, fill="")
        c.create_polygon(bx + 24, by + 44, bx + 50, by + 8, bx + 76, by + 44,
                         outline=INK, width=1.6, fill="")
        c.create_rectangle(bx + 28, by + 31, bx + 64, by + 41,
                           fill=TAXI_YELLOW, outline=INK, width=1.2)
        c.create_polygon(bx + 34, by + 31, bx + 38, by + 25, bx + 54, by + 25, bx + 58, by + 31,
                         fill=TAXI_YELLOW, outline=INK, width=1.2)
        c.create_oval(bx + 31, by + 38, bx + 39, by + 46, fill=INK, outline="")
        c.create_oval(bx + 53, by + 38, bx + 61, by + 46, fill=INK, outline="")

        c.create_text(bx + 90, by + 16, anchor="w", text="EVEREST CAB",
                      fill=INK, font=(FONT, 16, "bold"))
        c.create_text(bx + 90, by + 39, anchor="w", text="City Taxi Booking",
                      fill=MUTED, font=(FONT, 10))

        cx = left_w / 2
        c.create_polygon(cx - 145, 420, cx - 78, 225, cx - 12, 420, fill=MTN_MID, outline="")
        c.create_polygon(cx - 78, 225, cx - 96, 277, cx - 84, 271, cx - 78, 282,
                         cx - 70, 270, cx - 60, 277, fill=SNOW_WHITE, outline="")
        c.create_polygon(cx - 65, 420, cx + 12, 160, cx + 92, 420, fill=MTN_LIGHT, outline="")
        c.create_polygon(cx + 12, 420, cx + 12, 160, cx + 92, 420, fill=MTN_MID, outline="")
        c.create_polygon(cx + 12, 160, cx - 14, 248, cx, 238, cx + 12, 255,
                         cx + 25, 237, cx + 39, 248, fill=SNOW_WHITE, outline="")
        c.create_polygon(cx + 18, 420, cx + 88, 245, cx + 155, 420, fill=MTN_DARK, outline="")
        c.create_polygon(cx + 88, 245, cx + 72, 286, cx + 83, 280, cx + 88, 290,
                         cx + 95, 280, cx + 104, 286, fill=SNOW_WHITE, outline="")
        c.create_polygon(cx - 155, 420, cx - 105, 345, cx - 45, 420, fill="#89A8C7", outline="")
        c.create_polygon(cx + 35, 420, cx + 95, 340, cx + 160, 420, fill="#7E9EC0", outline="")
        c.create_polygon(
            cx + 5, 330, cx + 22, 330, cx - 32, 355, cx + 45, 385,
            cx - 18, 420, cx - 68, 420, cx + 8, 386, cx - 56, 354,
            fill="#F8FAFC", outline="", smooth=True
        )
        c.create_line(cx + 12, 332, cx - 22, 354, fill="#94A3B8", width=1.5, dash=(4, 4))
        c.create_line(cx - 22, 354, cx + 18, 385, fill="#94A3B8", width=1.5, dash=(4, 4))
        c.create_line(cx + 18, 385, cx - 42, 418, fill="#94A3B8", width=1.5, dash=(4, 4))
        self._draw_road_taxi(c, cx - 58, 376)

    def _draw_road_taxi(self, c, x, y):
        c.create_oval(x - 4, y + 32, x + 62, y + 41, fill="#94A3B8", outline="")
        rounded_rect(c, x, y + 10, x + 58, y + 29, 6, fill=TAXI_YELLOW, outline=INK, width=1.2)
        c.create_polygon(x + 11, y + 10, x + 17, y, x + 41, y, x + 47, y + 10,
                         fill=TAXI_YELLOW, outline=INK, width=1.2)
        c.create_polygon(x + 15, y + 9, x + 19, y + 2.5, x + 28, y + 2.5, x + 28, y + 9,
                         fill="#E0F2FE", outline=INK, width=1)
        c.create_polygon(x + 31, y + 9, x + 31, y + 2.5, x + 40, y + 2.5, x + 44, y + 9,
                         fill="#E0F2FE", outline=INK, width=1)
        c.create_rectangle(x + 2, y + 19, x + 56, y + 23, fill="#FFFFFF", outline="")
        for sx in range(int(x + 3), int(x + 54), 6):
            c.create_rectangle(sx, y + 19, sx + 3, y + 21, fill=INK, outline="")
            c.create_rectangle(sx + 3, y + 21, sx + 6, y + 23, fill=INK, outline="")
        for wx in (x + 13, x + 45):
            c.create_oval(wx - 6.5, y + 23, wx + 6.5, y + 36, fill=INK, outline="")
            c.create_oval(wx - 2.5, y + 27, wx + 2.5, y + 32, fill="#CBD5E1", outline="")

    def build_right(self):
        right = tk.Frame(self, bg=RIGHT_BG)
        right.pack(side="right", fill="both", expand=True)

        form = tk.Frame(right, bg=RIGHT_BG)
        form.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(form, text="Sign In", bg=RIGHT_BG, fg=INK,
                 font=(FONT, 24, "bold")).pack()
        tk.Label(form, text="Enter your details to continue", bg=RIGHT_BG, fg=MUTED,
                 font=(FONT, 10)).pack(pady=(4, 24))

        self.user_input = OutlinedIconInput(
            form, placeholder="Username", kind="user",
            is_password=False, width=340, height=44, radius=8, bg=RIGHT_BG
        )
        self.user_input.pack(pady=(0, 14))

        self.pwd_input = OutlinedIconInput(
            form, placeholder="Password", kind="lock",
            is_password=True, width=340, height=44, radius=8, bg=RIGHT_BG
        )
        self.pwd_input.pack()

        opts = tk.Frame(form, bg=RIGHT_BG, width=340)
        opts.pack(fill="x", pady=(12, 6))

        self.remember_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            opts, text="Remember me", variable=self.remember_var,
            bg=RIGHT_BG, activebackground=RIGHT_BG, fg=INK,
            selectcolor=RIGHT_BG, font=(FONT, 9), bd=0, highlightthickness=0, cursor="hand2"
        ).pack(side="left")

        forgot_lbl = tk.Label(
            opts, text="Forgot password?", bg=RIGHT_BG, fg=MUTED,
            font=(FONT, 9, "underline"), cursor="hand2"
        )
        forgot_lbl.pack(side="right")
        forgot_lbl.bind("<Button-1>", lambda e: messagebox.showinfo("Everest Cab", "Password reset coming soon."))

        self.error_lbl = tk.Label(form, text="", bg=RIGHT_BG, fg=CRIMSON, font=(FONT, 9))
        self.error_lbl.pack(anchor="w", pady=(0, 6))

        RoundedButton(
            form, text="Sign In", command=self.login,
            width=340, height=44, radius=8, bg=CRIMSON, hover=CRIMSON_HOVER, fg="#FFFFFF", parent_bg=RIGHT_BG
        ).pack()

        foot = tk.Frame(form, bg=RIGHT_BG)
        foot.pack(pady=(18, 0))
        tk.Label(foot, text="Don't have an account? ", bg=RIGHT_BG, fg=MUTED, font=(FONT, 9)).pack(side="left")
        signup_lbl = tk.Label(foot, text="Sign Up", bg=RIGHT_BG, fg=INK, font=(FONT, 9, "bold"), cursor="hand2")
        signup_lbl.pack(side="left")
        signup_lbl.bind("<Button-1>", lambda e: self.open_register_window())

    def route_to_dashboard(self, username, display_name, role):
        self.withdraw()
        if role == "Admin":
            AdminDashboard(self, self.db_conn, self.db_cursor, username, display_name)
        elif role == "Driver":
            DriverDashboard(self, self.db_conn, self.db_cursor, username, display_name)
        else:
            UserDashboard(self, self.db_conn, self.db_cursor, username, display_name)

    def _validate_nepal_phone(self):
        def _check(proposed):
            if proposed == "":
                return True
            if not proposed.isdigit() or len(proposed) > 10:
                return False
            if len(proposed) >= 1 and proposed[0] != "9":
                return False
            if len(proposed) >= 2 and proposed[1] not in ("7", "8"):
                return False
            return True
        return self.register(_check)

    def _attach_auto_dob_format(self, entry):
        state = {"formatting": False}

        def _on_key_release(_event):
            if state["formatting"]:
                return
            current = entry.get()
            if current == "xxxx/xx/xx":
                return
            digits = "".join(ch for ch in current if ch.isdigit())[:8]
            if len(digits) <= 4:
                formatted = digits
            elif len(digits) <= 6:
                formatted = f"{digits[:4]}/{digits[4:]}"
            else:
                formatted = f"{digits[:4]}/{digits[4:6]}/{digits[6:]}"

            if current != formatted:
                state["formatting"] = True
                entry.delete(0, tk.END)
                entry.insert(0, formatted)
                entry.config(fg=INK)
                state["formatting"] = False

        entry.bind("<KeyRelease>", _on_key_release)

    def open_register_window(self):
        if self.db_cursor is None or self.db_conn is None:
            messagebox.showerror("Database Offline", "Cannot register because MySQL is not connected.")
            return

        reg_win = tk.Toplevel(self)
        reg_win.title("Everest Cab - Create Account")
        reg_win.geometry("620x520")
        reg_win.resizable(False, False)
        reg_win.configure(bg=RIGHT_BG)

        tk.Label(reg_win, text="JOIN EVEREST CAB", bg=RIGHT_BG, fg=CRIMSON,
                 font=(FONT, 9, "bold")).pack(pady=(20, 2))
        tk.Label(reg_win, text="Create Your Account", bg=RIGHT_BG, fg=INK,
                 font=(FONT, 20, "bold")).pack(pady=(0, 16))

        grid = tk.Frame(reg_win, bg=RIGHT_BG)
        grid.pack(fill="x", padx=36)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        def add_grid_field(row, col, label_text, placeholder="", is_password=False, suffix="", vcmd=None, colspan=1):
            cell = tk.Frame(grid, bg=RIGHT_BG)
            cell.grid(row=row, column=col, columnspan=colspan, sticky="ew", padx=8, pady=6)

            tk.Label(cell, text=label_text, bg=RIGHT_BG, fg=INK,
                     font=(FONT, 9, "bold"), anchor="w").pack(fill="x", pady=(0, 3))

            box = tk.Frame(cell, bg=RIGHT_BG, highlightbackground="#C7CDD6", highlightthickness=1.2)
            box.pack(fill="x")

            entry_kw = {
                "font": (FONT, 10),
                "bd": 0,
                "relief": "flat",
                "show": "*" if is_password else "",
                "fg": INK,
                "bg": RIGHT_BG,
            }
            if vcmd is not None:
                entry_kw["validate"] = "key"
                entry_kw["validatecommand"] = (vcmd, "%P")

            entry = tk.Entry(box, **entry_kw)
            entry.pack(side="left", fill="x", expand=True, padx=10, ipady=7)

            if suffix:
                tk.Label(
                    box, text=suffix, bg="#F3F4F6", fg=MUTED,
                    font=(FONT, 9, "bold"), padx=10
                ).pack(side="right", fill="y")

            if placeholder:
                entry.insert(0, placeholder)
                entry.config(fg=PLACEHOLDER)

                def on_focus_in(event, e=entry, ph=placeholder):
                    if e.get() == ph:
                        e.delete(0, tk.END)
                        e.config(fg=INK)

                def on_focus_out(event, e=entry, ph=placeholder):
                    if not e.get().strip():
                        e.insert(0, ph)
                        e.config(fg=PLACEHOLDER)

                entry.bind("<FocusIn>", on_focus_in)
                entry.bind("<FocusOut>", on_focus_out)
            return entry

        phone_vcmd = self._validate_nepal_phone()

        reg_user_entry = add_grid_field(0, 0, "Username")
        reg_pass_entry = add_grid_field(0, 1, "Password", is_password=True)
        reg_name_entry = add_grid_field(1, 0, "Full Name")
        reg_phone_entry = add_grid_field(1, 1, "Phone", vcmd=phone_vcmd)
        reg_email_entry = add_grid_field(2, 0, "Email", placeholder="yourname", suffix="@gmail.com")
        reg_dob_entry = add_grid_field(2, 1, "Date of Birth", placeholder="xxxx/xx/xx")
        self._attach_auto_dob_format(reg_dob_entry)
        reg_address_entry = add_grid_field(3, 0, "Address", colspan=2)

        role_row = tk.Frame(reg_win, bg=RIGHT_BG)
        role_row.pack(fill="x", padx=44, pady=(10, 14))
        tk.Label(role_row, text="Account Type:", bg=RIGHT_BG, fg=INK,
                 font=(FONT, 9, "bold")).pack(side="left", padx=(0, 16))

        role_var = tk.StringVar(value="User")
        for role_option in ("User", "Driver"):
            tk.Radiobutton(
                role_row, text=role_option, variable=role_var, value=role_option,
                font=(FONT, 10, "bold"), bg=RIGHT_BG, fg=INK,
                activebackground=RIGHT_BG, selectcolor=TAXI_YELLOW, cursor="hand2"
            ).pack(side="left", padx=(0, 20))

        def submit_register():
            new_user = reg_user_entry.get().strip()
            new_pass = reg_pass_entry.get()
            full_name = reg_name_entry.get().strip()

            raw_email = reg_email_entry.get().strip()
            if raw_email == "yourname":
                raw_email = ""
            email = f"{raw_email}@gmail.com" if (raw_email and "@" not in raw_email) else raw_email

            phone = reg_phone_entry.get().strip()
            address = reg_address_entry.get().strip()
            dob_text = reg_dob_entry.get().strip()
            if dob_text == "xxxx/xx/xx":
                dob_text = ""

            chosen_role = role_var.get()

            if not all([new_user, new_pass, full_name, email, phone, address, dob_text]):
                messagebox.showwarning("Missing Info", "Please fill in all fields.", parent=reg_win)
                return

            if not re.match(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", email):
                messagebox.showerror("Invalid Email", "Please enter a valid email.", parent=reg_win)
                return

            if not re.match(r"^(97|98)\d{8}$", phone):
                messagebox.showerror("Invalid Phone", "Phone number must be 10 digits starting with 97 or 98.", parent=reg_win)
                return

            try:
                birth_date = datetime.strptime(dob_text, "%Y/%m/%d").date()
            except ValueError:
                messagebox.showerror("Invalid Date", "Enter a valid date in xxxx/xx/xx format.", parent=reg_win)
                return

            today = date.today()
            if birth_date > today:
                messagebox.showerror("Invalid Date", "Date of Birth cannot be in the future.", parent=reg_win)
                return

            if calculate_age(birth_date, today) < 18:
                messagebox.showerror("Age Requirement", "You must be 18 or older to register.", parent=reg_win)
                return

            if new_user in ("admin", "user", "driver"):
                messagebox.showerror("Exists", "That username is already taken.", parent=reg_win)
                return

            def save_account_to_db(doc_info=""):
                try:
                    init_doc_status = "Pending Review" if chosen_role == "Driver" else "Not Required"
                    self.db_cursor.execute(
                        """
                        INSERT INTO users (username, password, full_name, email, phone, address, dob, role, document_info, doc_status)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (new_user, new_pass, full_name, email, phone, address, birth_date.isoformat(), chosen_role, doc_info, init_doc_status)
                    )
                    self.db_conn.commit()
                    messagebox.showinfo(
                        "Registered",
                        f"Account created as {chosen_role} ({email})! You can log in now.",
                        parent=reg_win
                    )
                    reg_win.destroy()
                except Error as err:
                    if err.errno == 1062:
                        messagebox.showerror("Exists", "That username is already taken.", parent=reg_win)
                    else:
                        messagebox.showerror("Database Error", f"Could not register: {err}", parent=reg_win)

            if chosen_role == "Driver":
                self._open_add_file_popup(reg_win, lambda attached: save_account_to_db(attached))
            else:
                save_account_to_db("")

        RoundedButton(
            reg_win, text="Create Account", command=submit_register,
            width=532, height=44, radius=8, bg=CRIMSON, hover=CRIMSON_HOVER, parent_bg=RIGHT_BG
        ).pack(pady=(2, 0))

    def perform_login(self, identifier, password):
        identifier = identifier.strip()
        if not identifier or not password:
            self.error_lbl.config(text="Please enter both your username and password.")
            return

        self.error_lbl.config(text="")
        self._open_login_otp_popup(lambda: self._complete_login_after_otp(identifier, password))

    def _complete_login_after_otp(self, identifier, password):

        if identifier == "admin" and password == "admin":
            self.route_to_dashboard("admin", "System Admin", "Admin")
            return
        if identifier == "user" and password == "user":
            self.route_to_dashboard("user", "Demo Customer", "User")
            return
        if identifier == "driver" and password == "driver":
            self.route_to_dashboard("driver", "Demo Driver", "Driver")
            return

        if self.db_cursor is None:
            self.error_lbl.config(text="Database is not connected.")
            messagebox.showerror("Database Offline", "MySQL is not connected.")
            return

        try:
            self.db_cursor.execute(
                """
                SELECT username, full_name, role
                FROM users
                WHERE (username = %s OR email = %s OR phone = %s) AND password = %s
                """,
                (identifier, identifier, identifier, password)
            )
            row = self.db_cursor.fetchone()
            if row:
                username = row[0]
                display_name = row[1].strip() if row[1] else username
                role = row[2]
                self.route_to_dashboard(username, display_name, role)
            else:
                self.error_lbl.config(text="Incorrect credentials.")
        except Error as err:
            messagebox.showerror("Database Error", f"Query failed: {err}")

    def login(self):
        self.focus()
        self.update_idletasks()
        self.perform_login(self.user_input.get(), self.pwd_input.get())

    def _open_login_otp_popup(self, on_verified):
        otp_win = tk.Toplevel(self)
        otp_win.title("OTP")
        otp_win.geometry("320x145")
        otp_win.resizable(False, False)
        otp_win.configure(bg=RIGHT_BG)
        otp_win.transient(self)
        otp_win.grab_set()

        tk.Label(otp_win, text="Enter OTP here", bg=RIGHT_BG, fg=INK, font=(FONT, 12, "bold")).pack(pady=(26, 18))

        def finish_otp():
            otp_win.destroy()
            on_verified()

        RoundedButton(otp_win, text="Done", command=finish_otp, width=120, height=34, radius=8, parent_bg=RIGHT_BG, font_size=9).pack()

    def _open_add_file_popup(self, parent_win, on_done):
        file_win = tk.Toplevel(parent_win)
        file_win.title("Files")
        file_win.geometry("320x145")
        file_win.resizable(False, False)
        file_win.configure(bg=RIGHT_BG)
        file_win.transient(parent_win)
        file_win.grab_set()

        tk.Label(file_win, text="Add files here", bg=RIGHT_BG, fg=INK, font=(FONT, 12, "bold")).pack(pady=(26, 18))

        def finish_files():
            file_win.destroy()
            on_done("Dummy File Popup")

        RoundedButton(file_win, text="Done", command=finish_files, width=120, height=34, radius=8, parent_bg=RIGHT_BG, font_size=9).pack()
    def close_db(self):
        if self.db_cursor is not None:
            self.db_cursor.close()
        if self.db_conn is not None:
            self.db_conn.close()
