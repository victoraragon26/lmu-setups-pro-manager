import customtkinter as ctk

from lmu_calendar import etiqueta_corta_clase, obtener_sr_seccion
from ui_widgets import (
    BG_APP,
    BG_SURFACE,
    BG_SURFACE_ALT,
    BORDER_SUBTLE,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    TEXT_MUTED,
    ACCENT_PRIMARY,
    ACCENT_PRIMARY_HOVER,
    ACCENT_RACING,
    ACCENT_SUCCESS,
    ACCENT_WARNING,
    ACCENT_INFO,
    BTN_NEUTRAL,
    BTN_NEUTRAL_HOVER,
    SmoothScrollableFrame,
    ToolTip,
    ui_font,
)

# Colores por nivel de licencia / seccion del calendario
COLORES_SECCION = {
    "beginner": "#d97706",
    "intermediate": "#94a3b8",
    "advanced": "#eab308",
    "weekly": ACCENT_RACING,
    "special": ACCENT_RACING,
}

# Colores solidos de etiquetas de clase al estilo lmuschedule.com: (bg, hover, fg)
COLORES_CLASE = {
    "Hypercar": ("#dc2626", "#b91c1c", "#ffffff"),
    "LMP2": ("#2563eb", "#1d4ed8", "#ffffff"),
    "LMP3": ("#7c3aed", "#6d28d9", "#ffffff"),
    "LMGT3": ("#16a34a", "#15803d", "#ffffff"),
    "GTE": ("#d97706", "#b45309", "#ffffff"),
    "Innovative": ("#db2777", "#be185d", "#ffffff"),
}


