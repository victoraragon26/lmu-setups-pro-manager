import tkinter as tk
import customtkinter as ctk


# --- SISTEMA DE DISEÑO (DARK MOTORSPORT TELEMETRY) ---
BG_APP = "#0f1117"
BG_SURFACE = "#161a23"
BG_SURFACE_ALT = "#1d222e"
BG_INPUT = "#11141b"
BORDER_SUBTLE = "#262d3d"
BORDER_ACCENT = "#334155"

TEXT_PRIMARY = "#f1f5f9"
TEXT_SECONDARY = "#94a3b8"
TEXT_MUTED = "#64748b"

ACCENT_PRIMARY = "#2563eb"
ACCENT_PRIMARY_HOVER = "#1d4ed8"
ACCENT_RACING = "#e11d48"
ACCENT_RACING_HOVER = "#be123c"
ACCENT_SUCCESS = "#10b981"
ACCENT_SUCCESS_HOVER = "#059669"
ACCENT_WARNING = "#f59e0b"
ACCENT_DANGER = "#ef4444"
ACCENT_DANGER_HOVER = "#dc2626"
ACCENT_INFO = "#38bdf8"

BTN_NEUTRAL = "#283042"
BTN_NEUTRAL_HOVER = "#364158"

FONT_FAMILY = "Segoe UI"
FONT_MONO = "Consolas"


def ui_font(size=12, weight="normal", slant="roman", mono=False):
    family = FONT_MONO if mono else FONT_FAMILY
    if slant != "roman":
        return (family, size, weight, slant) if weight != "normal" else (family, size, slant)
    return (family, size, weight) if weight != "normal" else (family, size)


class SmoothScrollableFrame(ctk.CTkScrollableFrame):
    """CTkScrollableFrame con desplazamiento fluido en Windows y sin colisionar con spinboxes."""

    def __init__(self, master, scroll_speed=4, **kwargs):
        super().__init__(master, **kwargs)
        self._scroll_speed = scroll_speed
        self.after(50, self._bind_smooth_scroll)

    def _bind_smooth_scroll(self):
        if not self.winfo_exists():
            return
        self._parent_canvas.bind("<MouseWheel>", self._on_smooth_mousewheel, add="+")
        self.bind("<MouseWheel>", self._on_smooth_mousewheel, add="+")

    def _on_smooth_mousewheel(self, event):
        widget = event.widget
        # No robar el scroll si el cursor está sobre un CTkSpinbox o Textbox interno
        parent = widget
        while parent is not None:
            if isinstance(parent, CTkSpinbox):
                return
            if parent is self:
                break
            parent = getattr(parent, "master", None)
        units = -1 if event.delta > 0 else 1
        self._parent_canvas.yview_scroll(units * self._scroll_speed, "units")
        return "break"

    def scroll_to_top(self):
        try:
            self._parent_canvas.yview_moveto(0.0)
        except Exception:
            pass


class ToolTip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tw = None
        self.widget.bind("<Enter>", self.enter, add="+")
        self.widget.bind("<Leave>", self.leave, add="+")
        self.widget.bind("<Destroy>", self.leave, add="+")

    def enter(self, event=None):
        if self.tw or not self.widget.winfo_exists():
            return
        x = self.widget.winfo_rootx() + 28
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        self.tw = tk.Toplevel(self.widget)
        self.tw.wm_overrideredirect(True)
        self.tw.attributes("-topmost", True)
        frame = tk.Frame(self.tw, background="#0b0e14", highlightbackground=BORDER_ACCENT, highlightthickness=1)
        frame.pack()
        label = tk.Label(
            frame,
            text=self.text,
            justify="left",
            background="#0b0e14",
            foreground=TEXT_PRIMARY,
            font=(FONT_FAMILY, 10),
            padx=10,
            pady=6,
            wraplength=340
        )
        label.pack()
        self.tw.update_idletasks()
        sw = self.tw.winfo_screenwidth()
        sh = self.tw.winfo_screenheight()
        tw_w = self.tw.winfo_width()
        tw_h = self.tw.winfo_height()
        if x + tw_w > sw - 12:
            x = max(12, sw - tw_w - 12)
        if y + tw_h > sh - 12:
            y = max(12, self.widget.winfo_rooty() - tw_h - 6)
        self.tw.wm_geometry(f"+{x}+{y}")

    def leave(self, event=None):
        if self.tw:
            try:
                self.tw.destroy()
            except Exception:
                pass
            self.tw = None


