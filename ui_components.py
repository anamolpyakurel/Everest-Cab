from datetime import date
import tkinter as tk
from tkinter import ttk

# ───────────── Palette ─────────────
LEFT_BG       = "#F7F3EA"
LEFT_EDGE_RED = "#B91C2E"
RIGHT_BG      = "#FFFFFF"
APP_BG        = "#F3F4F6"
SIDEBAR_BG    = "#111827"
SIDEBAR_HOVER = "#1F2937"
CRIMSON       = "#C8192E"
CRIMSON_HOVER = "#A81224"
INK           = "#111827"
MUTED         = "#6B7280"
PLACEHOLDER   = "#9CA3AF"
BORDER_GREY   = "#E5E7EB"
BORDER_FOCUS  = "#C8192E"
TAXI_YELLOW   = "#FACC15"
MTN_LIGHT     = "#BFD3E6"
MTN_MID       = "#94B3D1"
MTN_DARK      = "#6D92B8"
SNOW_WHITE    = "#F8FAFC"
FONT          = "Segoe UI"


def rounded_rect(canvas, x1, y1, x2, y2, r, **kw):
    r = min(r, abs(x2 - x1) / 2, abs(y2 - y1) / 2)
    pts = [
        x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
        x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
        x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
    ]
    return canvas.create_polygon(pts, smooth=True, **kw)


def calculate_age(birth_date, today=None):
    if today is None:
        today = date.today()
    return today.year - birth_date.year - (
        (today.month, today.day) < (birth_date.month, birth_date.day)
    )


def apply_modern_treeview_style(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(
        "Everest.Treeview",
        background=RIGHT_BG,
        foreground=INK,
        fieldbackground=RIGHT_BG,
        rowheight=34,
        borderwidth=0,
        font=(FONT, 9),
    )
    style.configure(
        "Everest.Treeview.Heading",
        background="#F9FAFB",
        foreground=MUTED,
        relief="flat",
        borderwidth=0,
        padding=(8, 8),
        font=(FONT, 9, "bold"),
    )
    style.map(
        "Everest.Treeview",
        background=[("selected", "#FEE2E2")],
        foreground=[("selected", CRIMSON)],
    )
    style.map("Everest.Treeview.Heading", background=[("active", "#F3F4F6")])


class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command, width=340, height=44, radius=8,
                 bg=CRIMSON, hover=CRIMSON_HOVER, fg="#FFFFFF", parent_bg=RIGHT_BG,
                 font_size=10):
        super().__init__(parent, width=width, height=height,
                         bg=parent_bg, highlightthickness=0, cursor="hand2")
        self.command = command
        self.bg = bg
        self.hover = hover
        self.shape = rounded_rect(self, 1, 1, width - 1, height - 1, radius,
                                  fill=bg, outline=bg)
        self.label = self.create_text(width / 2, height / 2, text=text, fill=fg,
                                      font=(FONT, font_size, "bold"))
        for tag in (self.shape, self.label):
            self.tag_bind(tag, "<Enter>", self._on_enter)
            self.tag_bind(tag, "<Leave>", self._on_leave)
            self.tag_bind(tag, "<Button-1>", self._on_click)

    def _on_enter(self, _):
        self.itemconfig(self.shape, fill=self.hover, outline=self.hover)

    def _on_leave(self, _):
        self.itemconfig(self.shape, fill=self.bg, outline=self.bg)

    def _on_click(self, _):
        if self.command:
            self.command()


