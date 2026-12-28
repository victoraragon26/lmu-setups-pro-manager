import os
import sys
import re
import json
import asyncio
import threading
import datetime
import urllib.request
import webbrowser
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
from lmu_calendar import (
    es_mensaje_calendario,
    parsear_calendario_semanal,
    guardar_cache_calendario,
    cargar_cache_calendario,
    buscar_boton_clase,
    buscar_boton_coche,
    buscar_boton_circuito,
)
from ui_widgets import (
    BG_APP,
    BG_SURFACE,
    BG_SURFACE_ALT,
    BG_INPUT,
    BORDER_SUBTLE,
    BORDER_ACCENT,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    TEXT_MUTED,
    ACCENT_PRIMARY,
    ACCENT_PRIMARY_HOVER,
    ACCENT_SUCCESS,
    ACCENT_SUCCESS_HOVER,
    ACCENT_WARNING,
    ACCENT_DANGER,
    ACCENT_DANGER_HOVER,
    ACCENT_INFO,
    BTN_NEUTRAL,
    BTN_NEUTRAL_HOVER,
    ModernDialog,
    SmoothScrollableFrame,
    ui_font,
)
from ui_strategy import StrategyTab
from ui_comparator import SetupComparatorView
from ui_calendar import CalendarTab

# --- 1. CONFIGURACIÓN ---
from credentials import API_ID, API_HASH, BOT_USERNAME

CARPETA_APP = os.path.join(os.getenv("APPDATA"), "LMU Setups Pro Manager")
os.makedirs(CARPETA_APP, exist_ok=True)
CONFIG_FILE = os.path.join(CARPETA_APP, "config.json")
CALENDAR_CACHE_FILE = os.path.join(CARPETA_APP, "calendar_cache.json")
APP_VERSION = "0.3.0"

GITHUB_VERSION_URL = "https://raw.githubusercontent.com/victoraragon26/lmu-setups-pro-manager/main/config/version.json"
GITHUB_RELEASES_URL = "https://github.com/victoraragon26/lmu-setups-pro-manager/releases"

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    return os.path.join(base_path, relative_path)


class LMUApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"LMU Setups Pro Manager (v{APP_VERSION})")
        self.geometry("1040x880")
        self.minsize(920, 720)
        self.configure(fg_color=BG_APP)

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
        self.setups_cache = []
        self.meta_db = {}
        self.app_lo_silencio = False
        self._scan_gen = 0
        self._render_gen = 0
        self._search_after_id = None
        self._log_visible = True
        self._pending_calendar_fetch = False
        self._auto_nav_target = None

        ruta_sesion = os.path.join(CARPETA_APP, "mi_sesion_lmu")
        self.client = TelegramClient(ruta_sesion, API_ID, API_HASH)

        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self.start_async_loop, daemon=True).start()
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        # --- CABECERA MODERNA ---
        self.frame_top = ctk.CTkFrame(
            self,
            fg_color=BG_SURFACE,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_SUBTLE
        )
        self.frame_top.pack(pady=(12, 8), fill="x", padx=16)

        brand_box = ctk.CTkFrame(self.frame_top, fg_color="transparent")
        brand_box.pack(side="left", padx=(14, 10), pady=10)
        ctk.CTkLabel(
            brand_box,
            text="LMU Setups Pro",
            font=ui_font(16, "bold"),
            text_color=TEXT_PRIMARY
        ).pack(side="left")
        ctk.CTkLabel(
            brand_box,
            text=f"v{APP_VERSION}",
            font=ui_font(11, "bold", mono=True),
            text_color=ACCENT_INFO,
            fg_color=BG_SURFACE_ALT,
            corner_radius=6,
            padx=8,
            pady=2
        ).pack(side="left", padx=(8, 0))

        path_box = ctk.CTkFrame(self.frame_top, fg_color="transparent")
        path_box.pack(side="left", fill="x", expand=True, padx=10, pady=10)
        self.btn_carpeta = ctk.CTkButton(
            path_box,
            text="Carpeta LMU",
            command=self.seleccionar_carpeta,
            width=116,
            height=32,
            corner_radius=8,
            fg_color=BTN_NEUTRAL,
            hover_color=BTN_NEUTRAL_HOVER,
            text_color=TEXT_PRIMARY,
            font=ui_font(12, "bold")
        )
        self.btn_carpeta.pack(side="left", padx=(0, 8))

        self.label_ruta = ctk.CTkLabel(
            path_box,
            text="Ruta no seleccionada",
            text_color=TEXT_MUTED,
            fg_color=BG_INPUT,
            corner_radius=8,
            padx=10,
            pady=5,
            anchor="w",
            font=ui_font(11, mono=True)
        )
        self.label_ruta.pack(side="left", fill="x", expand=True)

        conn_box = ctk.CTkFrame(self.frame_top, fg_color="transparent")
        conn_box.pack(side="right", padx=(10, 14), pady=10)
        self.lbl_estado_bot = ctk.CTkLabel(
            conn_box,
            text="Desconectado",
            font=ui_font(11, "bold"),
            text_color=TEXT_MUTED,
            fg_color=BG_SURFACE_ALT,
            corner_radius=6,
            padx=10,
            pady=4
        )
        self.lbl_estado_bot.pack(side="left", padx=(0, 8))

        self.btn_iniciar = ctk.CTkButton(
            conn_box,
            text="Conectar al Bot",
            fg_color=ACCENT_SUCCESS,
            hover_color=ACCENT_SUCCESS_HOVER,
            text_color=TEXT_PRIMARY,
            font=ui_font(12, "bold"),
            command=self.toggle_bot,
            width=132,
            height=32,
            corner_radius=8
        )
        self.btn_iniciar.pack(side="left")

        # --- LOGIN INLINE ---
        self.frame_login = ctk.CTkFrame(
            self,
            fg_color=BG_SURFACE,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_ACCENT
        )
        self.label_login = ctk.CTkLabel(
            self.frame_login,
            text="Inicia sesión en Telegram:",
            font=ui_font(13, "bold"),
            text_color=TEXT_PRIMARY
        )
        self.entry_phone = ctk.CTkEntry(
            self.frame_login,
            placeholder_text="Teléfono (ej: +34...)",
            width=210,
            height=32,
            fg_color=BG_INPUT,
            border_color=BORDER_ACCENT,
            font=ui_font(12)
        )
        self.entry_phone.bind("<Return>", lambda e: self.pedir_codigo())
        self.btn_phone = ctk.CTkButton(
            self.frame_login,
            text="Enviar Código",
            height=32,
            corner_radius=8,
            fg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_HOVER,
            font=ui_font(12, "bold"),
            command=self.pedir_codigo
        )
        self.entry_code = ctk.CTkEntry(
            self.frame_login,
            placeholder_text="Código SMS/Telegram",
            width=190,
            height=32,
            fg_color=BG_INPUT,
            border_color=BORDER_ACCENT,
            font=ui_font(12)
        )
        self.entry_code.bind("<Return>", lambda e: self.enviar_codigo())
        self.btn_code = ctk.CTkButton(
            self.frame_login,
            text="Iniciar Sesión",
            height=32,
            corner_radius=8,
            fg_color=ACCENT_SUCCESS,
            hover_color=ACCENT_SUCCESS_HOVER,
            font=ui_font(12, "bold"),
            command=self.enviar_codigo
        )

        # --- TABS PRINCIPALES ---
        self.tabview = ctk.CTkTabview(
            self,
            fg_color=BG_SURFACE,
            border_width=1,
            border_color=BORDER_SUBTLE,
            corner_radius=12,
            segmented_button_fg_color=BG_APP,
            segmented_button_selected_color=ACCENT_PRIMARY,
            segmented_button_selected_hover_color=ACCENT_PRIMARY_HOVER,
            segmented_button_unselected_color=BG_SURFACE_ALT,
            segmented_button_unselected_hover_color=BTN_NEUTRAL_HOVER,
            text_color=TEXT_PRIMARY
        )
        self.tabview.pack(pady=(0, 8), padx=16, fill="both", expand=True)
        self.tab_descargas = self.tabview.add("Descargas")
        self.tab_gestor = self.tabview.add("Gestor de Setups")
        self.tab_calendario = self.tabview.add("Calendario")
        self.tab_estrategia = self.tabview.add("Estrategia y Stints")

        # 1. PESTAÑA DESCARGAS
        self.frame_bot_pantalla = SmoothScrollableFrame(
            self.tab_descargas,
            fg_color=BG_APP,
            corner_radius=10,
            scroll_speed=5
        )
        self.frame_bot_pantalla.pack(pady=6, padx=6, fill="both", expand=True)
        self._mostrar_estado_inicial_descargas()

        # 2. PESTAÑA GESTOR
        self.top_gestor = ctk.CTkFrame(
            self.tab_gestor,
            fg_color=BG_SURFACE_ALT,
            corner_radius=10,
            border_width=1,
            border_color=BORDER_SUBTLE
        )
        self.top_gestor.pack(fill="x", pady=(6, 6), padx=6)

        try:
            icon_refresh = ctk.CTkImage(Image.open(resource_path("assets/refresh.png")), size=(16, 16))
            icon_trash = ctk.CTkImage(Image.open(resource_path("assets/trash.png")), size=(16, 16))
        except Exception:
            icon_refresh, icon_trash = None, None

        filtros_row = ctk.CTkFrame(self.top_gestor, fg_color="transparent")
        filtros_row.pack(fill="x", padx=10, pady=(10, 6))

        self.btn_refresh = ctk.CTkButton(
            filtros_row,
            text="" if icon_refresh else "Refrescar",
            image=icon_refresh,
            command=self.actualizar_lista_circuitos,
            width=36 if icon_refresh else 80,
            height=30,
            corner_radius=8,
            fg_color=BTN_NEUTRAL,
            hover_color=BTN_NEUTRAL_HOVER
        )
        self.btn_refresh.pack(side="left", padx=(0, 6))

        self.entry_buscar = ctk.CTkEntry(
            filtros_row,
            placeholder_text="Buscar setup...",
            height=30,
            fg_color=BG_INPUT,
            border_color=BORDER_ACCENT,
            corner_radius=8,
            font=ui_font(12),
            text_color=TEXT_PRIMARY
        )
        self.entry_buscar.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry_buscar.bind("<KeyRelease>", self._on_search_change)

        opt_gestor_style = {
            "fg_color": BG_INPUT,
            "button_color": BORDER_ACCENT,
            "button_hover_color": BTN_NEUTRAL_HOVER,
            "dropdown_fg_color": BG_SURFACE_ALT,
            "dropdown_hover_color": ACCENT_PRIMARY,
            "text_color": TEXT_PRIMARY,
            "font": ui_font(12),
            "corner_radius": 8,
            "height": 30,
        }

        self.combo_circuitos = ctk.CTkOptionMenu(
            filtros_row,
            values=["Todos los circuitos"],
            command=self.aplicar_filtros_dinamicos,
            width=165,
            **opt_gestor_style
        )
        self.combo_circuitos.pack(side="left", padx=3)
        self.combo_coches = ctk.CTkOptionMenu(
            filtros_row,
            values=["Todos los coches"],
            command=self.aplicar_filtros_dinamicos,
            width=175,
            **opt_gestor_style
        )
        self.combo_coches.pack(side="left", padx=3)
        self.combo_creadores = ctk.CTkOptionMenu(
            filtros_row,
            values=["Todos los creadores"],
            command=self.aplicar_filtros_dinamicos,
            width=165,
            **opt_gestor_style
        )
        self.combo_creadores.pack(side="left", padx=(3, 0))

        acciones_row = ctk.CTkFrame(self.top_gestor, fg_color="transparent")
        acciones_row.pack(fill="x", padx=10, pady=(0, 10))

        self.lbl_conteo_setups = ctk.CTkLabel(
            acciones_row,
            text="0 setups",
            font=ui_font(11, "bold"),
            text_color=TEXT_SECONDARY
        )
        self.lbl_conteo_setups.pack(side="left", padx=(2, 10))

        self.lbl_seleccion = ctk.CTkLabel(
            acciones_row,
            text="0 seleccionados",
            font=ui_font(11, "bold"),
            text_color=TEXT_MUTED,
            fg_color=BG_SURFACE,
            corner_radius=6,
            padx=8,
            pady=2
        )
        self.lbl_seleccion.pack(side="left")

        self.btn_eliminar = ctk.CTkButton(
            acciones_row,
            text="" if icon_trash else "Eliminar",
            image=icon_trash,
            fg_color=ACCENT_DANGER,
            hover_color=ACCENT_DANGER_HOVER,
            command=self.eliminar_setups,
            width=36 if icon_trash else 80,
            height=30,
            corner_radius=8
        )
        self.btn_eliminar.pack(side="right", padx=(6, 0))

        self.btn_comparar = ctk.CTkButton(
            acciones_row,
            text="Comparar (0/2)",
            command=self.abrir_comparador_visual,
            width=130,
            height=30,
            corner_radius=8,
            fg_color=BTN_NEUTRAL,
            hover_color=BTN_NEUTRAL_HOVER,
            font=ui_font(12, "bold"),
            state="disabled"
        )
        self.btn_comparar.pack(side="right", padx=4)

        self.btn_seleccionar_todos = ctk.CTkButton(
            acciones_row,
            text="Marcar todos",
            command=self.toggle_seleccionar_todos,
            width=110,
            height=30,
            corner_radius=8,
            fg_color=BTN_NEUTRAL,
            hover_color=BTN_NEUTRAL_HOVER,
            text_color=TEXT_PRIMARY,
            font=ui_font(12, "bold")
        )
        self.btn_seleccionar_todos.pack(side="right", padx=4)

        self.frame_lista_setups = SmoothScrollableFrame(
            self.tab_gestor,
            fg_color=BG_APP,
            corner_radius=10,
            scroll_speed=5
        )
        self.frame_lista_setups.pack(fill="both", expand=True, pady=(0, 6), padx=6)

        # 3. PESTAÑA CALENDARIO SEMANAL (Módulo externo)
        self.calendar_tab = CalendarTab(
            self.tab_calendario,
            on_refresh=self.solicitar_actualizacion_calendario,
            on_download=self.iniciar_descarga_desde_calendario
        )
        self.calendar_tab.pack(fill="both", expand=True)
        self.calendar_tab.cargar_datos(cargar_cache_calendario(CALENDAR_CACHE_FILE))

        # 4. PESTAÑA ESTRATEGIA Y STINTS (Módulo externo)
        self.strategy_tab = StrategyTab(
            self.tab_estrategia,
            engineer=self.engineer,
            pit_times=self.analyzer.config_manager.pit_times
        )
        self.strategy_tab.pack(fill="both", expand=True)

        # --- REGISTRO DE ACTIVIDAD COMPACTO ---
        self.frame_log = ctk.CTkFrame(
            self,
            fg_color=BG_SURFACE,
            corner_radius=10,
            border_width=1,
            border_color=BORDER_SUBTLE
        )
        self.frame_log.pack(pady=(0, 12), padx=16, fill="x")

        log_hdr = ctk.CTkFrame(self.frame_log, fg_color="transparent")
        log_hdr.pack(fill="x", padx=10, pady=(6, 2))
        ctk.CTkLabel(
            log_hdr,
            text="REGISTRO DE ACTIVIDAD",
            font=ui_font(10, "bold"),
            text_color=TEXT_MUTED
        ).pack(side="left")
        self.btn_toggle_log = ctk.CTkButton(
            log_hdr,
            text="Ocultar",
            width=64,
            height=22,
            corner_radius=6,
            fg_color=BG_SURFACE_ALT,
            hover_color=BTN_NEUTRAL_HOVER,
            text_color=TEXT_SECONDARY,
            font=ui_font(10, "bold"),
            command=self._toggle_log
        )
        self.btn_toggle_log.pack(side="right")

        self.textbox_log = ctk.CTkTextbox(
            self.frame_log,
            height=70,
            state="disabled",
            fg_color=BG_INPUT,
            text_color=TEXT_SECONDARY,
            font=ui_font(11, mono=True),
            corner_radius=8
        )
        self.textbox_log.pack(pady=(2, 8), padx=10, fill="x")

        self.client.add_event_handler(self.handler_mensajes, events.NewMessage(chats=BOT_USERNAME))
        self.client.add_event_handler(self.handler_mensajes, events.MessageEdited(chats=BOT_USERNAME))
        self.cargar_ruta_guardada()
        self.after(2000, self.verificar_actualizaciones)

    def _mostrar_estado_inicial_descargas(self):
        for widget in self.frame_bot_pantalla.winfo_children():
            widget.destroy()
        card = ctk.CTkFrame(
            self.frame_bot_pantalla,
            fg_color=BG_SURFACE,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_SUBTLE
        )
        card.pack(pady=40, padx=40, fill="x")

        ruta_ok = bool(self.ruta_destino and os.path.exists(self.ruta_destino))
        titulo = "Carpeta LMU lista" if ruta_ok else "Configura tu carpeta de Le Mans Ultimate"
        subtitulo = (
            "Pulsa 'Conectar al Bot' en la barra superior para abrir el menú de descarga."
            if ruta_ok
            else "Selecciona tu carpeta de LMU (o UserData/player/Settings) y conecta al bot para descargar setups."
        )
        color_titulo = ACCENT_SUCCESS if ruta_ok else TEXT_PRIMARY

        ctk.CTkLabel(card, text=titulo, font=ui_font(16, "bold"), text_color=color_titulo).pack(pady=(24, 6), padx=20)
        self.label_info = ctk.CTkLabel(
            card,
            text=subtitulo,
            text_color=TEXT_SECONDARY,
            font=ui_font(13),
            wraplength=560,
            justify="center"
        )
        self.label_info.pack(pady=(0, 24), padx=20)

    def _toggle_log(self):
        if self._log_visible:
            self.textbox_log.pack_forget()
            self.btn_toggle_log.configure(text="Mostrar")
            self._log_visible = False
        else:
            self.textbox_log.pack(pady=(2, 8), padx=10, fill="x")
            self.btn_toggle_log.configure(text="Ocultar")
            self._log_visible = True

    def _set_estado_bot(self, texto, color):
        self.lbl_estado_bot.configure(text=texto, text_color=color)

    # --- LÓGICA DE INTERFAZ GENERAL ---
    def verificar_seleccion(self):
        marcados = sum(1 for chk, _, _ in self.checkboxes_setups if chk.get() == 1)
        self.lbl_seleccion.configure(
            text=f"{marcados} seleccionado{'s' if marcados != 1 else ''}",
            text_color=ACCENT_INFO if marcados > 0 else TEXT_MUTED
        )
        if marcados == 2:
            self.btn_comparar.configure(
                state="normal",
                text="Comparar (2/2)",
                fg_color=ACCENT_WARNING,
                hover_color="#d97706",
                text_color="#0f1117"
            )
        else:
            self.btn_comparar.configure(
                state="disabled",
                text=f"Comparar ({marcados}/2)",
                fg_color=BTN_NEUTRAL,
                hover_color=BTN_NEUTRAL_HOVER,
                text_color=TEXT_MUTED
            )

    def abrir_comparador_visual(self):
        seleccionados = [(ruta, coche) for chk, ruta, coche in self.checkboxes_setups if chk.get() == 1]
        if len(seleccionados) != 2:
            return

        ruta_base, coche_base = seleccionados[0]
        ruta_nuevo, _ = seleccionados[1]

        self.frame_top.pack_forget()
        self.tabview.pack_forget()
        self.frame_log.pack_forget()

        self.frame_comparador = SetupComparatorView(
            self,
            analyzer=self.analyzer,
            ruta_base=ruta_base,
            ruta_nuevo=ruta_nuevo,
            coche_base=coche_base,
            on_close=self.cerrar_comparador
        )
        self.frame_comparador.pack(fill="both", expand=True, padx=16, pady=12)

    def cerrar_comparador(self):
        if hasattr(self, "frame_comparador"):
            self.frame_comparador.destroy()
            delattr(self, "frame_comparador")
        self.frame_top.pack(pady=(12, 8), fill="x", padx=16)
        self.tabview.pack(pady=(0, 8), padx=16, fill="both", expand=True)
        self.frame_log.pack(pady=(0, 12), padx=16, fill="x")

    @staticmethod
    def _parse_version(version_str):
        parts = [int(p) for p in re.findall(r"\d+", str(version_str))]
        while len(parts) > 1 and parts[-1] == 0:
            parts.pop()
        return tuple(parts)

    def verificar_actualizaciones(self):
        def check():
            try:
                if "TU_USUARIO" in GITHUB_VERSION_URL:
                    return
                cache_buster = int(datetime.datetime.now().timestamp())
                url_check = f"{GITHUB_VERSION_URL}?t={cache_buster}"
                req = urllib.request.Request(
                    url_check,
                    headers={
                        "User-Agent": "Mozilla/5.0",
                        "Cache-Control": "no-cache",
                        "Pragma": "no-cache",
                    },
                )
                with urllib.request.urlopen(req, timeout=5) as response:
                    data = json.loads(response.read().decode("utf-8"))
                    version_remota = str(data.get("version", APP_VERSION)).strip()
                    url_descarga = data.get("url", GITHUB_RELEASES_URL)
                    v_remota = self._parse_version(version_remota)
                    v_local = self._parse_version(APP_VERSION)
                    if v_remota and v_remota > v_local:
                        self._safe_after(lambda v=version_remota, u=url_descarga: self.mostrar_aviso_actualizacion(v, u))
            except Exception as e:
                self.log(f"[AVISO] Error buscando actualizaciones: {e}")
        threading.Thread(target=check, daemon=True).start()

    def _safe_after(self, callback):
        try:
            if self.winfo_exists():
                self.after(0, callback)
        except Exception:
            pass

    def mostrar_aviso_actualizacion(self, version_remota, url_descarga):
        res = ModernDialog(
            self,
            "Actualización disponible",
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
            if not self.winfo_exists():
                return
            self.textbox_log.configure(state="normal")
            self.textbox_log.insert("end", mensaje + "\n")
            self.textbox_log.see("end")
            self.textbox_log.configure(state="disabled")
        self._safe_after(actualizar_texto)

    def limpiar_texto(self, texto):
        return re.sub(r"[^\w\s\.-]", "", texto).strip().lower()

    def on_closing(self):
        if self.bot_is_running or getattr(self, "app_lo_silencio", False):
            self.attributes("-alpha", 0.85)
            self.title("Cerrando aplicación y restaurando configuraciones...")
            self.log("Apagado seguro en curso. Restaurando notificaciones...")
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
        self._set_estado_bot("Desconectado", TEXT_MUTED)
        self._pending_calendar_fetch = False
        self._auto_nav_target = None
        if hasattr(self, "calendar_tab"):
            self.calendar_tab.set_actualizando(False)
        self.btn_iniciar.configure(
            text="Conectar al Bot",
            fg_color=ACCENT_SUCCESS,
            hover_color=ACCENT_SUCCESS_HOVER,
            state="normal"
        )
        self.tabview.set("Descargas")
        self._mostrar_estado_inicial_descargas()

    def solicitar_actualizacion_calendario(self):
        if not self.ruta_destino:
            self.log("[ERROR] Selecciona la carpeta LMU primero.")
            return
        self._pending_calendar_fetch = True
        self._auto_nav_target = None
        self.calendar_tab.set_actualizando(True)
        if self.bot_is_running:
            self.log("Solicitando carreras de la semana al bot...")
            asyncio.run_coroutine_threadsafe(
                self.client.send_message(BOT_USERNAME, "/menu"), self.loop
            )
        else:
            self.log("Conectando al bot para obtener el calendario semanal...")
            self.toggle_bot()

    def iniciar_descarga_desde_calendario(self, carrera, clase=None):
        if not self.ruta_destino:
            self.log("[ERROR] Selecciona la carpeta LMU primero.")
            return
        self._pending_calendar_fetch = False
        self.calendar_tab.set_actualizando(False)
        self.ultimo_texto_menu = None
        coche_objetivo = carrera.get("coche") or (carrera.get("coches_por_clase") or {}).get(clase)
        self._auto_nav_target = {
            "clase": clase,
            "coche": coche_objetivo,
            "circuito": carrera.get("circuito", ""),
            "carpeta": carrera.get("carpeta_circuito", ""),
            "paso_clase": False,
            "paso_coche": False,
            "paso_circuito": False,
        }
        etiqueta = f"{clase or 'Cualquier clase'}"
        if coche_objetivo:
            etiqueta += f" / {coche_objetivo}"
        self.log(f"Navegando en el bot: {etiqueta} -> {carrera.get('circuito', '')}...")
        self.tabview.set("Descargas")
        if self.bot_is_running:
            asyncio.run_coroutine_threadsafe(
                self.client.send_message(BOT_USERNAME, "/menu"), self.loop
            )
        else:
            self.toggle_bot()

    def cargar_ruta_guardada(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    config = json.load(f)
                if "ruta_setups" in config and os.path.exists(config["ruta_setups"]):
                    self.ruta_destino = config["ruta_setups"]
                    self.label_ruta.configure(
                        text=".../" + "/".join(self.ruta_destino.replace("\\", "/").split("/")[-4:]),
                        text_color=TEXT_PRIMARY
                    )
                    self._mostrar_estado_inicial_descargas()
                    self.log("Ruta cargada. Escaneando setups en segundo plano...")
                    self.actualizar_lista_circuitos()
            except Exception:
                pass

    def seleccionar_carpeta(self):
        ruta_base = filedialog.askdirectory(title="Selecciona la raíz de Le Mans Ultimate")
        if ruta_base:
            ruta_final = ruta_base if "UserData" in ruta_base else os.path.join(ruta_base, "UserData", "player", "Settings")
            if not os.path.exists(ruta_final):
                self.log(f"[AVISO] La carpeta {ruta_final} no existe en este directorio.")
                return
            self.ruta_destino = ruta_final
            self.label_ruta.configure(
                text=".../" + "/".join(self.ruta_destino.replace("\\", "/").split("/")[-4:]),
                text_color=TEXT_PRIMARY
            )
            self._mostrar_estado_inicial_descargas()
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump({"ruta_setups": ruta_final}, f)
            self.log("Ruta configurada. Cargando lista de setups...")
            self.actualizar_lista_circuitos()

    def actualizar_lista_circuitos(self):
        if not self.ruta_destino or not os.path.exists(self.ruta_destino):
            return
        self._scan_gen += 1
        scan_id = self._scan_gen
        ruta_destino = self.ruta_destino

        def escanear():
            meta_file = os.path.join(ruta_destino, "lmu_setups_db.json")
            meta_db = {}
            if os.path.exists(meta_file):
                try:
                    with open(meta_file, "r", encoding="utf-8") as f:
                        meta_db = json.load(f)
                except Exception:
                    pass
            cache = []
            try:
                carpetas = [
                    d for d in os.listdir(ruta_destino)
                    if os.path.isdir(os.path.join(ruta_destino, d)) and "sala de exposici" not in d.lower()
                ]
            except Exception:
                carpetas = []
            for c in carpetas:
                ruta_c = os.path.join(ruta_destino, c)
                try:
                    archivos = [
                        f for f in os.listdir(ruta_c)
                        if os.path.isfile(os.path.join(ruta_c, f)) and f.endswith((".json", ".svm"))
                    ]
                except Exception:
                    continue
                for arch in archivos:
                    meta = meta_db.get(arch, {})
                    coche_bd = meta.get("coche")
                    cache.append({
                        "archivo": arch,
                        "ruta": os.path.join(ruta_c, arch),
                        "circuito": c,
                        "coche": normalizar_coche_texto(coche_bd) if coche_bd else self.extraer_coche_fallback(arch),
                        "creador": meta.get("creador") or extraer_creador_fallback(arch)
                    })

            def aplicar():
                if scan_id != self._scan_gen:
                    return
                self.meta_db = meta_db
                self.setups_cache = cache
                if hasattr(self, "calendar_tab"):
                    self.calendar_tab.actualizar_setups_cache(cache)
                if not hasattr(self, "filtros_inicializados"):
                    self.combo_circuitos.set("Todos los circuitos")
                    self.combo_coches.set("Todos los coches")
                    self.combo_creadores.set("Todos los creadores")
                    self.filtros_inicializados = True
                self.aplicar_filtros_dinamicos()

            self._safe_after(aplicar)

        threading.Thread(target=escanear, daemon=True).start()

    def _on_search_change(self, event=None):
        if self._search_after_id is not None:
            self.after_cancel(self._search_after_id)
        self._search_after_id = self.after(150, self.aplicar_filtros_dinamicos)

    def aplicar_filtros_dinamicos(self, event=None):
        if not hasattr(self, "setups_cache"):
            return
        sel_circ = self.combo_circuitos.get()
        sel_coche = self.combo_coches.get()
        sel_creador = self.combo_creadores.get()
        termino = self.entry_buscar.get().strip().lower() if hasattr(self, "entry_buscar") else ""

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
                if not termino or (
                    termino in s["archivo"].lower()
                    or termino in s["coche"].lower()
                    or termino in s["creador"].lower()
                    or termino in s["circuito"].lower()
                ):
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

        self._render_gen += 1
        render_id = self._render_gen

        for w in self.frame_lista_setups.winfo_children():
            w.destroy()
        self.checkboxes_setups.clear()
        self.btn_seleccionar_todos.configure(text="Marcar todos")
        self.lbl_conteo_setups.configure(text=f"{len(a_mostrar)} de {len(self.setups_cache)} setups")
        self.verificar_seleccion()
        self.frame_lista_setups.scroll_to_top()

        if not a_mostrar:
            ctk.CTkLabel(
                self.frame_lista_setups,
                text="No hay setups que coincidan con los filtros.",
                font=ui_font(13),
                text_color=TEXT_MUTED
            ).pack(pady=40)
            return

        a_mostrar.sort(key=lambda x: x["archivo"].lower())
        mostrar_circuito = self.combo_circuitos.get() == "Todos los circuitos"
        batch_size = 25

        def render_batch(idx=0):
            if render_id != self._render_gen or not self.frame_lista_setups.winfo_exists():
                return
            fin = min(idx + batch_size, len(a_mostrar))
            for s in a_mostrar[idx:fin]:
                fila = ctk.CTkFrame(
                    self.frame_lista_setups,
                    fg_color=BG_SURFACE,
                    corner_radius=8,
                    border_width=1,
                    border_color=BORDER_SUBTLE
                )
                fila.pack(fill="x", pady=2, padx=4)

                chk = ctk.CTkCheckBox(
                    fila,
                    text=s["archivo"],
                    font=ui_font(12, "bold"),
                    text_color=TEXT_PRIMARY,
                    fg_color=ACCENT_PRIMARY,
                    hover_color=ACCENT_PRIMARY_HOVER,
                    command=self.verificar_seleccion
                )
                chk.pack(side="left", padx=(10, 8), pady=6)

                meta_txt = f"{s['circuito']}  |  {s['coche']}  |  {s['creador']}" if mostrar_circuito else f"{s['coche']}  |  {s['creador']}"
                ctk.CTkLabel(
                    fila,
                    text=meta_txt,
                    font=ui_font(11),
                    text_color=TEXT_SECONDARY,
                    fg_color=BG_SURFACE_ALT,
                    corner_radius=6,
                    padx=8,
                    pady=2
                ).pack(side="right", padx=10, pady=6)

                self.checkboxes_setups.append((chk, s["ruta"], s["coche"]))

            if fin < len(a_mostrar):
                self.after(1, lambda: render_batch(fin))

        render_batch(0)

    def toggle_seleccionar_todos(self):
        if not self.checkboxes_setups:
            return
        todos_marcados = all(chk.get() == 1 for chk, _, _ in self.checkboxes_setups)
        for chk, _, _ in self.checkboxes_setups:
            chk.deselect() if todos_marcados else chk.select()
        self.btn_seleccionar_todos.configure(text="Marcar todos" if todos_marcados else "Desmarcar todos")
        self.verificar_seleccion()

    def eliminar_setups(self):
        a_eliminar = [ruta_archivo for chk, ruta_archivo, _ in self.checkboxes_setups if chk.get() == 1]
        if not a_eliminar:
            return
        if not ModernDialog(
            self,
            "Eliminar setups",
            f"Se eliminarán {len(a_eliminar)} setup(s) de tu disco.\n\n¿Deseas continuar?",
            is_warning=True
        ).get_input():
            return
        eliminados = 0
        for ruta_archivo in a_eliminar:
            try:
                os.remove(ruta_archivo)
                eliminados += 1
            except Exception:
                pass
        if eliminados > 0:
            self.log(f"[OK] Se han eliminado {eliminados} setups.")
            self.actualizar_lista_circuitos()

    def toggle_bot(self):
        if not self.ruta_destino:
            self.log("[ERROR] Selecciona la carpeta LMU primero.")
            return
        self.tabview.set("Descargas")
        if not self.bot_is_running:
            self.log("Conectando al servidor de Telegram...")
            self._set_estado_bot("Conectando...", ACCENT_WARNING)
            self.btn_iniciar.configure(state="disabled")
            asyncio.run_coroutine_threadsafe(self.conectar_telegram(), self.loop)
        else:
            self.log("Desconectando...")
            self._set_estado_bot("Desconectando...", ACCENT_WARNING)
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
        self._set_estado_bot("Requiere login", ACCENT_WARNING)
        self.frame_login.pack(pady=(0, 8), padx=16, fill="x", after=self.frame_top)
        self.label_login.pack(side="left", padx=(14, 10), pady=10)
        self.entry_phone.pack(side="left", padx=6, pady=10)
        self.btn_phone.pack(side="left", padx=6, pady=10)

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
            self.log(f"[ERROR] {e}")
            self.after(0, lambda: self.btn_phone.configure(state="normal"))

    def mostrar_ui_codigo(self):
        self.entry_phone.configure(state="disabled")
        self.entry_code.pack(side="left", padx=6, pady=10)
        self.btn_code.pack(side="left", padx=(6, 14), pady=10)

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
            self.log(f"[ERROR] Código incorrecto: {e}")
            self.after(0, lambda: self.btn_code.configure(state="normal"))

    async def iniciar_escucha(self):
        self.bot_is_running = True
        self.ultimo_texto_menu = None
        self.descarga_en_curso = False
        self.subcarpeta_circuito = ""
        self.after(0, lambda: self._set_estado_bot("Conectado", ACCENT_SUCCESS))
        self.after(0, lambda: self.btn_iniciar.configure(
            text="Desconectar",
            fg_color=ACCENT_DANGER,
            hover_color=ACCENT_DANGER_HOVER,
            state="normal"
        ))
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
                    card_skip = ctk.CTkFrame(
                        self.frame_bot_pantalla,
                        fg_color=BG_SURFACE,
                        corner_radius=12,
                        border_width=1,
                        border_color=BORDER_SUBTLE
                    )
                    card_skip.pack(pady=40, padx=40, fill="x")
                    ctk.CTkLabel(
                        card_skip,
                        text=f"Descarga omitida - {creador_detectado}{info_version}",
                        font=ui_font(17, "bold"),
                        text_color=ACCENT_WARNING
                    ).pack(pady=(24, 8))
                    ctk.CTkLabel(
                        card_skip,
                        text=f"Ya tienes los setups actualizados en /{self.subcarpeta_circuito or 'Settings'}",
                        font=ui_font(13),
                        text_color=TEXT_SECONDARY
                    ).pack(pady=(0, 20))
                    frame_nav = ctk.CTkFrame(card_skip, fg_color="transparent")
                    frame_nav.pack(pady=(0, 22))
                    for fila in botones_telegram:
                        for boton_tl in fila:
                            if "back" in boton_tl.text.lower() or "main menu" in boton_tl.text.lower():
                                def crear_comando(btn=boton_tl):
                                    async def click_seguro():
                                        self.ultimo_texto_menu = None
                                        await asyncio.sleep(1.0)
                                        await btn.click()
                                    return lambda: asyncio.run_coroutine_threadsafe(click_seguro(), self.loop)
                                ctk.CTkButton(
                                    frame_nav,
                                    text=boton_tl.text,
                                    command=crear_comando(),
                                    width=155,
                                    height=36,
                                    corner_radius=8,
                                    fg_color=BTN_NEUTRAL,
                                    hover_color=BTN_NEUTRAL_HOVER,
                                    font=ui_font(12, "bold")
                                ).pack(side="left", padx=8)
                    return

                if botones_a_descargar and archivos_antiguos:
                    if ModernDialog(
                        self,
                        "Setups antiguos detectados",
                        f"Se han encontrado {len(archivos_antiguos)} setups antiguos de {creador_detectado}.\n\n¿Deseas eliminarlos antes de descargar la nueva versión {info_version.strip()}?",
                        is_warning=True
                    ).get_input():
                        for ruta_vieja in archivos_antiguos:
                            try:
                                os.remove(ruta_vieja)
                            except Exception:
                                pass
                        self.log(f"[OK] Eliminados {len(archivos_antiguos)} setups antiguos.")

                if botones_a_descargar:
                    for widget in self.frame_bot_pantalla.winfo_children():
                        widget.destroy()
                    card_dl = ctk.CTkFrame(
                        self.frame_bot_pantalla,
                        fg_color=BG_SURFACE,
                        corner_radius=12,
                        border_width=1,
                        border_color=BORDER_SUBTLE
                    )
                    card_dl.pack(pady=40, padx=40, fill="x")

                    lbl_descargando = ctk.CTkLabel(
                        card_dl,
                        text=f"Descargando {len(botones_a_descargar)} setups de {creador_detectado}{info_version}\n\nCircuito: {self.subcarpeta_circuito or 'Settings'}",
                        font=ui_font(16, "bold"),
                        text_color=ACCENT_INFO
                    )
                    lbl_descargando.pack(pady=(26, 14), padx=20)
                    self.progressbar = ctk.CTkProgressBar(
                        card_dl,
                        width=420,
                        height=12,
                        corner_radius=6,
                        fg_color=BG_INPUT,
                        progress_color=ACCENT_PRIMARY
                    )
                    self.progressbar.pack(pady=10)
                    self.progressbar.set(0)
                    frame_nav = ctk.CTkFrame(card_dl, fg_color="transparent")
                    frame_nav.pack(pady=(16, 24))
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
                                ctk.CTkButton(
                                    frame_nav,
                                    text=boton_tl.text,
                                    command=crear_comando(),
                                    width=155,
                                    height=36,
                                    corner_radius=8,
                                    fg_color=BTN_NEUTRAL,
                                    hover_color=BTN_NEUTRAL_HOVER,
                                    font=ui_font(12, "bold")
                                ).pack(side="left", padx=8)
                    self.log(f"Descarga masiva iniciada en /{self.subcarpeta_circuito or 'Settings'}.")

                    async def auto_descarga():
                        self.descarga_en_curso = True
                        try:
                            total = len(botones_a_descargar)
                            for i, btn in enumerate(botones_a_descargar, 1):
                                await btn.click()
                                await asyncio.sleep(3.5)
                                self.after(0, lambda v=i / total: self.progressbar.set(v))
                            self.log("[OK] Lote completado con éxito.")
                            self.after(0, self.actualizar_lista_circuitos)
                            self.after(
                                0,
                                lambda: (
                                    self.progressbar.configure(progress_color=ACCENT_SUCCESS),
                                    lbl_descargando.configure(
                                        text=f"Descarga completada\n\nSe han guardado {len(botones_a_descargar)} setups de {creador_detectado}{info_version}",
                                        text_color=ACCENT_SUCCESS
                                    )
                                )
                            )
                        finally:
                            self.descarga_en_curso = False
                    asyncio.run_coroutine_threadsafe(auto_descarga(), self.loop)
            if botones_a_descargar:
                return

        # Interceptar calendario semanal del bot para actualizar la pestaña Calendario
        if es_mensaje_calendario(texto_mensaje):
            datos_cal = parsear_calendario_semanal(texto_mensaje)
            if datos_cal.get("secciones"):
                guardar_cache_calendario(CALENDAR_CACHE_FILE, datos_cal)
                self.calendar_tab.cargar_datos(datos_cal, self.setups_cache)
                total_carreras = sum(len(s.get("carreras", [])) for s in datos_cal["secciones"])
                self.log(f"[OK] Calendario semanal actualizado ({total_carreras} carreras).")
                if self._pending_calendar_fetch:
                    self._pending_calendar_fetch = False
                    self.calendar_tab.set_actualizando(False)
                    self.tabview.set("Calendario")

        # Desde el menú principal, ir a "LMU races this week" o "Get a setup" según la acción pendiente
        if self._pending_calendar_fetch and botones_telegram:
            boton_cal = next(
                (
                    b for fila in botones_telegram for b in fila
                    if any(k in b.text.lower() for k in ["races this week", "this week in lmu", "lmu races"])
                ),
                None
            )
            if boton_cal:
                async def auto_click_calendario():
                    await asyncio.sleep(1.2)
                    await boton_cal.click()
                asyncio.run_coroutine_threadsafe(auto_click_calendario(), self.loop)
                return

        boton_get_setup = next((b for fila in (botones_telegram or []) for b in fila if "get a setup" in b.text.lower()), None)
        if boton_get_setup:
            async def auto_click_inicio():
                await asyncio.sleep(1.5)
                await boton_get_setup.click()
            asyncio.run_coroutine_threadsafe(auto_click_inicio(), self.loop)
            return

        # Auto-navegación guiada al pulsar Descargar en una carrera del Calendario
        target = getattr(self, "_auto_nav_target", None)
        if target and botones_telegram:
            if "choose a car class" in texto_limpio and not target.get("paso_clase"):
                target["paso_clase"] = True
                clase_obj = target.get("clase")
                if clase_obj:
                    btn_clase = buscar_boton_clase(botones_telegram, clase_obj)
                    if btn_clase:
                        async def click_clase(btn=btn_clase):
                            await asyncio.sleep(1.0)
                            await btn.click()
                        self.log(f"[Calendario] Seleccionando clase: {clase_obj}")
                        asyncio.run_coroutine_threadsafe(click_clase(), self.loop)
                        return
                    self.log(f"[AVISO] No se encontró la clase '{clase_obj}' en el menú del bot.")
                    self._auto_nav_target = None
            elif "choose your car" in texto_limpio and not target.get("paso_coche"):
                target["paso_coche"] = True
                coche_obj = target.get("coche")
                if coche_obj:
                    btn_coche = buscar_boton_coche(botones_telegram, coche_obj, normalizar_coche_texto)
                    if btn_coche:
                        async def click_coche(btn=btn_coche):
                            await asyncio.sleep(1.0)
                            await btn.click()
                        self.log(f"[Calendario] Seleccionando coche: {coche_obj}")
                        asyncio.run_coroutine_threadsafe(click_coche(), self.loop)
                        return
            elif "choose a track" in texto_limpio and not target.get("paso_circuito"):
                target["paso_circuito"] = True
                circ_obj = target.get("circuito", "")
                carp_obj = target.get("carpeta", "")
                btn_pista = buscar_boton_circuito(botones_telegram, circ_obj, carp_obj)
                self._auto_nav_target = None
                if btn_pista:
                    async def click_pista(btn=btn_pista):
                        await asyncio.sleep(1.0)
                        await btn.click()
                    self.log(f"[Calendario] Seleccionando circuito: {btn_pista.text.strip()}")
                    asyncio.run_coroutine_threadsafe(click_pista(), self.loop)
                    return
                self.log(f"[AVISO] Selecciona manualmente el circuito para '{circ_obj}'.")

        for widget in self.frame_bot_pantalla.winfo_children():
            widget.destroy()
        self.frame_bot_pantalla.scroll_to_top()

        if "setups by" not in texto_limpio:
            self.ultimo_texto_menu = None
        texto_mostrar = texto_mensaje.replace("**", "").replace("__", "").strip()

        menu_card = ctk.CTkFrame(
            self.frame_bot_pantalla,
            fg_color=BG_SURFACE,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_SUBTLE
        )
        menu_card.pack(pady=12, padx=16, fill="x")

        match_step = re.search(r"(?i)step\s+(\d+)/(\d+)", texto_mostrar)
        if match_step:
            paso_actual, paso_total = int(match_step.group(1)), int(match_step.group(2))
            texto_mostrar = re.sub(r"(?i)step\s+\d+/\d+\.?\s*", "", texto_mostrar).strip()
            ctk.CTkLabel(
                menu_card,
                text=f"PASO {paso_actual} DE {paso_total}",
                font=ui_font(12, "bold"),
                text_color=ACCENT_WARNING
            ).pack(pady=(18, 6))
            prog_nav = ctk.CTkProgressBar(
                menu_card,
                width=280,
                height=8,
                corner_radius=4,
                fg_color=BG_INPUT,
                progress_color=ACCENT_WARNING
            )
            prog_nav.pack(pady=(0, 12))
            prog_nav.set(paso_actual / paso_total)

        if texto_mostrar:
            ctk.CTkLabel(
                menu_card,
                text=texto_mostrar,
                justify="center",
                wraplength=620,
                font=ui_font(14, "bold"),
                text_color=TEXT_PRIMARY
            ).pack(pady=(14, 18), padx=20)

        if botones_telegram:
            btns_wrap = ctk.CTkFrame(menu_card, fg_color="transparent")
            btns_wrap.pack(pady=(0, 20), padx=16)
            for fila in botones_telegram:
                frame_fila = ctk.CTkFrame(btns_wrap, fg_color="transparent")
                frame_fila.pack(pady=4)
                for boton_tl in fila:
                    es_nav = "back" in boton_tl.text.lower() or "main menu" in boton_tl.text.lower()

                    def crear_comando(btn=boton_tl, is_nav=es_nav):
                        async def click_seguro():
                            if getattr(self, "descarga_en_curso", False):
                                return
                            if is_nav:
                                self.ultimo_texto_menu = None
                                self._auto_nav_target = None
                                self._pending_calendar_fetch = False
                                self.calendar_tab.set_actualizando(False)
                            await asyncio.sleep(1.5)
                            await btn.click()
                        return lambda: asyncio.run_coroutine_threadsafe(click_seguro(), self.loop)

                    btn_color, btn_hover = (BTN_NEUTRAL, BTN_NEUTRAL_HOVER) if es_nav else (ACCENT_PRIMARY, ACCENT_PRIMARY_HOVER)
                    ctk.CTkButton(
                        frame_fila,
                        text=boton_tl.text,
                        command=crear_comando(),
                        width=225,
                        height=38,
                        corner_radius=8,
                        fg_color=btn_color,
                        hover_color=btn_hover,
                        text_color=TEXT_PRIMARY,
                        font=ui_font(13, "bold")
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
            coche_limpio_bd = normalizar_coche_texto(meta_coche) if meta_coche else self.extraer_coche_fallback(nombre)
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
                self.log(f"[OK] {nombre} guardado en /{carpeta_final or 'Settings'}.")
                self.after(0, self.actualizar_lista_circuitos)
            return
        self.after(
            0,
            lambda txt=mensaje.text or "[Mensaje sin texto]", btns=getattr(mensaje, "buttons", None): self.dibujar_interfaz_bot(txt, btns)
        )


if __name__ == "__main__":
    app = LMUApp()
    app.mainloop()
