import os
import sys
import re
import json
import asyncio
import threading
import datetime
import urllib.request
import webbrowser
import tkinter as tk
import customtkinter as ctk
from tkinter import filedialog
from PIL import Image
from telethon import TelegramClient, events

# --- IMPORTS PARA GESTIONAR NOTIFICACIONES ---
# noinspection PyUnresolvedReferences
from telethon.tl.functions.account import UpdateNotifySettingsRequest, GetNotifySettingsRequest
# noinspection PyUnresolvedReferences
from telethon.tl.types import InputPeerNotifySettings, InputNotifyPeer

# --- IMPORTS DE NUESTROS MÓDULOS EXTERNOS ---
from lmu_cars import normalizar_coche_texto
from lmu_tracks import obtener_carpeta_circuito
from lmu_parser import extraer_version_archivo, extraer_creador_fallback
from lmu_analyzer import LMUSetupAnalyzer
from lmu_strategy import LMURaceEngineer

# --- 1. CONFIGURACIÓN ---
from credentials import API_ID, API_HASH, BOT_USERNAME

CARPETA_APP = os.path.join(os.getenv("APPDATA"), "LMU Setups Pro Manager")
os.makedirs(CARPETA_APP, exist_ok=True)
CONFIG_FILE = os.path.join(CARPETA_APP, "config.json")
APP_VERSION = "0.2.0"

GITHUB_VERSION_URL = "https://raw.githubusercontent.com/victoraragon26/lmu-setups-pro-manager/main/version.json"
GITHUB_RELEASES_URL = "https://github.com/victoraragon26/lmu-setups-pro-manager/releases"

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    return os.path.join(base_path, relative_path)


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


class LMUApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"LMU Setups Pro Manager (v{APP_VERSION})")
        self.geometry("940x900")
        self.ruta_destino = ""
        self.bot_is_running = False
        self.analyzer = LMUSetupAnalyzer()
        self.engineer = LMURaceEngineer()

        try:
            icon_path = resource_path("assets/LMU_Setups_Pro_Manager.ico")
            if os.path.exists(icon_path):
                self.iconbitmap(icon_path)
        except Exception:
            pass

        self.ultimo_texto_menu = None
        self.subcarpeta_circuito = ""
        self.descarga_en_curso = False
        self.checkboxes_setups = []
        self.meta_db = {}
        self.app_lo_silencio = False

        ruta_sesion = os.path.join(CARPETA_APP, "mi_sesion_lmu")
        self.client = TelegramClient(ruta_sesion, API_ID, API_HASH)

        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self.start_async_loop, daemon=True).start()
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        # INTERFAZ SUPERIOR
        self.frame_top = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_top.pack(pady=10, fill="x", padx=20)
        self.btn_carpeta = ctk.CTkButton(self.frame_top, text="Carpeta LMU", command=self.seleccionar_carpeta, width=120)
        self.btn_carpeta.grid(row=0, column=0, padx=5)
        self.label_ruta = ctk.CTkLabel(self.frame_top, text="Ruta no seleccionada", text_color="gray", width=250, anchor="w")
        self.label_ruta.grid(row=0, column=1, padx=5)
        self.btn_iniciar = ctk.CTkButton(
            self.frame_top,
            text="Conectar al Bot",
            fg_color="green",
            hover_color="darkgreen",
            command=self.toggle_bot,
            width=120
        )
        self.btn_iniciar.grid(row=0, column=2, padx=5)

        self.frame_login = ctk.CTkFrame(self, fg_color="#333333", corner_radius=10)
        self.label_login = ctk.CTkLabel(self.frame_login, text="Inicia sesión en Telegram:", font=("Arial", 14, "bold"))
        self.entry_phone = ctk.CTkEntry(self.frame_login, placeholder_text="Teléfono (ej: +34...)", width=220)
        self.btn_phone = ctk.CTkButton(self.frame_login, text="Enviar Código", command=self.pedir_codigo)
        self.entry_code = ctk.CTkEntry(self.frame_login, placeholder_text="Código SMS/Telegram", width=220)
        self.btn_code = ctk.CTkButton(self.frame_login, text="Iniciar Sesión", command=self.enviar_codigo)

        # TABS PRINCIPALES
        self.tabview = ctk.CTkTabview(self, width=890, height=580)
        self.tabview.pack(pady=10, padx=10, fill="both", expand=True)
        self.tab_descargas = self.tabview.add("📥 Descargas")
        self.tab_gestor = self.tabview.add("⚙️ Gestor de Setups")
        self.tab_estrategia = self.tabview.add("⏱️ Estrategia y Stints")

        # 1. PESTAÑA DESCARGAS
        self.frame_bot_pantalla = ctk.CTkScrollableFrame(self.tab_descargas, fg_color="#1e1e1e", corner_radius=15)
        self.frame_bot_pantalla.pack(pady=10, padx=10, fill="both", expand=True)
        self.label_info = ctk.CTkLabel(
            self.frame_bot_pantalla,
            text="Selecciona tu carpeta y conecta para empezar...",
            text_color="gray",
            font=("Arial", 14)
        )
        self.label_info.pack(pady=40)

        # 2. PESTAÑA GESTOR
        self.top_gestor = ctk.CTkFrame(self.tab_gestor, fg_color="transparent")
        self.top_gestor.pack(fill="x", pady=10)
        try:
            icon_refresh = ctk.CTkImage(Image.open(resource_path("assets/refresh.png")), size=(18, 18))
            icon_trash = ctk.CTkImage(Image.open(resource_path("assets/trash.png")), size=(18, 18))
        except Exception:
            icon_refresh, icon_trash = None, None

        self.btn_refresh = ctk.CTkButton(
            self.top_gestor,
            text="" if icon_refresh else "↻",
            image=icon_refresh,
            command=self.actualizar_lista_circuitos,
            width=40
        )
        self.btn_refresh.pack(side="left", padx=2)
        self.combo_circuitos = ctk.CTkOptionMenu(
            self.top_gestor,
            values=["Todos los circuitos"],
            command=self.aplicar_filtros_dinamicos,
            width=150
        )
        self.combo_circuitos.pack(side="left", padx=2)
        self.combo_coches = ctk.CTkOptionMenu(
            self.top_gestor,
            values=["Todos los coches"],
            command=self.aplicar_filtros_dinamicos,
            width=170
        )
        self.combo_coches.pack(side="left", padx=2)
        self.combo_creadores = ctk.CTkOptionMenu(
            self.top_gestor,
            values=["Todos los creadores"],
            command=self.aplicar_filtros_dinamicos,
            width=170
        )
        self.combo_creadores.pack(side="left", padx=2)

        self.btn_eliminar = ctk.CTkButton(
            self.top_gestor,
            text="" if icon_trash else "✕",
            image=icon_trash,
            fg_color="#d9534f",
            hover_color="#c9302c",
            command=self.eliminar_setups,
            width=40
        )
        self.btn_eliminar.pack(side="right", padx=2)
        self.btn_comparar = ctk.CTkButton(
            self.top_gestor,
            text="⚖️ Comparar",
            command=self.abrir_comparador_visual,
            width=90,
            state="disabled"
        )
        self.btn_comparar.pack(side="right", padx=2)
        self.btn_seleccionar_todos = ctk.CTkButton(
            self.top_gestor,
            text="☑️ Marcar",
            command=self.toggle_seleccionar_todos,
            width=80
        )
        self.btn_seleccionar_todos.pack(side="right", padx=2)

        self.frame_lista_setups = ctk.CTkScrollableFrame(self.tab_gestor, fg_color="#2b2b2b", corner_radius=10)
        self.frame_lista_setups.pack(fill="both", expand=True, pady=5, padx=5)

        # 3. PESTAÑA ESTRATEGIA Y STINTS
        self.construir_pestaña_estrategia()

        self.textbox_log = ctk.CTkTextbox(self, height=80, state="disabled", fg_color="#1a1a1a")
        self.textbox_log.pack(pady=(0, 10), padx=20, fill="x")

        self.client.add_event_handler(self.handler_mensajes, events.NewMessage(chats=BOT_USERNAME))
        self.client.add_event_handler(self.handler_mensajes, events.MessageEdited(chats=BOT_USERNAME))
        self.cargar_ruta_guardada()
        self.after(2000, self.verificar_actualizaciones)

    # --- MÉTODOS DE LA UI DE ESTRATEGIA ---
    def construir_pestaña_estrategia(self):
        form_frame = ctk.CTkFrame(self.tab_estrategia, fg_color="#1e1e1e", corner_radius=8)
        form_frame.pack(pady=8, padx=10, fill="x")

        # Fila 0: Clase (con/sin Energía Virtual) y Modo de vuelta segura
        ctk.CTkLabel(form_frame, text="Clase:", font=("Arial", 12, "bold")).grid(row=0, column=0, padx=8, pady=6, sticky="e")
        self.combo_clase_est = ctk.CTkOptionMenu(
            form_frame,
            values=["Hypercar / LMGT3", "LMP2 / LMP3 / GTE"],
            command=self.actualizar_ui_clase,
            width=165
        )
        self.combo_clase_est.set("Hypercar / LMGT3")
        self.combo_clase_est.grid(row=0, column=1, padx=8, pady=6, sticky="w")

        ctk.CTkLabel(form_frame, text="Cálculo ritmo:", font=("Arial", 12, "bold")).grid(row=0, column=2, padx=8, pady=6, sticky="e")
        self.combo_modo_lap = ctk.CTkOptionMenu(
            form_frame,
            values=["Safe Lap (+3%)", "Ignore Safe Lap"],
            width=160
        )
        self.combo_modo_lap.set("Safe Lap (+3%)")
        self.combo_modo_lap.grid(row=0, column=3, padx=8, pady=6, sticky="w")

        # Fila 1: Duración Carrera (Horas y Minutos) y Tiempo Vuelta (Min, Seg, Ms)
        ctk.CTkLabel(form_frame, text="Duración Carrera:", font=("Arial", 12, "bold")).grid(row=1, column=0, padx=8, pady=6, sticky="e")
        dur_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        dur_frame.grid(row=1, column=1, padx=8, pady=6, sticky="w")
        self.inp_dur_hrs = CTkSpinbox(dur_frame, width=72, step_size=1, min_val=0, max_val=24, default=1)
        self.inp_dur_hrs.pack(side="left", padx=(0, 4))
        ctk.CTkLabel(dur_frame, text="h", text_color="gray").pack(side="left", padx=(0, 8))
        self.inp_dur_mins = CTkSpinbox(dur_frame, width=72, step_size=5, min_val=0, max_val=59, default=0)
        self.inp_dur_mins.pack(side="left", padx=(0, 4))
        ctk.CTkLabel(dur_frame, text="m", text_color="gray").pack(side="left")

        ctk.CTkLabel(form_frame, text="Tiempo Vuelta:", font=("Arial", 12, "bold")).grid(row=1, column=2, padx=8, pady=6, sticky="e")
        lap_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        lap_frame.grid(row=1, column=3, padx=8, pady=6, sticky="w")
        self.inp_lap_min = CTkSpinbox(lap_frame, width=64, step_size=1, min_val=0, max_val=15, default=1)
        self.inp_lap_min.pack(side="left", padx=(0, 3))
        ctk.CTkLabel(lap_frame, text="m", text_color="gray").pack(side="left", padx=(0, 5))
        self.inp_lap_sec = CTkSpinbox(lap_frame, width=64, step_size=1, min_val=0, max_val=59, default=45)
        self.inp_lap_sec.pack(side="left", padx=(0, 3))
        ctk.CTkLabel(lap_frame, text="s", text_color="gray").pack(side="left", padx=(0, 5))
        self.inp_lap_ms = CTkSpinbox(lap_frame, width=72, step_size=50, min_val=0, max_val=999, default=0)
        self.inp_lap_ms.pack(side="left", padx=(0, 3))
        ctk.CTkLabel(lap_frame, text="ms", text_color="gray").pack(side="left")

        # Fila 2: Consumos
        ctk.CTkLabel(form_frame, text="Gasolina/Vuelta (L):", font=("Arial", 12, "bold")).grid(row=2, column=0, padx=8, pady=6, sticky="e")
        self.inp_gas = CTkSpinbox(form_frame, width=140, step_size=0.1, min_val=0, max_val=50, default=3.0, decimals=2)
        self.inp_gas.grid(row=2, column=1, padx=8, pady=6, sticky="w")

        ctk.CTkLabel(form_frame, text="E. Virtual/Vuelta (%):", font=("Arial", 12, "bold")).grid(row=2, column=2, padx=8, pady=6, sticky="e")
        self.inp_ev = CTkSpinbox(form_frame, width=140, step_size=0.1, min_val=0, max_val=100, default=0.0, decimals=2)
        self.inp_ev.grid(row=2, column=3, padx=8, pady=6, sticky="w")

        # Fila 3: Capacidad tanque y Máx Energía Virtual
        ctk.CTkLabel(form_frame, text="Capacidad Tanque (L):", font=("Arial", 12, "bold")).grid(row=3, column=0, padx=8, pady=6, sticky="e")
        self.inp_tanque = CTkSpinbox(form_frame, width=140, step_size=1, min_val=1, max_val=200, default=100)
        self.inp_tanque.grid(row=3, column=1, padx=8, pady=6, sticky="w")

        ctk.CTkLabel(form_frame, text="Máx E. Virtual (%):", font=("Arial", 12, "bold")).grid(row=3, column=2, padx=8, pady=6, sticky="e")
        self.inp_max_ev = CTkSpinbox(form_frame, width=140, step_size=1, min_val=1, max_val=100, default=100)
        self.inp_max_ev.grid(row=3, column=3, padx=8, pady=6, sticky="w")

        # Fila 4: Pilotos y Pit base / Gomas
        ctk.CTkLabel(form_frame, text="Número de Pilotos:", font=("Arial", 12, "bold")).grid(row=4, column=0, padx=8, pady=6, sticky="e")
        self.inp_pilotos = CTkSpinbox(form_frame, width=140, step_size=1, min_val=1, max_val=6, default=1)
        self.inp_pilotos.grid(row=4, column=1, padx=8, pady=6, sticky="w")

        ctk.CTkLabel(form_frame, text="Pit base / Gomas (s):", font=("Arial", 12, "bold")).grid(row=4, column=2, padx=8, pady=6, sticky="e")
        pit_sub = ctk.CTkFrame(form_frame, fg_color="transparent")
        pit_sub.grid(row=4, column=3, padx=8, pady=6, sticky="w")
        self.inp_pit_base = CTkSpinbox(pit_sub, width=78, step_size=1, min_val=0, max_val=300, default=45)
        self.inp_pit_base.pack(side="left", padx=(0, 6))
        self.inp_pit_gomas = CTkSpinbox(pit_sub, width=78, step_size=1, min_val=0, max_val=120, default=25)
        self.inp_pit_gomas.pack(side="left")

        # Fila 5: Estrategia de ruedas (6 opciones)
        ctk.CTkLabel(form_frame, text="Estrategia ruedas:", font=("Arial", 12, "bold")).grid(row=5, column=0, padx=8, pady=6, sticky="e")
        self.combo_est_ruedas = ctk.CTkOptionMenu(
            form_frame,
            values=[
                "Calcular estrategia óptima",
                "Sin cambio de ruedas",
                "Cambiar en cada parada",
                "Cambiar cada 2 paradas",
                "Cambiar cada 3 paradas",
                "Cambiar cada 4 paradas"
            ],
            command=self.actualizar_ui_ruedas,
            width=260
        )
        self.combo_est_ruedas.set("Cambiar en cada parada")
        self.combo_est_ruedas.grid(row=5, column=1, columnspan=3, padx=8, pady=6, sticky="w")

        # Fila 6: Panel dinámico para "Calcular estrategia óptima"
        self.frame_optima = ctk.CTkFrame(form_frame, fg_color="#252525", corner_radius=6)

        ctk.CTkLabel(self.frame_optima, text="Neumáticos disponibles:", font=("Arial", 12, "bold")).grid(row=0, column=0, padx=10, pady=6, sticky="e")
        self.inp_ruedas_disp = CTkSpinbox(self.frame_optima, width=105, step_size=2, min_val=0, max_val=100, default=14)
        self.inp_ruedas_disp.grid(row=0, column=1, padx=8, pady=6, sticky="w")

        self.var_warmers = ctk.BooleanVar(value=False)
        self.chk_warmers = ctk.CTkCheckBox(
            self.frame_optima,
            text="Usar calentadores (Tyre warmers)",
            variable=self.var_warmers,
            font=("Arial", 12)
        )
        self.chk_warmers.grid(row=0, column=2, columnspan=2, padx=15, pady=6, sticky="w")

        ctk.CTkLabel(self.frame_optima, text="Desgaste / vuelta (%):", font=("Arial", 12, "bold")).grid(row=1, column=0, padx=10, pady=6, sticky="e")
        self.inp_desgaste = CTkSpinbox(self.frame_optima, width=105, step_size=0.1, min_val=0, max_val=25, default=1.00, decimals=2)
        self.inp_desgaste.grid(row=1, column=1, padx=8, pady=6, sticky="w")

        self.var_detallado = ctk.BooleanVar(value=False)
        self.chk_detallado = ctk.CTkCheckBox(
            self.frame_optima,
            text="Desgaste detallado por rueda",
            variable=self.var_detallado,
            command=self.toggle_desgaste_detallado,
            font=("Arial", 12)
        )
        self.chk_detallado.grid(row=1, column=2, columnspan=2, padx=15, pady=6, sticky="w")

        # Subpanel de desgaste detallado (4 ruedas)
        self.frame_desgaste_det = ctk.CTkFrame(self.frame_optima, fg_color="transparent")
        for idx, (lbl, attr) in enumerate([("DI %:", "inp_wear_fl"), ("DD %:", "inp_wear_fr"), ("TI %:", "inp_wear_rl"), ("TD %:", "inp_wear_rr")]):
            ctk.CTkLabel(self.frame_desgaste_det, text=lbl, font=("Arial", 11, "bold"), text_color="gray").grid(row=0, column=idx*2, padx=(8, 2), pady=4)
            ent = CTkSpinbox(self.frame_desgaste_det, width=78, step_size=0.1, min_val=0, max_val=25, default=1.00, decimals=2)
            ent.grid(row=0, column=idx*2 + 1, padx=(0, 8), pady=4)
            setattr(self, attr, ent)

        # Fila 7: Botones de Resetear y Generar Estrategia
        btn_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        btn_frame.grid(row=7, column=0, columnspan=4, padx=10, pady=8, sticky="we")
        btn_frame.grid_columnconfigure(0, weight=1)
        btn_frame.grid_columnconfigure(1, weight=3)

        btn_reset = ctk.CTkButton(
            btn_frame,
            text="↺ Resetear",
            font=("Arial", 13, "bold"),
            fg_color="#4a4a4a",
            hover_color="#333333",
            command=self.resetear_estrategia
        )
        btn_reset.grid(row=0, column=0, padx=(0, 8), sticky="we")

        btn_calc = ctk.CTkButton(
            btn_frame,
            text="Generar Estrategia",
            font=("Arial", 13, "bold"),
            fg_color="#e63946",
            hover_color="#d32f2f",
            command=self.ejecutar_estrategia
        )
        btn_calc.grid(row=0, column=1, sticky="we")

        self.frame_resultados_estrategia = ctk.CTkFrame(self.tab_estrategia, fg_color="transparent")
        self.frame_resultados_estrategia.pack(fill="both", expand=True)

        self.lbl_ia_resumen = ctk.CTkLabel(
            self.frame_resultados_estrategia,
            text="Introduce los parámetros de carrera y pulsa Generar Estrategia.",
            font=("Arial", 13),
            text_color="gray",
            justify="left",
            wraplength=820
        )
        self.lbl_ia_resumen.pack(pady=8, padx=10, anchor="w")

        self.scroll_stints = ctk.CTkScrollableFrame(self.frame_resultados_estrategia, fg_color="#1a1a1a")
        self.scroll_stints.pack(fill="both", expand=True, padx=5, pady=5)

    def actualizar_ui_clase(self, seleccion):
        if "LMP2" in seleccion:
            self.inp_ev.set(0.0)
            self.inp_ev.configure(state="disabled")
            self.inp_max_ev.set(100)
            self.inp_max_ev.configure(state="disabled")
        else:
            self.inp_ev.configure(state="normal")
            self.inp_max_ev.configure(state="normal")

    def actualizar_ui_ruedas(self, seleccion):
        if seleccion == "Calcular estrategia óptima":
            self.frame_optima.grid(row=6, column=0, columnspan=4, padx=10, pady=(2, 6), sticky="we")
        else:
            self.frame_optima.grid_forget()

    def toggle_desgaste_detallado(self):
        if self.var_detallado.get():
            self.inp_desgaste.configure(state="disabled")
            self.frame_desgaste_det.grid(row=2, column=0, columnspan=4, padx=10, pady=(2, 6), sticky="w")
        else:
            self.inp_desgaste.configure(state="normal")
            self.frame_desgaste_det.grid_forget()

    def resetear_estrategia(self):
        self.combo_clase_est.set("Hypercar / LMGT3")
        self.actualizar_ui_clase("Hypercar / LMGT3")
        self.combo_modo_lap.set("Safe Lap (+3%)")

        self.inp_dur_hrs.set(1)
        self.inp_dur_mins.set(0)
        self.inp_lap_min.set(1)
        self.inp_lap_sec.set(45)
        self.inp_lap_ms.set(0)

        self.inp_gas.set(3.0)
        self.inp_ev.set(0.0)
        self.inp_tanque.set(100)
        self.inp_max_ev.set(100)
        self.inp_pilotos.set(1)
        self.inp_pit_base.set(45)
        self.inp_pit_gomas.set(25)

        self.combo_est_ruedas.set("Cambiar en cada parada")
        self.actualizar_ui_ruedas("Cambiar en cada parada")

        self.inp_ruedas_disp.set(14)
        self.inp_desgaste.set(1.00)
        self.var_warmers.set(False)
        self.var_detallado.set(False)
        self.toggle_desgaste_detallado()
        for attr in ("inp_wear_fl", "inp_wear_fr", "inp_wear_rl", "inp_wear_rr"):
            getattr(self, attr).set(1.00)

        for w in self.scroll_stints.winfo_children():
            w.destroy()
        self.lbl_ia_resumen.configure(
            text="Introduce los parámetros de carrera y pulsa Generar Estrategia.",
            text_color="gray"
        )

    def _to_float(self, texto, default=0.0):
        t = texto.strip().replace(",", ".")
        return float(t) if t else default

    def ejecutar_estrategia(self):
        try:
            clase_sel = self.combo_clase_est.get()
            usa_ve = "LMP2" not in clase_sel

            hrs = self._to_float(self.inp_dur_hrs.get(), 0.0)
            mins = self._to_float(self.inp_dur_mins.get(), 0.0)
            dur_total_min = hrs * 60.0 + mins

            lap_m = self._to_float(self.inp_lap_min.get(), 0.0)
            lap_s = self._to_float(self.inp_lap_sec.get(), 0.0)
            lap_ms = self._to_float(self.inp_lap_ms.get(), 0.0)
            tv_seg = lap_m * 60.0 + lap_s + (lap_ms / 1000.0)

            ev = self._to_float(self.inp_ev.get(), 0.0) if usa_ve else 0.0
            gas = self._to_float(self.inp_gas.get(), 0.0)
            tanque = self._to_float(self.inp_tanque.get(), 100.0)
            max_ev = self._to_float(self.inp_max_ev.get(), 100.0) if usa_ve else 100.0
            pilotos = int(self._to_float(self.inp_pilotos.get(), 1))
            pit_base = self._to_float(self.inp_pit_base.get(), 45.0)
            pit_gomas = self._to_float(self.inp_pit_gomas.get(), 25.0)

            modo_seguro = self.combo_modo_lap.get() == "Safe Lap (+3%)"
            mapa_ruedas = {
                "Calcular estrategia óptima": "optima",
                "Sin cambio de ruedas": "sin_cambio",
                "Cambiar en cada parada": "cada_1",
                "Cambiar cada 2 paradas": "cada_2",
                "Cambiar cada 3 paradas": "cada_3",
                "Cambiar cada 4 paradas": "cada_4"
            }
            est_ruedas = mapa_ruedas.get(self.combo_est_ruedas.get(), "cada_1")

            ruedas_disp = int(self._to_float(self.inp_ruedas_disp.get(), 14))
            if self.var_detallado.get():
                desgaste = max(
                    self._to_float(self.inp_wear_fl.get(), 1.0),
                    self._to_float(self.inp_wear_fr.get(), 1.0),
                    self._to_float(self.inp_wear_rl.get(), 1.0),
                    self._to_float(self.inp_wear_rr.get(), 1.0)
                )
            else:
                desgaste = self._to_float(self.inp_desgaste.get(), 1.0)

            resultado = self.engineer.calcular_estrategia_avanzada(
                duracion_min=dur_total_min,
                tiempo_vuelta_seg=tv_seg,
                ev_vuelta=ev,
                gas_vuelta=gas,
                cap_tanque=tanque,
                num_pilotos=pilotos,
                max_ev_pct=max_ev,
                modo_seguro=modo_seguro,
                estrategia_ruedas=est_ruedas,
                neumaticos_disponibles=ruedas_disp,
                desgaste_vuelta=desgaste,
                usar_calentadores=self.var_warmers.get(),
                pit_base_seg=pit_base,
                cambio_gomas_seg=pit_gomas,
                etiqueta_contexto=clase_sel
            )

            if "error" in resultado:
                self.lbl_ia_resumen.configure(text=resultado["error"], text_color="#e74c3c")
                return

            for w in self.scroll_stints.winfo_children():
                w.destroy()

            res = resultado["resumen"]
            ev_txt = f" | ⚡ EV Total: {res['ev_total']}%" if usa_ve else ""
            txt_resumen = (
                f"[{res['contexto']}] 🏁 Vueltas: {res['vueltas_totales']} | "
                f"Stints: {res['total_stints']} | 🛑 Paradas: {res['pitstops']} | "
                f"⏱️ Tiempo Pit Total: {res['tiempo_pit_total_seg']}s | "
                f"🛢️ Gas Total: {res['gas_total']}L{ev_txt}\n\n"
                f"🧠 ANÁLISIS DEL INGENIERO:\n"
            )
            for consejo in resultado["consejos"]:
                txt_resumen += f"- {consejo}\n"
            self.lbl_ia_resumen.configure(text=txt_resumen, text_color="#ecf0f1")

            row_idx, col_idx = 0, 0
            for stint in resultado["stints"]:
                self.dibujar_tarjeta_stint(self.scroll_stints, stint, row_idx, col_idx)
                col_idx += 1
                if col_idx > 1:
                    col_idx = 0
                    row_idx += 1

        except ValueError:
            self.lbl_ia_resumen.configure(
                text="❌ Error: Introduce valores numéricos válidos.",
                text_color="#e74c3c"
            )

    def dibujar_tarjeta_stint(self, parent, stint_data, row, col):
        card = ctk.CTkFrame(parent, fg_color="#2b2b2b", corner_radius=8, width=400, height=210)
        card.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
        card.grid_propagate(False)

        color_header = "#e63946" if stint_data["ruedas_nuevas"] else "#c0392b"
        texto_header = f"STINT {stint_data['id']}  |  {stint_data['vueltas']} LAPS ({stint_data['modo']})  |  {stint_data['piloto']}"
        header = ctk.CTkFrame(card, fg_color=color_header, corner_radius=0, height=30)
        header.pack(fill="x")
        header.pack_propagate(False)
        ctk.CTkLabel(header, text=texto_header, font=("Arial", 12, "bold"), text_color="white").pack(pady=5)

        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=15, pady=10)

        left_col = ctk.CTkFrame(body, fg_color="transparent", width=230)
        left_col.pack(side="left", fill="y")

        target_ev_txt = f"    ⚡ {stint_data['target_ev']}%" if stint_data["target_ev"] > 0 else ""
        req_ev_txt = f"    ⚡ {stint_data['req_ev']:.1f}%" if stint_data["req_ev"] > 0 else ""

        ctk.CTkLabel(left_col, text="TARGET (PER LAP)", font=("Arial", 10, "bold"), text_color="gray").pack(anchor="w")
        ctk.CTkLabel(
            left_col,
            text=f"🛢️ {stint_data['target_gas']} L{target_ev_txt}",
            font=("Arial", 13, "bold"),
            text_color="white"
        ).pack(anchor="w", pady=(0, 8))

        ctk.CTkLabel(left_col, text="REQUIREMENTS", font=("Arial", 10, "bold"), text_color="gray").pack(anchor="w")
        ctk.CTkLabel(
            left_col,
            text=f"🛢️ {stint_data['req_gas']:.1f} L{req_ev_txt}",
            font=("Arial", 13, "bold"),
            text_color="white"
        ).pack(anchor="w", pady=(0, 8))

        txt_tyres = "Tyres: All tyres" if stint_data["ruedas_nuevas"] else "Tyre change: Keep tyres"
        col_tyres = "#3498db" if stint_data["ruedas_nuevas"] else "gray"
        pit_txt = "Salida" if stint_data["id"] == 1 else f"Pit: {stint_data['pit_seg']}s"
        ctk.CTkLabel(left_col, text=f"PIT DETAILS ({pit_txt})  |  Vida fin: {stint_data['vida_fin_stint']}%", font=("Arial", 10, "bold"), text_color="gray").pack(anchor="w")
        ctk.CTkLabel(left_col, text=txt_tyres, font=("Arial", 12, "bold"), text_color=col_tyres).pack(anchor="w")

        right_col = ctk.CTkFrame(body, fg_color="transparent", width=110)
        right_col.pack(side="right", fill="y", padx=8)

        chasis = ctk.CTkFrame(right_col, fg_color="transparent")
        chasis.pack(expand=True)

        color_rueda = "#2980b9" if stint_data["ruedas_nuevas"] else "#4a4a4a"
        ctk.CTkFrame(chasis, fg_color=color_rueda, width=18, height=35, corner_radius=3).grid(row=0, column=0, padx=14, pady=10)
        ctk.CTkFrame(chasis, fg_color=color_rueda, width=18, height=35, corner_radius=3).grid(row=0, column=1, padx=14, pady=10)
        ctk.CTkFrame(chasis, fg_color=color_rueda, width=18, height=35, corner_radius=3).grid(row=1, column=0, padx=14, pady=10)
        ctk.CTkFrame(chasis, fg_color=color_rueda, width=18, height=35, corner_radius=3).grid(row=1, column=1, padx=14, pady=10)

    # --- LÓGICA DE INTERFAZ GENERAL ---
    def verificar_seleccion(self):
        marcados = sum(1 for chk, _, _ in self.checkboxes_setups if chk.get() == 1)
        if marcados == 2:
            self.btn_comparar.configure(state="normal", fg_color="#f39c12", hover_color="#e67e22")
        else:
            self.btn_comparar.configure(state="disabled", fg_color=["#3a7ebf", "#1f538d"])

    def abrir_comparador_visual(self):
        seleccionados = [(ruta, coche) for chk, ruta, coche in self.checkboxes_setups if chk.get() == 1]
        if len(seleccionados) != 2:
            return

        ruta_base, coche_base = seleccionados[0]
        ruta_nuevo, coche_nuevo = seleccionados[1]
        nombre_base = os.path.basename(ruta_base).replace(".svm", "").replace(".json", "")
        nombre_nuevo = os.path.basename(ruta_nuevo).replace(".svm", "").replace(".json", "")

        c_low = coche_base.lower()
        categoria_detectada = "LMGT3"
        if any(tag in c_low for tag in ["499p", "9x8", "v-series", "gr010", "963", "a424", "sc63", "hybrid v8", "hypercar", "lmh", "lmdh"]):
            categoria_detectada = "Hypercar"
        elif any(tag in c_low for tag in ["oreca", "lmp2"]):
            categoria_detectada = "LMP2"
        elif any(tag in c_low for tag in ["ligier", "duqueine", "lmp3"]):
            categoria_detectada = "LMP3"

        diferencias = self.analyzer.get_differences(ruta_base, ruta_nuevo, categoria_detectada)
        if "error" in diferencias:
            return

        self.frame_top.pack_forget()
        self.tabview.pack_forget()
        self.textbox_log.pack_forget()

        self.frame_comparador = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_comparador.pack(fill="both", expand=True, padx=20, pady=10)

        frame_nav = ctk.CTkFrame(self.frame_comparador, fg_color="transparent")
        frame_nav.pack(fill="x", pady=(0, 10))
        btn_volver = ctk.CTkButton(
            frame_nav,
            text="◀ Volver al Gestor",
            width=140,
            fg_color="#4a4a4a",
            hover_color="#333333",
            command=self.cerrar_comparador
        )
        btn_volver.pack(side="left")
        ctk.CTkLabel(
            frame_nav,
            text=f"Diferencias ({categoria_detectada})",
            font=("Arial", 20, "bold"),
            text_color="#3498db"
        ).pack(side="left", padx=30)

        self.tabs_comparador = ctk.CTkTabview(self.frame_comparador)
        self.tabs_comparador.pack(fill="both", expand=True, pady=(0, 5))

        mapa_activo = self.analyzer.mappings.get(categoria_detectada, self.analyzer.mappings.get("LMGT3", {}))
        orden_tabs = list(mapa_activo.keys())

        str_base = nombre_base[:35] + "..." if len(nombre_base) > 35 else nombre_base
        str_nuevo = nombre_nuevo[:35] + "..." if len(nombre_nuevo) > 35 else nombre_nuevo

        def dibujar_filas(diccionario, parent_frame, prefijo=""):
            row_idx = 0
            for clave, valor in diccionario.items():
                if isinstance(valor, dict) and "base" in valor and "nuevo" in valor:
                    bg_color = "#242424" if row_idx % 2 == 0 else "transparent"
                    fila = ctk.CTkFrame(parent_frame, fg_color=bg_color, corner_radius=4)
                    fila.pack(fill="x", pady=1, padx=2)
                    es_dif = valor.get("es_diferente", False)
                    if es_dif:
                        param_color, col_base, col_nuevo, font_weight = "#e0e0e0", "#e74c3c", "#2ecc71", "bold"
                    else:
                        param_color, col_base, col_nuevo, font_weight = "#ffffff", "#ffffff", "#ffffff", "normal"

                    lbl_param = ctk.CTkLabel(
                        fila,
                        text=f"{prefijo}{clave}",
                        font=("Arial", 13),
                        width=330,
                        anchor="w",
                        text_color=param_color
                    )
                    lbl_param.grid(row=0, column=0, padx=10, pady=4)

                    desc = self.analyzer.tooltips.get(clave)
                    if desc:
                        ToolTip(lbl_param, desc)

                    ctk.CTkLabel(fila, text=str(valor["base"]), font=("Arial", 13, font_weight), width=200, text_color=col_base).grid(row=0, column=1, padx=5)
                    ctk.CTkLabel(fila, text=str(valor["nuevo"]), font=("Arial", 13, font_weight), width=200, text_color=col_nuevo).grid(row=0, column=2, padx=5)
                    row_idx += 1
                elif isinstance(valor, dict):
                    lbl_cat = ctk.CTkLabel(
                        parent_frame,
                        text=f"{clave}".upper(),
                        font=("Arial", 12, "bold"),
                        text_color="#3498db",
                        anchor="w",
                        fg_color="#1a1a1a",
                        corner_radius=4
                    )
                    lbl_cat.pack(fill="x", pady=(18, 4), padx=5, ipadx=8, ipady=4)
                    dibujar_filas(valor, parent_frame, prefijo="    ")

        for nombre_tab in orden_tabs:
            tab_frame = self.tabs_comparador.add(nombre_tab)
            scroll_tab = ctk.CTkScrollableFrame(tab_frame, fg_color="#1e1e1e", corner_radius=10)
            scroll_tab.pack(fill="both", expand=True)
            frame_hdr = ctk.CTkFrame(scroll_tab, fg_color="#333333", corner_radius=5)
            frame_hdr.pack(fill="x", pady=(0, 10))
            ctk.CTkLabel(frame_hdr, text="Parámetro", font=("Arial", 14, "bold"), width=330, anchor="w").grid(row=0, column=0, padx=10, pady=8)
            ctk.CTkLabel(frame_hdr, text=f"🔴 {str_base}", font=("Arial", 13, "bold"), width=200, text_color="#e74c3c", anchor="center").grid(row=0, column=1, padx=5, pady=8)
            ctk.CTkLabel(frame_hdr, text=f"🟢 {str_nuevo}", font=("Arial", 13, "bold"), width=200, text_color="#2ecc71", anchor="center").grid(row=0, column=2, padx=5, pady=8)

            datos_tab = diferencias.get(nombre_tab, {})
            if not datos_tab:
                ctk.CTkLabel(scroll_tab, text="No hay diferencias mecánicas.", font=("Arial", 14, "italic"), text_color="gray").pack(pady=60)
            else:
                dibujar_filas(datos_tab, scroll_tab)

    def cerrar_comparador(self):
        if hasattr(self, "frame_comparador"):
            self.frame_comparador.destroy()
            delattr(self, "frame_comparador")
        self.frame_top.pack(pady=10, fill="x", padx=20)
        self.tabview.pack(pady=10, padx=10, fill="both", expand=True)
        self.textbox_log.pack(pady=(0, 10), padx=20, fill="x")

    def verificar_actualizaciones(self):
        def check():
            try:
                if "TU_USUARIO" in GITHUB_VERSION_URL:
                    return
                req = urllib.request.Request(GITHUB_VERSION_URL, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=5) as response:
                    data = json.loads(response.read().decode())
                    version_remota = data.get("version", APP_VERSION)
                    url_descarga = data.get("url", GITHUB_RELEASES_URL)
                    if version_remota > APP_VERSION:
                        self.after(0, lambda: self.mostrar_aviso_actualizacion(version_remota, url_descarga))
            except Exception:
                pass
        threading.Thread(target=check, daemon=True).start()

    def mostrar_aviso_actualizacion(self, version_remota, url_descarga):
        res = ModernDialog(
            self,
            "¡Actualización Disponible!",
            f"Estás usando la versión v{APP_VERSION} y la nueva v{version_remota} ya está disponible.\n\n¿Quieres abrir la página de descargas?",
            is_warning=False
        ).get_input()
        if res:
            webbrowser.open(url_descarga)

    def start_async_loop(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def log(self, mensaje):
        def actualizar_texto():
            self.textbox_log.configure(state="normal")
            self.textbox_log.insert("end", mensaje + "\n")
            self.textbox_log.see("end")
            self.textbox_log.configure(state="disabled")
        self.after(0, actualizar_texto)

    def limpiar_texto(self, texto):
        return re.sub(r"[^\w\s\.-]", "", texto).strip().lower()

    def on_closing(self):
        if self.bot_is_running or getattr(self, "app_lo_silencio", False):
            self.attributes("-alpha", 0.8)
            self.title("Cerrando aplicación y restaurando configuraciones...")
            self.log("Forzando apagado seguro. Restaurando notificaciones...")
            asyncio.run_coroutine_threadsafe(self.cierre_seguro(), self.loop)
        else:
            self.destroy()
            os._exit(0)

    async def cierre_seguro(self):
        if getattr(self, "app_lo_silencio", False):
            try:
                await self.client(UpdateNotifySettingsRequest(peer=BOT_USERNAME, settings=InputPeerNotifySettings(mute_until=0)))
            except Exception:
                pass
        if self.client.is_connected():
            await self.client.disconnect()
        self.after(0, self.destroy)
        os._exit(0)

    def normalizar_coche(self, nombre_sucio):
        return normalizar_coche_texto(nombre_sucio)

    def extraer_coche_fallback(self, filename):
        return normalizar_coche_texto(filename.replace(".svm", "").replace(".json", ""))

    def restaurar_pantalla_inicio(self):
        self.btn_iniciar.configure(text="Conectar al Bot", fg_color="green", state="normal")
        self.tabview.set("📥 Descargas")
        for widget in self.frame_bot_pantalla.winfo_children():
            widget.destroy()
        texto_lbl = (
            "Carpeta cargada correctamente.\n\nPulsa 'Conectar al Bot' para empezar."
            if self.ruta_destino and os.path.exists(self.ruta_destino)
            else "Selecciona tu carpeta y conecta para empezar..."
        )
        color_lbl = "#2ecc71" if self.ruta_destino and os.path.exists(self.ruta_destino) else "gray"
        self.label_info = ctk.CTkLabel(self.frame_bot_pantalla, text=texto_lbl, text_color=color_lbl, font=("Arial", 14))
        self.label_info.pack(pady=40)

    def cargar_ruta_guardada(self):
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r") as f:
                config = json.load(f)
                if "ruta_setups" in config and os.path.exists(config["ruta_setups"]):
                    self.ruta_destino = config["ruta_setups"]
                    self.label_ruta.configure(text=".../" + "/".join(self.ruta_destino.replace("\\", "/").split("/")[-4:]))
                    self.label_info.configure(
                        text="Carpeta cargada correctamente.\n\nPulsa 'Conectar al Bot' para empezar.",
                        text_color="#2ecc71"
                    )
                    self.log("Ruta cargada. Ve al Gestor para ver tus setups.")
                    self.actualizar_lista_circuitos()

    def seleccionar_carpeta(self):
        ruta_base = filedialog.askdirectory(title="Selecciona la raíz de Le Mans Ultimate")
        if ruta_base:
            ruta_final = ruta_base if "UserData" in ruta_base else os.path.join(ruta_base, "UserData", "player", "Settings")
            if not os.path.exists(ruta_final):
                self.log(f"⚠️ Atención: La carpeta {ruta_final} no existe en este directorio.")
                return
            self.ruta_destino = ruta_final
            self.label_ruta.configure(text=".../" + "/".join(self.ruta_destino.replace("\\", "/").split("/")[-4:]))
            self.label_info.configure(
                text="Carpeta cargada correctamente.\n\nPulsa 'Conectar al Bot' para empezar.",
                text_color="#2ecc71"
            )
            with open(CONFIG_FILE, "w") as f:
                json.dump({"ruta_setups": ruta_final}, f)
            self.log("Ruta configurada. Ve al Gestor para ver tus setups.")
            self.actualizar_lista_circuitos()

    def actualizar_lista_circuitos(self):
        if not self.ruta_destino or not os.path.exists(self.ruta_destino):
            return
        meta_file = os.path.join(self.ruta_destino, "lmu_setups_db.json")
        self.meta_db = {}
        if os.path.exists(meta_file):
            try:
                with open(meta_file, "r", encoding="utf-8") as f:
                    self.meta_db = json.load(f)
            except Exception:
                pass
        self.setups_cache = []
        carpetas = [
            d for d in os.listdir(self.ruta_destino)
            if os.path.isdir(os.path.join(self.ruta_destino, d)) and "sala de exposici" not in d.lower()
        ]
        for c in carpetas:
            ruta_c = os.path.join(self.ruta_destino, c)
            for arch in [f for f in os.listdir(ruta_c) if os.path.isfile(os.path.join(ruta_c, f)) and f.endswith((".json", ".svm"))]:
                meta = self.meta_db.get(arch, {})
                coche_bd = meta.get("coche")
                self.setups_cache.append({
                    "archivo": arch,
                    "ruta": os.path.join(ruta_c, arch),
                    "circuito": c,
                    "coche": normalizar_coche_texto(coche_bd) if coche_bd else self.extraer_coche_fallback(arch),
                    "creador": meta.get("creador") or extraer_creador_fallback(arch)
                })
        if not hasattr(self, "filtros_inicializados"):
            self.combo_circuitos.set("Todos los circuitos")
            self.combo_coches.set("Todos los coches")
            self.combo_creadores.set("Todos los creadores")
            self.filtros_inicializados = True
        self.aplicar_filtros_dinamicos()

    def aplicar_filtros_dinamicos(self, event=None):
        if not hasattr(self, "setups_cache"):
            return
        sel_circ, sel_coche, sel_creador = self.combo_circuitos.get(), self.combo_coches.get(), self.combo_creadores.get()
        circ_val, coche_val, creador_val, a_mostrar = set(), set(), set(), []
        for s in self.setups_cache:
            m_circ = sel_circ == "Todos los circuitos" or s["circuito"] == sel_circ
            m_coche = sel_coche == "Todos los coches" or s["coche"] == sel_coche
            m_cre = sel_creador == "Todos los creadores" or s["creador"] == sel_creador
            if m_coche and m_cre:
                circ_val.add(s["circuito"])
            if m_circ and m_cre:
                coche_val.add(s["coche"])
            if m_circ and m_coche:
                creador_val.add(s["creador"])
            if m_circ and m_coche and m_cre:
                a_mostrar.append(s)

        l_circ = ["Todos los circuitos"] + sorted(list(circ_val))
        l_co = ["Todos los coches"] + sorted(list(coche_val))
        l_cr = ["Todos los creadores"] + sorted(list(creador_val))
        self.combo_circuitos.configure(values=l_circ)
        self.combo_coches.configure(values=l_co)
        self.combo_creadores.configure(values=l_cr)
        if sel_circ not in l_circ:
            self.combo_circuitos.set("Todos los circuitos")
        if sel_coche not in l_co:
            self.combo_coches.set("Todos los coches")
        if sel_creador not in l_cr:
            self.combo_creadores.set("Todos los creadores")

        for w in self.frame_lista_setups.winfo_children():
            w.destroy()
        self.checkboxes_setups.clear()
        self.btn_seleccionar_todos.configure(text="☑️ Marcar")

        if not a_mostrar:
            ctk.CTkLabel(self.frame_lista_setups, text="No hay setups que coincidan con los filtros.", text_color="gray").pack(pady=20)
            return
        a_mostrar.sort(key=lambda x: x["archivo"])
        for s in a_mostrar:
            texto_chk = f"[{s['circuito']}] {s['archivo']}" if self.combo_circuitos.get() == "Todos los circuitos" else s["archivo"]
            chk = ctk.CTkCheckBox(self.frame_lista_setups, text=texto_chk, font=("Arial", 13), command=self.verificar_seleccion)
            chk.pack(anchor="w", pady=6, padx=10)
            self.checkboxes_setups.append((chk, s["ruta"], s["coche"]))
        self.verificar_seleccion()

    def toggle_seleccionar_todos(self):
        if not self.checkboxes_setups:
            return
        todos_marcados = all(chk.get() == 1 for chk, _, _ in self.checkboxes_setups)
        for chk, _, _ in self.checkboxes_setups:
            chk.deselect() if todos_marcados else chk.select()
        self.btn_seleccionar_todos.configure(text="☑️ Marcar" if todos_marcados else "🔳 Desmarcar")
        self.verificar_seleccion()

    def eliminar_setups(self):
        eliminados = 0
        for chk, ruta_archivo, _ in self.checkboxes_setups:
            if chk.get() == 1:
                try:
                    os.remove(ruta_archivo)
                    eliminados += 1
                except Exception:
                    pass
        if eliminados > 0:
            self.log(f"🗑️ Se han eliminado {eliminados} setups.")
            self.actualizar_lista_circuitos()

    def toggle_bot(self):
        if not self.ruta_destino:
            self.log("¡Error! Selecciona la carpeta LMU primero.")
            return
        self.tabview.set("📥 Descargas")
        if not self.bot_is_running:
            self.log("Conectando al servidor...")
            self.btn_iniciar.configure(state="disabled")
            asyncio.run_coroutine_threadsafe(self.conectar_telegram(), self.loop)
        else:
            self.log("Desconectando...")
            self.btn_iniciar.configure(state="disabled")
            asyncio.run_coroutine_threadsafe(self.desconectar_telegram(), self.loop)

    async def desconectar_telegram(self):
        if getattr(self, "app_lo_silencio", False):
            try:
                await self.client(UpdateNotifySettingsRequest(peer=BOT_USERNAME, settings=InputPeerNotifySettings(mute_until=0)))
            except Exception:
                pass
            self.app_lo_silencio = False
        await self.client.disconnect()
        self.after(0, self.restaurar_pantalla_inicio)

    async def conectar_telegram(self):
        await self.client.connect()
        if not await self.client.is_user_authorized():
            self.log("Se requiere iniciar sesión. Rellena los datos arriba.")
            self.after(0, self.mostrar_ui_telefono)
        else:
            await self.iniciar_escucha()

    def mostrar_ui_telefono(self):
        self.label_login.pack(pady=(10, 5))
        self.frame_login.pack(pady=5, padx=20, fill="x", after=self.frame_top)
        self.entry_phone.pack(pady=5)
        self.btn_phone.pack(pady=5)

    def pedir_codigo(self):
        t = self.entry_phone.get().strip()
        if not t:
            return
        self.btn_phone.configure(state="disabled")
        asyncio.run_coroutine_threadsafe(self.peticion_codigo_async(t), self.loop)

    async def peticion_codigo_async(self, telefono):
        try:
            await self.client.send_code_request(telefono)
            self.after(0, self.mostrar_ui_codigo)
        except Exception as e:
            self.log(f"Error: {e}")
            self.after(0, lambda: self.btn_phone.configure(state="normal"))

    def mostrar_ui_codigo(self):
        self.entry_phone.configure(state="disabled")
        self.entry_code.pack(pady=5)
        self.btn_code.pack(pady=5)

    def enviar_codigo(self):
        c, t = self.entry_code.get().strip(), self.entry_phone.get().strip()
        if not c:
            return
        self.btn_code.configure(state="disabled")
        asyncio.run_coroutine_threadsafe(self.login_async(t, c), self.loop)

    async def login_async(self, telefono, codigo):
        try:
            await self.client.sign_in(telefono, codigo)
            self.after(0, self.frame_login.pack_forget)
            await self.iniciar_escucha()
        except Exception as e:
            self.log(f"Código incorrecto: {e}")
            self.after(0, lambda: self.btn_code.configure(state="normal"))

    async def iniciar_escucha(self):
        self.bot_is_running = True
        self.ultimo_texto_menu = None
        self.descarga_en_curso = False
        self.subcarpeta_circuito = ""
        self.after(0, lambda: self.btn_iniciar.configure(text="Desconectar", fg_color="red", state="normal"))
        await asyncio.sleep(2)

        try:
            try:
                peer = await self.client.get_input_entity(BOT_USERNAME)
                actual_settings = await self.client(GetNotifySettingsRequest(peer=InputNotifyPeer(peer=peer)))
                ya_silenciado = getattr(actual_settings, "mute_until", None) and actual_settings.mute_until > datetime.datetime.now(datetime.timezone.utc)
                if not ya_silenciado:
                    await self.client(UpdateNotifySettingsRequest(peer=BOT_USERNAME, settings=InputPeerNotifySettings(mute_until=2147483647)))
                    self.app_lo_silencio = True
                else:
                    self.app_lo_silencio = False
            except Exception:
                pass
            await self.client.send_message(BOT_USERNAME, "/menu")
            await self.client.run_until_disconnected()
        except Exception:
            pass
        finally:
            self.bot_is_running = False
            self.log("Desconectado de forma segura.")
            self.after(0, self.restaurar_pantalla_inicio)

    def dibujar_interfaz_bot(self, texto_mensaje, botones_telegram):
        if getattr(self, "descarga_en_curso", False):
            return
        texto_limpio = texto_mensaje.lower().replace("*", "")
        texto_sin_formato = texto_mensaje.replace("*", "")

        if "@" in texto_limpio:
            pista_raw = texto_limpio.split("@")[-1]
            carpeta_detectada = obtener_carpeta_circuito(pista_raw)
            if carpeta_detectada:
                self.subcarpeta_circuito = carpeta_detectada

        if "setups by" in texto_limpio and botones_telegram:
            creador_detectado = ""
            for c in ["HYMO2", "HYMO", "CDA", "P1Doks", "GO", "Bober"]:
                if f"setups by {c.lower()}" in texto_limpio:
                    creador_detectado = c
                    break

            if creador_detectado and getattr(self, "ultimo_texto_menu", None) != texto_limpio:
                self.ultimo_texto_menu = texto_limpio
                botones_a_descargar, info_version, max_version = [], "", None
                if self.subcarpeta_circuito:
                    ruta_guardado_esperada = os.path.join(self.ruta_destino, self.subcarpeta_circuito)
                    if not os.path.exists(ruta_guardado_esperada):
                        ModernDialog(
                            self,
                            "Carpeta no encontrada",
                            f"La carpeta del circuito '{self.subcarpeta_circuito}' no existe en tu juego.\n\nGuarda un setup vacío en el juego primero.",
                            is_warning=True
                        ).get_input()
                        self.ultimo_texto_menu = None
                        return
                if creador_detectado in ["HYMO", "HYMO2", "GO", "Bober", "P1Doks"]:
                    versiones = {}
                    for fila in botones_telegram:
                        for boton_tl in fila:
                            if "back" in boton_tl.text.lower() or "main menu" in boton_tl.text.lower():
                                continue
                            v_tuple = extraer_version_archivo(boton_tl.text, creador_detectado)
                            if v_tuple:
                                versiones[boton_tl] = v_tuple
                    if versiones:
                        max_version = max(versiones.values())
                        botones_a_descargar = [btn for btn, v in versiones.items() if v == max_version]
                        info_version = f" (v{'.'.join(map(str, max_version)).replace('.0', '')})"
                    else:
                        botones_a_descargar = [
                            b for fila in botones_telegram for b in fila
                            if "back" not in b.text.lower() and "main menu" not in b.text.lower()
                        ]
                        info_version = " (Todos)"
                else:
                    botones_a_descargar = [
                        b for fila in botones_telegram for b in fila
                        if "back" not in b.text.lower() and "main menu" not in b.text.lower()
                    ]
                    info_version = " (Todos)"

                m_coche = re.search(r"by\s+[^\-—]+\s*[-—]\s*(.+?)\s*@", texto_sin_formato, re.IGNORECASE)
                coche_menu = m_coche.group(1).strip() if m_coche else None
                archivos_antiguos, archivos_actuales_exactos, descarga_omitida = [], [], False
                nombres_botones_norm = [self.limpiar_texto(b.text) for b in botones_a_descargar]

                if self.subcarpeta_circuito:
                    ruta_circuito = os.path.join(self.ruta_destino, self.subcarpeta_circuito)
                    if os.path.exists(ruta_circuito):
                        for f in [a for a in os.listdir(ruta_circuito) if a.endswith((".json", ".svm"))]:
                            if self.limpiar_texto(f.replace(".svm", "").replace(".json", "")) in nombres_botones_norm:
                                archivos_actuales_exactos.append(f)
                                continue
                            if max_version and coche_menu:
                                meta = self.meta_db.get(f, {})
                                c = normalizar_coche_texto(meta.get("coche") or self.extraer_coche_fallback(f))
                                cr = meta.get("creador") or extraer_creador_fallback(f)
                                if cr.lower() == creador_detectado.lower() and normalizar_coche_texto(coche_menu).lower() == c.lower():
                                    v_arch = extraer_version_archivo(f, creador_detectado)
                                    if v_arch and v_arch < max_version:
                                        archivos_antiguos.append(os.path.join(ruta_circuito, f))
                        if archivos_actuales_exactos:
                            if ModernDialog(
                                self,
                                "Setups ya descargados",
                                f"Ya tienes {len(archivos_actuales_exactos)} de estos setups en tu carpeta.\n\n¿Quieres omitir esta descarga para evitar duplicados?",
                                is_warning=False
                            ).get_input():
                                self.log(f"Omitida la descarga de {creador_detectado}.")
                                descarga_omitida = True
                if descarga_omitida:
                    for widget in self.frame_bot_pantalla.winfo_children():
                        widget.destroy()
                    ctk.CTkLabel(
                        self.frame_bot_pantalla,
                        text=f"⏭️ Descarga Omitida\n\nYa tienes los setups de {creador_detectado}{info_version}\n\nCircuito: {self.subcarpeta_circuito or 'Settings'}",
                        font=("Arial", 18, "bold"),
                        text_color="#e67e22"
                    ).pack(pady=(60, 20))
                    frame_nav = ctk.CTkFrame(self.frame_bot_pantalla, fg_color="transparent")
                    frame_nav.pack(pady=30)
                    for fila in botones_telegram:
                        for boton_tl in fila:
                            if "back" in boton_tl.text.lower() or "main menu" in boton_tl.text.lower():
                                def crear_comando(btn=boton_tl):
                                    async def click_seguro():
                                        self.ultimo_texto_menu = None
                                        await asyncio.sleep(1.0)
                                        await btn.click()
                                    return lambda: asyncio.run_coroutine_threadsafe(click_seguro(), self.loop)
                                ctk.CTkButton(frame_nav, text=boton_tl.text, command=crear_comando(), width=150, height=40, fg_color="#4a4a4a").pack(side="left", padx=10)
                    return

                if botones_a_descargar and archivos_antiguos:
                    if ModernDialog(
                        self,
                        "Setups antiguos detectados",
                        f"Se han encontrado {len(archivos_antiguos)} setups antiguos de {creador_detectado}.\n\n¿Deseas eliminarlos antes de descargar la nueva versión {info_version.strip()}?",
                        is_warning=True
                    ).get_input():
                        for arch in archivos_antiguos:
                            try:
                                os.remove(arch)
                            except Exception:
                                pass
                        self.log(f"🗑️ Se han eliminado {len(archivos_antiguos)} setups antiguos.")
                        self.actualizar_lista_circuitos()

                if botones_a_descargar:
                    for widget in self.frame_bot_pantalla.winfo_children():
                        widget.destroy()
                    lbl_descargando = ctk.CTkLabel(
                        self.frame_bot_pantalla,
                        text=f"📥 Descargando {len(botones_a_descargar)} setups de {creador_detectado}{info_version}\n\nCircuito: {self.subcarpeta_circuito or 'Settings'}",
                        font=("Arial", 18, "bold"),
                        text_color="#3498db"
                    )
                    lbl_descargando.pack(pady=(60, 10))
                    self.progressbar = ctk.CTkProgressBar(self.frame_bot_pantalla, width=400, height=15)
                    self.progressbar.pack(pady=20)
                    self.progressbar.set(0)
                    frame_nav = ctk.CTkFrame(self.frame_bot_pantalla, fg_color="transparent")
                    frame_nav.pack(pady=30)
                    for fila in botones_telegram:
                        for boton_tl in fila:
                            if "back" in boton_tl.text.lower() or "main menu" in boton_tl.text.lower():
                                def crear_comando(btn=boton_tl):
                                    async def click_seguro():
                                        if getattr(self, "descarga_en_curso", False):
                                            return
                                        self.ultimo_texto_menu = None
                                        await asyncio.sleep(1.0)
                                        await btn.click()
                                    return lambda: asyncio.run_coroutine_threadsafe(click_seguro(), self.loop)
                                ctk.CTkButton(frame_nav, text=boton_tl.text, command=crear_comando(), width=150, height=40, fg_color="#4a4a4a").pack(side="left", padx=10)
                    self.log(f"Descarga masiva iniciada en /{self.subcarpeta_circuito or 'Settings'}.")

                    async def auto_descarga():
                        self.descarga_en_curso = True
                        try:
                            total = len(botones_a_descargar)
                            for i, btn in enumerate(botones_a_descargar, 1):
                                await btn.click()
                                await asyncio.sleep(3.5)
                                self.after(0, lambda v=i / total: self.progressbar.set(v))
                            self.log("✓ Lote completado con éxito.")
                            self.after(0, self.actualizar_lista_circuitos)
                            self.after(
                                0,
                                lambda: lbl_descargando.configure(
                                    text=f"✅ ¡Descarga completada!\n\nSe han guardado {len(botones_a_descargar)} setups de {creador_detectado}{info_version}",
                                    text_color="#2ecc71"
                                )
                            )
                        finally:
                            self.descarga_en_curso = False
                    asyncio.run_coroutine_threadsafe(auto_descarga(), self.loop)
            if botones_a_descargar:
                return

        boton_get_setup = next((b for fila in (botones_telegram or []) for b in fila if "get a setup" in b.text.lower()), None)
        if boton_get_setup:
            async def auto_click_inicio():
                await asyncio.sleep(1.5)
                await boton_get_setup.click()
            asyncio.run_coroutine_threadsafe(auto_click_inicio(), self.loop)
            return

        for widget in self.frame_bot_pantalla.winfo_children():
            widget.destroy()
        if "setups by" not in texto_limpio:
            self.ultimo_texto_menu = None
        texto_mostrar = texto_mensaje.replace("**", "").replace("__", "").strip()
        match_step = re.search(r"(?i)step\s+(\d+)/(\d+)", texto_mostrar)
        if match_step:
            paso_actual, paso_total = int(match_step.group(1)), int(match_step.group(2))
            texto_mostrar = re.sub(r"(?i)step\s+\d+/\d+\.?\s*", "", texto_mostrar).strip()
            ctk.CTkLabel(
                self.frame_bot_pantalla,
                text=f"📍 Paso {paso_actual} de {paso_total}",
                font=("Arial", 16, "bold"),
                text_color="#f39c12"
            ).pack(pady=(15, 5))
            prog_nav = ctk.CTkProgressBar(self.frame_bot_pantalla, width=250, height=8, progress_color="#f39c12")
            prog_nav.pack(pady=(0, 15))
            prog_nav.set(paso_actual / paso_total)
        if texto_mostrar:
            ctk.CTkLabel(self.frame_bot_pantalla, text=texto_mostrar, justify="center", wraplength=500, font=("Arial", 15)).pack(pady=(5, 25))
        if botones_telegram:
            for fila in botones_telegram:
                frame_fila = ctk.CTkFrame(self.frame_bot_pantalla, fg_color="transparent")
                frame_fila.pack(pady=4)
                for boton_tl in fila:
                    es_nav = "back" in boton_tl.text.lower() or "main menu" in boton_tl.text.lower()

                    def crear_comando(btn=boton_tl, is_nav=es_nav):
                        async def click_seguro():
                            if getattr(self, "descarga_en_curso", False):
                                return
                            if is_nav:
                                self.ultimo_texto_menu = None
                            await asyncio.sleep(1.5)
                            await btn.click()
                        return lambda: asyncio.run_coroutine_threadsafe(click_seguro(), self.loop)

                    btn_color, btn_hover = ("#4a4a4a", "#333333") if es_nav else ("#1f538d", "#14375e")
                    ctk.CTkButton(
                        frame_fila,
                        text=boton_tl.text,
                        command=crear_comando(),
                        width=220,
                        height=40,
                        fg_color=btn_color,
                        hover_color=btn_hover,
                        font=("Arial", 13, "bold")
                    ).pack(side="left", padx=6)

    async def handler_mensajes(self, event):
        mensaje = event.message
        if mensaje.media and hasattr(mensaje, "file") and mensaje.file:
            nombre = mensaje.file.name or "setup_desconocido.json"
            texto_archivo = mensaje.text or ""
            meta_coche = (re.search(r"🏎️\s*([^\n]+)", texto_archivo) or type("obj", (object,), {"group": lambda self, x: None})()).group(1)
            meta_circuito = (re.search(r"📍\s*([^\n]+)", texto_archivo) or type("obj", (object,), {"group": lambda self, x: None})()).group(1)
            meta_creador = (re.search(r"👨‍🔧\s*([^\n]+)", texto_archivo) or type("obj", (object,), {"group": lambda self, x: None})()).group(1)
            meta_carpeta = (re.search(r"Settings\\([^\\]+)\\", texto_archivo) or type("obj", (object,), {"group": lambda self, x: None})()).group(1)
            coche_limpio_bd = normalizar_coche_texto(meta_coche) if meta_coche else normalizar_coche_texto(nombre)
            carpeta_final = meta_carpeta.strip() if meta_carpeta else self.subcarpeta_circuito
            ruta_guardado = os.path.join(self.ruta_destino, carpeta_final) if carpeta_final else self.ruta_destino
            if carpeta_final and not os.path.exists(ruta_guardado):
                return
            await event.download_media(file=os.path.join(ruta_guardado, nombre))
            if meta_coche or meta_creador:
                meta_file = os.path.join(self.ruta_destino, "lmu_setups_db.json")
                db = {}
                if os.path.exists(meta_file):
                    try:
                        with open(meta_file, "r", encoding="utf-8") as f:
                            db = json.load(f)
                    except Exception:
                        pass
                db[nombre] = {
                    "coche": coche_limpio_bd,
                    "circuito": meta_circuito.strip() if meta_circuito else carpeta_final,
                    "creador": meta_creador.strip() if meta_creador else extraer_creador_fallback(nombre)
                }
                with open(meta_file, "w", encoding="utf-8") as f:
                    json.dump(db, f, indent=4)
            if not getattr(self, "descarga_en_curso", False):
                self.log(f"✓ {nombre} guardado en /{carpeta_final or 'Settings'}.")
                self.after(0, self.actualizar_lista_circuitos)
            return
        self.after(
            0,
            lambda txt=mensaje.text or "[Mensaje sin texto]", btns=getattr(mensaje, "buttons", None): self.dibujar_interfaz_bot(txt, btns)
        )


if __name__ == "__main__":
    app = LMUApp()
    app.mainloop()