class OutlinedIconInput(tk.Canvas):
    """Rounded outlined input box with left icon, placeholder, and optional eye toggle."""
    def __init__(self, parent, placeholder, kind="user", is_password=False,
                 width=340, height=44, radius=8, bg=RIGHT_BG):
        super().__init__(parent, width=width, height=height,
                         bg=bg, highlightthickness=0)
        self.width = width
        self.height = height
        self.placeholder = placeholder
        self.kind = kind
        self.is_password = is_password
        self.hidden = is_password
        self.has_value = False

        self.box = rounded_rect(self, 1, 1, width - 1, height - 1, radius,
                                fill=bg, outline="#C7CDD6", width=1.4)

        self._draw_left_icon()

        text_x = 38 if kind != "none" else 14
        text_w = width - (74 if is_password else (50 if kind != "none" else 28))
        self.entry = tk.Entry(
            self,
            bd=0,
            relief="flat",
            bg=bg,
            fg=PLACEHOLDER,
            insertbackground=CRIMSON,
            font=(FONT, 10),
            show=""
        )
        self.entry.place(x=text_x, y=10, width=text_w, height=height - 20)
        self._set_placeholder()

        self.entry.bind("<FocusIn>", self._on_focus_in)
        self.entry.bind("<FocusOut>", self._on_focus_out)
        self.entry.bind("<KeyRelease>", self._on_key_release)

        if is_password:
            self.eye_items = []
            self._draw_eye_icon()
            for item in self.eye_items:
                self.tag_bind(item, "<Button-1>", self._toggle_password)
                self.tag_bind(item, "<Enter>", lambda e: self.config(cursor="hand2"))
                self.tag_bind(item, "<Leave>", lambda e: self.config(cursor=""))

    def _draw_left_icon(self):
        if self.kind == "none":
            return
        cy = self.height / 2
        if self.kind == "user":
            self.create_rectangle(14, cy - 8, 26, cy + 8, outline=MUTED, width=1.4, fill="")
            self.create_oval(17.5, cy - 4.5, 22.5, cy + 0.5, outline=MUTED, width=1.2, fill="")
            self.create_arc(16, cy + 1, 24, cy + 8, start=0, extent=180,
                            style="arc", outline=MUTED, width=1.2)
        elif self.kind == "pin":
            self.create_oval(15, cy - 7, 25, cy + 3, outline=CRIMSON, width=1.5)
            self.create_line(20, cy + 3, 20, cy + 8, fill=CRIMSON, width=1.5)
        else:
            self.create_rectangle(14, cy - 1, 26, cy + 8, outline=MUTED, width=1.4, fill="")
            self.create_arc(16.5, cy - 8, 23.5, cy - 1, start=0, extent=180,
                            style="arc", outline=MUTED, width=1.4)
            self.create_oval(19, cy + 2.5, 21, cy + 4.5, fill=MUTED, outline="")

    def _draw_eye_icon(self):
        for item in self.eye_items:
            self.delete(item)
        self.eye_items.clear()

        cx = self.width - 22
        cy = self.height / 2
        eye_arc_1 = self.create_arc(cx - 8, cy - 5, cx + 8, cy + 5, start=0, extent=180,
                                    style="arc", outline=MUTED, width=1.3)
        eye_arc_2 = self.create_arc(cx - 8, cy - 5, cx + 8, cy + 5, start=180, extent=180,
                                    style="arc", outline=MUTED, width=1.3)
        pupil = self.create_oval(cx - 2.2, cy - 2.2, cx + 2.2, cy + 2.2,
                                 outline=MUTED, fill=MUTED)
        self.eye_items.extend([eye_arc_1, eye_arc_2, pupil])

        if self.hidden:
            slash = self.create_line(cx - 8, cy + 6, cx + 8, cy - 6, fill=MUTED, width=1.3)
            self.eye_items.append(slash)

    def _toggle_password(self, _=None):
        self.hidden = not self.hidden
        if self.has_value:
            self.entry.config(show="*" if self.hidden else "")
        self._draw_eye_icon()

    def _set_placeholder(self):
        self.has_value = False
        self.entry.config(show="", fg=PLACEHOLDER)
        self.entry.delete(0, tk.END)
        self.entry.insert(0, self.placeholder)

    def _on_focus_in(self, _):
        self.itemconfig(self.box, outline=BORDER_FOCUS)
        if not self.has_value:
            self.entry.delete(0, tk.END)
            self.entry.config(fg=INK, show="*" if self.hidden else "")

    def _on_focus_out(self, _):
        self.itemconfig(self.box, outline="#C7CDD6")
        if not self.entry.get().strip():
            self._set_placeholder()
        else:
            self.has_value = True

    def _on_key_release(self, _):
        current = self.entry.get()
        if current and current != self.placeholder:
            self.has_value = True
            self.entry.config(fg=INK, show="*" if self.hidden else "")
        elif not current.strip():
            self.has_value = False

    def get(self):
        val = self.entry.get().strip()
        if not val or val == self.placeholder:
            return ""
        return val

    def set_value(self, value):
        self.entry.delete(0, tk.END)
        if value:
            self.has_value = True
            self.entry.config(fg=INK, show="*" if self.hidden else "")
            self.entry.insert(0, str(value))
        else:
            self._set_placeholder()

    def clear(self):
        self._set_placeholder()


class StatCard(tk.Frame):
    """Clean KPI summary card for dashboards."""
    def __init__(self, parent, title, value="0", accent=CRIMSON):
        super().__init__(
            parent, bg=RIGHT_BG, padx=14, pady=10,
            highlightbackground=BORDER_GREY, highlightthickness=1
        )
        bar = tk.Frame(self, bg=accent, width=4)
        bar.pack(side="left", fill="y", padx=(0, 10))

        text_box = tk.Frame(self, bg=RIGHT_BG)
        text_box.pack(side="left", fill="both", expand=True)

        tk.Label(text_box, text=title.upper(), bg=RIGHT_BG, fg=MUTED,
                 font=(FONT, 8, "bold"), anchor="w").pack(fill="x")
        self.val_lbl = tk.Label(text_box, text=value, bg=RIGHT_BG, fg=INK,
                                font=(FONT, 14, "bold"), anchor="w")
        self.val_lbl.pack(fill="x", pady=(2, 0))

    def set_value(self, value):
        self.val_lbl.config(text=str(value))


