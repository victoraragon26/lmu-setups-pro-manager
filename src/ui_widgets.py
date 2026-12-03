import tkinter as tk
import customtkinter as ctk


class ToolTip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tw = None
        self.widget.bind("<Enter>", self.enter)
        self.widget.bind("<Leave>", self.leave)

    def enter(self, event=None):
        x = self.widget.winfo_rootx() + 35
        y = self.widget.winfo_rooty() + 20
        self.tw = tk.Toplevel(self.widget)
        self.tw.wm_overrideredirect(True)
        self.tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(
            self.tw,
            text=self.text,
            justify="left",
            background="#1a1a1a",
            foreground="#4fc3f7",
            relief="solid",
            borderwidth=1,
            font=("Arial", 12, "bold"),
            padx=10,
            pady=5
        )
        label.pack()

    def leave(self, event=None):
        if self.tw:
            self.tw.destroy()
            self.tw = None


class ModernDialog(ctk.CTkToplevel):
    def __init__(self, parent, title, message, is_warning=False):
        super().__init__(parent)
        self.title("Aviso del Sistema")
        self.geometry("480x260")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.result = False
        if parent:
            parent.update_idletasks()
            x = parent.winfo_x() + (parent.winfo_width() - 480) // 2
            y = parent.winfo_y() + (parent.winfo_height() - 260) // 2
            self.geometry(f"+{x}+{y}")
        color = "#d9534f" if is_warning else "#3498db"
        hover = "#c9302c" if is_warning else "#2980b9"
        self.frame_top = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_top.pack(pady=(20, 10), fill="x", padx=20)
        self.lbl_title = ctk.CTkLabel(self.frame_top, text=title, font=("Arial", 18, "bold"), text_color=color)
        self.lbl_title.pack()
        mensaje_corto = message.split("\n\n")[0] if "no encontrada" in title.lower() else message
        self.lbl_msg = ctk.CTkLabel(self, text=mensaje_corto, font=("Arial", 14), wraplength=420, justify="center")
        self.lbl_msg.pack(pady=10, padx=20, expand=True)
        self.frame_btns = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_btns.pack(pady=(10, 20))
        if "no encontrada" in title.lower() or "información" in title.lower():
            self.btn_ok = ctk.CTkButton(
                self.frame_btns,
                text="Entendido",
                command=self.on_yes,
                width=120,
                height=35,
                fg_color=color,
                hover_color=hover,
                font=("Arial", 13, "bold")
            )
            self.btn_ok.pack(side="top", pady=10)
        else:
            self.btn_yes = ctk.CTkButton(
                self.frame_btns,
                text="Sí",
                command=self.on_yes,
                width=120,
                height=35,
                fg_color=color,
                hover_color=hover,
                font=("Arial", 13, "bold")
            )
            self.btn_yes.pack(side="left", padx=15)
            self.btn_no = ctk.CTkButton(
                self.frame_btns,
                text="No",
                command=self.on_no,
                width=120,
                height=35,
                fg_color="#4a4a4a",
                hover_color="#333333",
                font=("Arial", 13, "bold")
            )
            self.btn_no.pack(side="right", padx=15)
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
        self.grab_set()
        self.wait_window()
        return self.result


class CTkSpinbox(ctk.CTkFrame):
    def __init__(self, master, width=100, height=28, step_size=1, min_val=0, max_val=9999, default=0, decimals=0, **kwargs):
        super().__init__(master, width=width, height=height, fg_color="transparent", **kwargs)
        self.step_size = step_size
        self.min_val = min_val
        self.max_val = max_val
        self.decimals = decimals

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)

        entry_width = max(36, width - 24)
        self.entry = ctk.CTkEntry(self, width=entry_width, height=height)
        self.entry.grid(row=0, column=0, rowspan=2, padx=(0, 2), sticky="nsew")

        btn_h = max(12, (height // 2) - 1)
        self.btn_up = ctk.CTkButton(
            self, text="▲", width=20, height=btn_h, font=("Arial", 8, "bold"),
            fg_color="#3a3a3a", hover_color="#505050", corner_radius=3, command=self.sumar
        )
        self.btn_up.grid(row=0, column=1, pady=(0, 1))

        self.btn_down = ctk.CTkButton(
            self, text="▼", width=20, height=btn_h, font=("Arial", 8, "bold"),
            fg_color="#3a3a3a", hover_color="#505050", corner_radius=3, command=self.restar
        )
        self.btn_down.grid(row=1, column=1, pady=(1, 0))

        self.entry.bind("<MouseWheel>", self._on_mousewheel)
        self.set(default)

    def _on_mousewheel(self, event):
        if str(self.entry.cget("state")) == "disabled":
            return
        if event.delta > 0:
            self.sumar()
        else:
            self.restar()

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