class ModernDialog(ctk.CTkToplevel):
    def __init__(self, parent, title, message, is_warning=False):
        super().__init__(parent)
        self.title("Aviso del Sistema")
        self.geometry("480x250")
        self.resizable(False, False)
        self.configure(fg_color=BG_APP)
        self.attributes("-topmost", True)
        self.result = False

        if parent:
            parent.update_idletasks()
            x = parent.winfo_x() + (parent.winfo_width() - 480) // 2
            y = parent.winfo_y() + (parent.winfo_height() - 250) // 2
            self.geometry(f"+{x}+{y}")

        color = ACCENT_DANGER if is_warning else ACCENT_PRIMARY
        hover = ACCENT_DANGER_HOVER if is_warning else ACCENT_PRIMARY_HOVER

        card = ctk.CTkFrame(self, fg_color=BG_SURFACE, corner_radius=12, border_width=1, border_color=BORDER_SUBTLE)
        card.pack(fill="both", expand=True, padx=14, pady=14)

        accent_bar = ctk.CTkFrame(card, fg_color=color, height=4, corner_radius=2)
        accent_bar.pack(fill="x", padx=16, pady=(14, 10))

        self.lbl_title = ctk.CTkLabel(
            card,
            text=title,
            font=ui_font(16, "bold"),
            text_color=TEXT_PRIMARY
        )
        self.lbl_title.pack(padx=20, pady=(2, 6))

        mensaje_corto = message.split("\n\n")[0] if "no encontrada" in title.lower() else message
        self.lbl_msg = ctk.CTkLabel(
            card,
            text=mensaje_corto,
            font=ui_font(13),
            text_color=TEXT_SECONDARY,
            wraplength=410,
            justify="center"
        )
        self.lbl_msg.pack(pady=(4, 12), padx=20, expand=True)

        self.frame_btns = ctk.CTkFrame(card, fg_color="transparent")
        self.frame_btns.pack(pady=(0, 16))

        if "no encontrada" in title.lower() or "información" in title.lower():
            self.btn_ok = ctk.CTkButton(
                self.frame_btns,
                text="Entendido",
                command=self.on_yes,
                width=130,
                height=34,
                corner_radius=8,
                fg_color=color,
                hover_color=hover,
                font=ui_font(13, "bold")
            )
            self.btn_ok.pack(side="top")
        else:
            self.btn_no = ctk.CTkButton(
                self.frame_btns,
                text="Cancelar",
                command=self.on_no,
                width=120,
                height=34,
                corner_radius=8,
                fg_color=BTN_NEUTRAL,
                hover_color=BTN_NEUTRAL_HOVER,
                text_color=TEXT_PRIMARY,
                font=ui_font(13, "bold")
            )
            self.btn_no.pack(side="left", padx=8)
            self.btn_yes = ctk.CTkButton(
                self.frame_btns,
                text="Confirmar",
                command=self.on_yes,
                width=120,
                height=34,
                corner_radius=8,
                fg_color=color,
                hover_color=hover,
                font=ui_font(13, "bold")
            )
            self.btn_yes.pack(side="left", padx=8)

        self.bind("<Escape>", lambda e: self.on_close())
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def on_yes(self):
        self.result = True
        self.destroy()

    def on_no(self):
        self.result = False
        self.destroy()

    def on_close(self):
        self.result = False
        self.destroy()

    def get_input(self):
        self.lift()
        self.focus_force()
        self.grab_set()
        self.wait_window()
        return self.result


class CTkSpinbox(ctk.CTkFrame):
    def __init__(self, master, width=100, height=30, step_size=1, min_val=0, max_val=9999, default=0, decimals=0, **kwargs):
        super().__init__(master, width=width, height=height, fg_color="transparent", **kwargs)
        self.step_size = step_size
        self.min_val = min_val
        self.max_val = max_val
        self.decimals = decimals

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)

        entry_width = max(36, width - 24)
        self.entry = ctk.CTkEntry(
            self,
            width=entry_width,
            height=height,
            fg_color=BG_INPUT,
            border_color=BORDER_ACCENT,
            border_width=1,
            corner_radius=6,
            font=ui_font(12, mono=True),
            text_color=TEXT_PRIMARY
        )
        self.entry.grid(row=0, column=0, rowspan=2, padx=(0, 3), sticky="nsew")

        btn_h = max(13, (height // 2) - 1)
        self.btn_up = ctk.CTkButton(
            self, text="+", width=20, height=btn_h, font=ui_font(10, "bold"),
            fg_color=BTN_NEUTRAL, hover_color=BTN_NEUTRAL_HOVER, text_color=TEXT_PRIMARY,
            corner_radius=4, command=self.sumar
        )
        self.btn_up.grid(row=0, column=1, pady=(0, 1))

        self.btn_down = ctk.CTkButton(
            self, text="-", width=20, height=btn_h, font=ui_font(10, "bold"),
            fg_color=BTN_NEUTRAL, hover_color=BTN_NEUTRAL_HOVER, text_color=TEXT_PRIMARY,
            corner_radius=4, command=self.restar
        )
        self.btn_down.grid(row=1, column=1, pady=(1, 0))

        self.entry.bind("<MouseWheel>", self._on_mousewheel)
        self.set(default)

    def _on_mousewheel(self, event):
        if str(self.entry.cget("state")) == "disabled":
            return "break"
        if event.delta > 0:
            self.sumar()
        else:
            self.restar()
        return "break"

    def _leer_num(self):
        try:
            txt = self.entry.get().strip().replace(",", ".")
            return float(txt) if txt else 0.0
        except ValueError:
            return float(self.min_val)

    def sumar(self):
        val = min(self.max_val, self._leer_num() + self.step_size)
        self.set(val)

    def restar(self):
        val = max(self.min_val, self._leer_num() - self.step_size)
        self.set(val)

    def set(self, value):
        estado_previo = self.entry.cget("state")
        if estado_previo == "disabled":
            self.entry.configure(state="normal")
        self.entry.delete(0, "end")
        if self.decimals > 0:
            self.entry.insert(0, f"{float(value):.{self.decimals}f}")
        else:
            self.entry.insert(0, str(int(round(value))))
        if estado_previo == "disabled":
            self.entry.configure(state="disabled")

    def get(self):
        return self.entry.get()

    def configure(self, **kwargs):
        if "state" in kwargs:
            st = kwargs.pop("state")
            self.entry.configure(state=st)
            self.btn_up.configure(state=st)
            self.btn_down.configure(state=st)
        if kwargs:
            super().configure(**kwargs)