class DashboardShell(tk.Toplevel):
    """Modern sidebar + header layout with multi-tab switching for Admin, User, and Driver."""
    def __init__(self, master, window_title, portal_label, user_badge, tabs, on_logout):
        super().__init__(master)
        self.title(window_title)
        self.geometry("1180x720")
        self.minsize(1040, 640)
        self.configure(bg=APP_BG)
        self.on_logout = on_logout
        self.protocol("WM_DELETE_WINDOW", on_logout)

        apply_modern_treeview_style(self)

        # ── Left Sidebar ──
        sidebar = tk.Frame(self, bg=SIDEBAR_BG, width=228)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        brand = tk.Frame(sidebar, bg=SIDEBAR_BG, pady=22, padx=20)
        brand.pack(fill="x")
        tk.Label(brand, text="EVEREST CAB", bg=SIDEBAR_BG, fg="#FFFFFF",
                 font=(FONT, 14, "bold"), anchor="w").pack(fill="x")
        tk.Label(brand, text=portal_label, bg=SIDEBAR_BG, fg=TAXI_YELLOW,
                 font=(FONT, 9, "bold"), anchor="w").pack(fill="x", pady=(2, 0))

        tk.Frame(sidebar, bg="#1F2937", height=1).pack(fill="x", padx=16, pady=(0, 14))

        self._nav_buttons = {}
        self._tab_frames = {}

        # Bottom Profile + Logout in Sidebar
        bottom_box = tk.Frame(sidebar, bg=SIDEBAR_BG, padx=16, pady=18)
        bottom_box.pack(side="bottom", fill="x")
        self.badge_lbl = tk.Label(
            bottom_box, text=user_badge, bg="#1F2937", fg="#F9FAFB",
            font=(FONT, 9, "bold"), pady=8, padx=10
        )
        self.badge_lbl.pack(fill="x", pady=(0, 10))
        RoundedButton(
            bottom_box, "Sign Out", on_logout,
            width=196, height=36, radius=8, bg=CRIMSON, hover=CRIMSON_HOVER,
            parent_bg=SIDEBAR_BG, font_size=9
        ).pack()

        # ── Right Main Workspace ──
        workspace = tk.Frame(self, bg=APP_BG)
        workspace.pack(side="right", fill="both", expand=True)

        topbar = tk.Frame(workspace, bg=RIGHT_BG, height=62,
                          highlightbackground=BORDER_GREY, highlightthickness=1)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)

        self.header_title = tk.Label(
            topbar, text=f"{portal_label}", bg=RIGHT_BG, fg=INK,
            font=(FONT, 14, "bold")
        )
        self.header_title.pack(side="left", padx=24)

        self.content = tk.Frame(workspace, bg=APP_BG)
        self.content.pack(fill="both", expand=True, padx=20, pady=16)

        # Register tabs (list of (tab_key, label, frame_builder_callable))
        first_key = None
        for idx, (key, label, builder) in enumerate(tabs):
            if idx == 0:
                first_key = key

            btn = tk.Label(
                sidebar, text=f"  {label}", bg=SIDEBAR_BG, fg="#D1D5DB",
                font=(FONT, 10, "normal"), anchor="w", padx=18, pady=11, cursor="hand2"
            )
            btn.pack(fill="x", padx=12, pady=3)
            btn.bind("<Button-1>", lambda e, k=key: self.select_tab(k))
            self._nav_buttons[key] = (btn, label)

            frame = builder(self.content)
            self._tab_frames[key] = frame

        if first_key is not None:
            self.select_tab(first_key)

    def select_tab(self, key):
        for k, frame in self._tab_frames.items():
            frame.pack_forget()
        if key in self._tab_frames:
            frame = self._tab_frames[key]
            frame.pack(fill="both", expand=True)
            if hasattr(frame, "on_tab_shown"):
                frame.on_tab_shown()

        for k, (btn, label) in self._nav_buttons.items():
            is_active = (k == key)
            btn.config(
                bg=CRIMSON if is_active else SIDEBAR_BG,
                fg="#FFFFFF" if is_active else "#D1D5DB",
                font=(FONT, 10, "bold" if is_active else "normal"),
            )
            btn.unbind("<Enter>")
            btn.unbind("<Leave>")
            if not is_active:
                btn.bind("<Enter>", lambda e, w=btn: w.config(bg=SIDEBAR_HOVER, fg="#FFFFFF"))
                btn.bind("<Leave>", lambda e, w=btn: w.config(bg=SIDEBAR_BG, fg="#D1D5DB"))

    def set_user_badge(self, text):
        self.badge_lbl.config(text=text)