class CalendarTab(ctk.CTkFrame):
    """Pestana moderna estilo lmuschedule.com con tarjetas SR/clase y acceso directo a descarga de setups."""

    def __init__(self, master, on_refresh, on_download):
        super().__init__(master, fg_color="transparent")
        self.on_refresh = on_refresh
        self.on_download = on_download
        self.calendario_data = {}
        self.setups_cache = []
        self._filtro_seccion = "Todas"
        self._botones_filtro = {}
        self._construir_ui()

    def _construir_ui(self):
        # Cabecera principal
        self.header = ctk.CTkFrame(
            self,
            fg_color=BG_SURFACE,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_SUBTLE
        )
        self.header.pack(fill="x", padx=6, pady=(6, 6))

        left_hdr = ctk.CTkFrame(self.header, fg_color="transparent")
        left_hdr.pack(side="left", padx=14, pady=10)

        title_row = ctk.CTkFrame(left_hdr, fg_color="transparent")
        title_row.pack(anchor="w")
        ctk.CTkLabel(
            title_row,
            text="Calendario Semanal LMU",
            font=ui_font(16, "bold"),
            text_color=TEXT_PRIMARY
        ).pack(side="left")

        self.lbl_resumen = ctk.CTkLabel(
            title_row,
            text="",
            font=ui_font(10, "bold"),
            text_color=TEXT_MUTED,
            fg_color=BG_SURFACE_ALT,
            corner_radius=6,
            padx=8,
            pady=2
        )
        self.lbl_resumen.pack(side="left", padx=(10, 0))

        self.lbl_meta = ctk.CTkLabel(
            left_hdr,
            text="Sin datos cargados. Actualiza desde el bot para ver el calendario.",
            font=ui_font(11),
            text_color=TEXT_SECONDARY
        )
        self.lbl_meta.pack(anchor="w", pady=(2, 0))

        right_hdr = ctk.CTkFrame(self.header, fg_color="transparent")
        right_hdr.pack(side="right", padx=14, pady=10)

        self.var_solo_open = ctk.BooleanVar(value=False)
        self.switch_open = ctk.CTkSwitch(
            right_hdr,
            text="Solo setup abierto",
            variable=self.var_solo_open,
            command=self._renderizar,
            font=ui_font(11, "bold"),
            text_color=TEXT_SECONDARY,
            progress_color=ACCENT_PRIMARY
        )
        self.switch_open.pack(side="left", padx=(0, 12))

        self.btn_actualizar = ctk.CTkButton(
            right_hdr,
            text="Actualizar desde Bot",
            command=self.on_refresh,
            width=155,
            height=32,
            corner_radius=8,
            fg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_HOVER,
            text_color=TEXT_PRIMARY,
            font=ui_font(12, "bold")
        )
        self.btn_actualizar.pack(side="left")

        # Barra de pestañas por categoria (sin Championship Races)
        self.filter_bar = ctk.CTkFrame(
            self,
            fg_color=BG_SURFACE,
            corner_radius=10,
            border_width=1,
            border_color=BORDER_SUBTLE
        )
        self.filter_bar.pack(fill="x", padx=6, pady=(0, 6))

        # Contenedor scrollable con cuadricula de tarjetas
        self.scroll = SmoothScrollableFrame(
            self,
            fg_color=BG_APP,
            corner_radius=10,
            scroll_speed=5
        )
        self.scroll.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        self._renderizar()

    def set_actualizando(self, activo: bool):
        if activo:
            self.btn_actualizar.configure(state="disabled", text="Actualizando...")
        else:
            self.btn_actualizar.configure(state="normal", text="Actualizar desde Bot")

    def cargar_datos(self, datos_calendario: dict, setups_cache=None):
        self.calendario_data = datos_calendario or {}
        if setups_cache is not None:
            self.setups_cache = setups_cache
        self._renderizar()

    def actualizar_setups_cache(self, setups_cache):
        self.setups_cache = setups_cache or []
        if self.calendario_data.get("secciones"):
            self._renderizar()

    def _seleccionar_filtro(self, nombre: str):
        self._filtro_seccion = nombre
        self._renderizar()

    def _construir_barra_filtros(self, secciones):
        for w in self.filter_bar.winfo_children():
            w.destroy()
        self._botones_filtro.clear()

        if not secciones:
            self.filter_bar.pack_forget()
            return

        if not self.filter_bar.winfo_ismapped():
            self.filter_bar.pack(fill="x", padx=6, pady=(0, 6), after=self.header)

        nombres_validos = ["Todas"] + [s.get("nombre", "") for s in secciones if s.get("nombre")]
        if self._filtro_seccion not in nombres_validos:
            self._filtro_seccion = "Todas"

        row = ctk.CTkFrame(self.filter_bar, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=7)

        for nombre in nombres_validos:
            activo = nombre == self._filtro_seccion
            if nombre == "Todas":
                fg_c = ACCENT_PRIMARY if activo else BG_SURFACE_ALT
                hov_c = ACCENT_PRIMARY_HOVER if activo else BTN_NEUTRAL_HOVER
                txt_c = "#ffffff" if activo else TEXT_SECONDARY
            else:
                _, sr_bg, sr_fg = obtener_sr_seccion(nombre)
                fg_c = sr_bg if activo else BG_SURFACE_ALT
                hov_c = sr_bg if activo else BTN_NEUTRAL_HOVER
                txt_c = sr_fg if activo else TEXT_SECONDARY

            btn = ctk.CTkButton(
                row,
                text=nombre.upper(),
                height=26,
                width=max(76, len(nombre) * 9 + 24),
                corner_radius=6,
                fg_color=fg_c,
                hover_color=hov_c,
                text_color=txt_c,
                font=ui_font(10, "bold"),
                command=lambda n=nombre: self._seleccionar_filtro(n)
            )
            btn.pack(side="left", padx=(0, 6))
            self._botones_filtro[nombre] = btn

    def _contar_setups_locales(self, carpeta_circuito: str, coche_especifico: str = None) -> int:
        if not carpeta_circuito or not self.setups_cache:
            return 0
        carpeta_low = carpeta_circuito.lower()
        total = 0
        for s in self.setups_cache:
            if s.get("circuito", "").lower() != carpeta_low:
                continue
            if coche_especifico:
                if s.get("coche", "").lower() == coche_especifico.lower():
                    total += 1
            else:
                total += 1
        return total

    def _color_seccion(self, nombre: str) -> str:
        low = nombre.strip().lower()
        for key, color in COLORES_SECCION.items():
            if key in low:
                return color
        return ACCENT_PRIMARY

    def _renderizar(self):
        for widget in self.scroll.winfo_children():
            widget.destroy()

        secciones = self.calendario_data.get("secciones", [])
        self._construir_barra_filtros(secciones)

        if not secciones:
            self.lbl_meta.configure(
                text="Sin datos cargados. Actualiza desde el bot para ver el calendario."
            )
            self.lbl_resumen.configure(text="0 carreras", text_color=TEXT_MUTED)
            self._mostrar_estado_vacio()
            return

        actualizado = self.calendario_data.get("actualizado", "")
        fuente = self.calendario_data.get("fuente", "lmuschedule.com")
        meta_parts = []
        if fuente:
            meta_parts.append(f"Fuente: {fuente}")
        if actualizado:
            meta_parts.append(f"Actualizado: {actualizado}")
        self.lbl_meta.configure(text="  |  ".join(meta_parts))

        total_abiertas = 0
        total_fixed = 0
        for sec in secciones:
            for c in sec.get("carreras", []):
                if c.get("es_fixed"):
                    total_fixed += 1
                else:
                    total_abiertas += 1

        self.lbl_resumen.configure(
            text=f"{total_abiertas} OPEN  |  {total_fixed} FIXED",
            text_color=TEXT_SECONDARY
        )

        solo_open = self.var_solo_open.get()
        renderizadas = 0

        for sec in secciones:
            nombre_sec = sec.get("nombre", "Carreras")
            if self._filtro_seccion != "Todas" and nombre_sec != self._filtro_seccion:
                continue

            carreras = sec.get("carreras", [])
            if solo_open:
                carreras = [c for c in carreras if not c.get("es_fixed")]
            if not carreras:
                continue

            renderizadas += len(carreras)
            color_sec = self._color_seccion(nombre_sec)
            sr_label, sr_bg, sr_fg = obtener_sr_seccion(nombre_sec)

            # Cabecera de seccion
            sec_header = ctk.CTkFrame(self.scroll, fg_color="transparent")
            sec_header.pack(fill="x", padx=8, pady=(12, 6))

            ctk.CTkFrame(
                sec_header,
                width=4,
                height=20,
                corner_radius=2,
                fg_color=color_sec
            ).pack(side="left", padx=(0, 8))

            ctk.CTkLabel(
                sec_header,
                text=nombre_sec.upper(),
                font=ui_font(12, "bold"),
                text_color=TEXT_PRIMARY
            ).pack(side="left")

            ctk.CTkLabel(
                sec_header,
                text=f"SR {sr_label}",
                font=ui_font(9, "bold"),
                text_color=sr_fg,
                fg_color=sr_bg,
                corner_radius=4,
                padx=6,
                pady=1
            ).pack(side="left", padx=(8, 0))

            ctk.CTkLabel(
                sec_header,
                text=f"{len(carreras)} {'carrera' if len(carreras) == 1 else 'carreras'}",
                font=ui_font(10),
                text_color=TEXT_MUTED
            ).pack(side="left", padx=(8, 0))

            # Cuadricula de 2 columnas estilo tarjetas lmuschedule.com
            grid_frame = ctk.CTkFrame(self.scroll, fg_color="transparent")
            grid_frame.pack(fill="x", padx=4, pady=(0, 4))
            grid_frame.grid_columnconfigure(0, weight=1, uniform="cal_cards")
            grid_frame.grid_columnconfigure(1, weight=1, uniform="cal_cards")

            for idx, carrera in enumerate(carreras):
                r, col = divmod(idx, 2)
                card = self._crear_tarjeta_carrera(grid_frame, carrera, nombre_sec, color_sec)
                card.grid(row=r, column=col, sticky="nsew", padx=5, pady=5)

        if renderizadas == 0:
            ctk.CTkLabel(
                self.scroll,
                text="No hay carreras que coincidan con los filtros seleccionados.",
                font=ui_font(13),
                text_color=TEXT_MUTED
            ).pack(pady=40)

        self.scroll.scroll_to_top()

    def _mostrar_estado_vacio(self):
        card = ctk.CTkFrame(
            self.scroll,
            fg_color=BG_SURFACE,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_SUBTLE
        )
        card.pack(pady=42, padx=40, fill="x")

        ctk.CTkLabel(
            card,
            text="Calendario semanal no cargado",
            font=ui_font(16, "bold"),
            text_color=TEXT_PRIMARY
        ).pack(pady=(26, 6), padx=20)

        ctk.CTkLabel(
            card,
            text="Pulsa 'Actualizar desde Bot' para obtener las carreras de esta semana directamente desde Telegram.\nUna vez cargadas, podrás lanzar la descarga del setup adecuado con un clic.",
            font=ui_font(13),
            text_color=TEXT_SECONDARY,
            justify="center",
            wraplength=560
        ).pack(pady=(0, 18), padx=24)

        ctk.CTkButton(
            card,
            text="Actualizar desde Bot",
            command=self.on_refresh,
            width=185,
            height=36,
            corner_radius=8,
            fg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_HOVER,
            font=ui_font(13, "bold")
        ).pack(pady=(0, 26))

    def _crear_tarjeta_carrera(self, parent, carrera: dict, nombre_sec: str, color_sec: str):
        es_fixed = bool(carrera.get("es_fixed"))
        nombre = carrera.get("nombre", "Carrera")
        circuito = carrera.get("circuito", "Desconocido")
        carpeta = carrera.get("carpeta_circuito", "")
        clases = carrera.get("clases", []) or []
        coche_esp = carrera.get("coche")
        coches_por_clase = carrera.get("coches_por_clase") or {}
        sr_label, sr_bg, sr_fg = obtener_sr_seccion(nombre_sec)

        card = ctk.CTkFrame(
            parent,
            fg_color=BG_SURFACE,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_SUBTLE
        )

        # Barra superior de color del nivel SR
        ctk.CTkFrame(
            card,
            height=3,
            corner_radius=2,
            fg_color=TEXT_MUTED if es_fixed else color_sec
        ).pack(fill="x", padx=12, pady=(10, 8))

        # Fila 1: Badges SR + Clases (izq) | OPEN / FIXED (der)
        badges_row = ctk.CTkFrame(card, fg_color="transparent")
        badges_row.pack(fill="x", padx=14, pady=(0, 8))

        sr_pill = ctk.CTkFrame(badges_row, fg_color=sr_bg, corner_radius=4)
        sr_pill.pack(side="left", padx=(0, 5))
        ctk.CTkLabel(
            sr_pill,
            text="SR",
            font=ui_font(9, "bold"),
            text_color="#0f172a",
            fg_color="#f8fafc",
            corner_radius=3,
            padx=4,
            pady=0
        ).pack(side="left", padx=(2, 3), pady=2)
        ctk.CTkLabel(
            sr_pill,
            text=sr_label,
            font=ui_font(9, "bold"),
            text_color=sr_fg,
            padx=4
        ).pack(side="left", padx=(0, 3), pady=1)

        for clase in clases:
            bg_c, _, fg_c = COLORES_CLASE.get(clase, (ACCENT_INFO, ACCENT_INFO, "#0f172a"))
            coche_clase = coches_por_clase.get(clase)
            etiqueta = etiqueta_corta_clase(clase, coche_clase)
            ctk.CTkLabel(
                badges_row,
                text=etiqueta,
                font=ui_font(9, "bold"),
                text_color=fg_c,
                fg_color=bg_c,
                corner_radius=4,
                padx=6,
                pady=1
            ).pack(side="left", padx=(0, 4))

        if es_fixed:
            ctk.CTkLabel(
                badges_row,
                text="FIXED",
                font=ui_font(9, "bold"),
                text_color=TEXT_MUTED,
                fg_color=BG_SURFACE_ALT,
                corner_radius=4,
                padx=7,
                pady=1
            ).pack(side="right")
        else:
            ctk.CTkLabel(
                badges_row,
                text="OPEN",
                font=ui_font(9, "bold"),
                text_color="#34d399",
                fg_color="#122923",
                corner_radius=4,
                padx=7,
                pady=1
            ).pack(side="right")

        # Fila 2: Titulo de la serie en mayusculas estilo poster
        ctk.CTkLabel(
            card,
            text=nombre.upper(),
            font=ui_font(15, "bold"),
            text_color=TEXT_SECONDARY if es_fixed else TEXT_PRIMARY,
            anchor="w",
            justify="left",
            wraplength=410
        ).pack(fill="x", padx=14, pady=(0, 2))

        # Fila 3: Circuito + carpeta + setups en disco
        track_row = ctk.CTkFrame(card, fg_color="transparent")
        track_row.pack(fill="x", padx=14, pady=(0, 6))

        ctk.CTkLabel(
            track_row,
            text=circuito.upper(),
            font=ui_font(11, "bold"),
            text_color=TEXT_SECONDARY
        ).pack(side="left")

        if carpeta:
            ctk.CTkLabel(
                track_row,
                text=carpeta,
                font=ui_font(9, mono=True),
                text_color=TEXT_MUTED,
                fg_color=BG_SURFACE_ALT,
                corner_radius=4,
                padx=5,
                pady=1
            ).pack(side="left", padx=(8, 0))
        elif not es_fixed:
            ctk.CTkLabel(
                track_row,
                text="SIN MAPEAR",
                font=ui_font(9, "bold"),
                text_color=ACCENT_WARNING,
                fg_color="#2b2312",
                corner_radius=4,
                padx=5,
                pady=1
            ).pack(side="left", padx=(8, 0))

        if not es_fixed and carpeta:
            locales = self._contar_setups_locales(carpeta, coche_esp)
            if locales > 0:
                lbl_locales = ctk.CTkLabel(
                    track_row,
                    text=f"{locales} en disco",
                    font=ui_font(9, "bold"),
                    text_color=ACCENT_SUCCESS,
                    fg_color="#122923",
                    corner_radius=4,
                    padx=6,
                    pady=1
                )
                lbl_locales.pack(side="right")
                tip_locales = (
                    f"Setups guardados de {coche_esp} en {carpeta}"
                    if coche_esp
                    else f"Setups guardados en la carpeta {carpeta}"
                )
                ToolTip(lbl_locales, tip_locales)

        if coche_esp:
            ctk.CTkLabel(
                card,
                text=coche_esp,
                font=ui_font(10),
                text_color=TEXT_MUTED,
                anchor="w"
            ).pack(fill="x", padx=14, pady=(0, 4))

        # Separador inferior y botones fijados al borde inferior para alinear tarjetas de la misma fila
        footer = ctk.CTkFrame(card, fg_color="transparent")
        footer.pack(side="bottom", fill="x", padx=14, pady=(0, 12))

        ctk.CTkFrame(card, height=1, fg_color=BORDER_SUBTLE).pack(side="bottom", fill="x", padx=14, pady=(6, 8))

        if es_fixed:
            ctk.CTkLabel(
                footer,
                text="Setup fijo  |  No requiere setup personalizado",
                font=ui_font(11, slant="italic"),
                text_color=TEXT_MUTED,
                anchor="w"
            ).pack(side="left")
            return card

        if coche_esp and len(clases) == 1:
            clase_unica = clases[0]
            btn = ctk.CTkButton(
                footer,
                text=f"Descargar setup ({etiqueta_corta_clase(clase_unica)})",
                height=30,
                corner_radius=7,
                fg_color=ACCENT_PRIMARY,
                hover_color=ACCENT_PRIMARY_HOVER,
                text_color="#ffffff",
                font=ui_font(11, "bold"),
                command=lambda c=carrera, cl=clase_unica: self.on_download(c, cl)
            )
            btn.pack(fill="x")
            ToolTip(btn, f"Abrir descarga en el bot:\n{clase_unica} -> {coche_esp} -> {circuito}")
        elif len(clases) == 1:
            clase_unica = clases[0]
            bg_c, hov_c, fg_c = COLORES_CLASE.get(clase_unica, (ACCENT_PRIMARY, ACCENT_PRIMARY_HOVER, "#ffffff"))
            btn = ctk.CTkButton(
                footer,
                text=f"Descargar setup {clase_unica}",
                height=30,
                corner_radius=7,
                fg_color=bg_c,
                hover_color=hov_c,
                text_color=fg_c,
                font=ui_font(11, "bold"),
                command=lambda c=carrera, cl=clase_unica: self.on_download(c, cl)
            )
            btn.pack(fill="x")
            ToolTip(btn, f"Abrir descarga en el bot:\n{clase_unica} -> elegir coche -> {circuito}")
        elif len(clases) > 1:
            ctk.CTkLabel(
                footer,
                text="Descargar:",
                font=ui_font(10, "bold"),
                text_color=TEXT_MUTED
            ).pack(side="left", padx=(0, 8))
            for clase in clases:
                bg_c, hov_c, fg_c = COLORES_CLASE.get(clase, (BTN_NEUTRAL, ACCENT_PRIMARY, TEXT_PRIMARY))
                coche_clase = coches_por_clase.get(clase)
                etiqueta_btn = etiqueta_corta_clase(clase, coche_clase)
                ancho_btn = 102 if len(etiqueta_btn) > 5 else 68
                btn = ctk.CTkButton(
                    footer,
                    text=etiqueta_btn,
                    width=ancho_btn,
                    height=28,
                    corner_radius=6,
                    fg_color=bg_c,
                    hover_color=hov_c,
                    text_color=fg_c,
                    font=ui_font(10, "bold"),
                    command=lambda c=carrera, cl=clase: self.on_download(c, cl)
                )
                btn.pack(side="left", padx=(0, 6))
                tip_txt = (
                    f"Descargar setup de {coche_clase} para {circuito}"
                    if coche_clase
                    else f"Descargar setup de {clase} para {circuito}"
                )
                ToolTip(btn, tip_txt)
        else:
            btn = ctk.CTkButton(
                footer,
                text="Abrir Bot para descargar",
                height=30,
                corner_radius=7,
                fg_color=BTN_NEUTRAL,
                hover_color=ACCENT_PRIMARY,
                text_color=TEXT_PRIMARY,
                font=ui_font(11, "bold"),
                command=lambda c=carrera: self.on_download(c, None)
            )
            btn.pack(fill="x")
            ToolTip(btn, f"Abrir el menú del bot para buscar setup en {circuito}")

        return card
