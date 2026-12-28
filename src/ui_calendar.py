import customtkinter as ctk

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
    "beginner": ACCENT_SUCCESS,
    "intermediate": ACCENT_INFO,
    "advanced": ACCENT_WARNING,
    "weekly race": ACCENT_RACING,
    "weekly": ACCENT_RACING,
}

# Colores sutiles para las etiquetas de clase
COLORES_CLASE = {
    "Hypercar": ("#ef4444", "#2b171b"),
    "LMP2": ("#38bdf8", "#122634"),
    "LMP3": ("#a78bfa", "#211b36"),
    "LMGT3": ("#34d399", "#122923"),
    "GTE": ("#fbbf24", "#2b2312"),
    "Innovative": ("#f472b6", "#2c1824"),
}


class CalendarTab(ctk.CTkFrame):
    """Pestana moderna que muestra el calendario semanal de LMU y permite ir directo a descargar setups."""

    def __init__(self, master, on_refresh, on_download):
        super().__init__(master, fg_color="transparent")
        self.on_refresh = on_refresh
        self.on_download = on_download
        self.calendario_data = {}
        self.setups_cache = []
        self._construir_ui()

    def _construir_ui(self):
        # Cabecera del calendario
        self.header = ctk.CTkFrame(
            self,
            fg_color=BG_SURFACE,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_SUBTLE
        )
        self.header.pack(fill="x", padx=6, pady=(6, 8))

        left_hdr = ctk.CTkFrame(self.header, fg_color="transparent")
        left_hdr.pack(side="left", padx=14, pady=10)

        ctk.CTkLabel(
            left_hdr,
            text="Carreras de la Semana",
            font=ui_font(16, "bold"),
            text_color=TEXT_PRIMARY
        ).pack(anchor="w")

        self.lbl_meta = ctk.CTkLabel(
            left_hdr,
            text="Sin datos cargados. Actualiza desde el bot para ver el calendario.",
            font=ui_font(11),
            text_color=TEXT_SECONDARY
        )
        self.lbl_meta.pack(anchor="w", pady=(2, 0))

        right_hdr = ctk.CTkFrame(self.header, fg_color="transparent")
        right_hdr.pack(side="right", padx=14, pady=10)

        self.lbl_resumen = ctk.CTkLabel(
            right_hdr,
            text="",
            font=ui_font(11, "bold"),
            text_color=TEXT_MUTED,
            fg_color=BG_SURFACE_ALT,
            corner_radius=6,
            padx=9,
            pady=4
        )
        self.lbl_resumen.pack(side="left", padx=(0, 10))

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

        # Contenedor scrollable con secciones y tarjetas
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

    def _contar_setups_locales(self, carpeta_circuito: str, clases: list, coche_especifico: str = None) -> int:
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
            text=f"{total_abiertas} open  |  {total_fixed} fixed",
            text_color=TEXT_SECONDARY
        )

        solo_open = self.var_solo_open.get()
        renderizadas = 0

        for sec in secciones:
            carreras = sec.get("carreras", [])
            if solo_open:
                carreras = [c for c in carreras if not c.get("es_fixed")]
            if not carreras:
                continue

            renderizadas += len(carreras)
            nombre_sec = sec.get("nombre", "Carreras")
            color_sec = self._color_seccion(nombre_sec)

            # Cabecera de seccion
            sec_header = ctk.CTkFrame(self.scroll, fg_color="transparent")
            sec_header.pack(fill="x", padx=8, pady=(12, 4))

            ctk.CTkFrame(
                sec_header,
                width=4,
                height=18,
                corner_radius=2,
                fg_color=color_sec
            ).pack(side="left", padx=(0, 8))

            ctk.CTkLabel(
                sec_header,
                text=nombre_sec.upper(),
                font=ui_font(12, "bold"),
                text_color=color_sec
            ).pack(side="left")

            ctk.CTkLabel(
                sec_header,
                text=f"{len(carreras)}",
                font=ui_font(10, "bold"),
                text_color=TEXT_MUTED,
                fg_color=BG_SURFACE,
                corner_radius=6,
                padx=7,
                pady=1
            ).pack(side="left", padx=(8, 0))

            for carrera in carreras:
                self._dibujar_tarjeta_carrera(carrera, color_sec)

        if renderizadas == 0:
            ctk.CTkLabel(
                self.scroll,
                text="No hay carreras con setup abierto en el calendario actual.",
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

    def _dibujar_tarjeta_carrera(self, carrera: dict, color_sec: str):
        es_fixed = bool(carrera.get("es_fixed"))
        nombre = carrera.get("nombre", "Carrera")
        circuito = carrera.get("circuito", "Desconocido")
        carpeta = carrera.get("carpeta_circuito", "")
        clases = carrera.get("clases", []) or []
        coche_esp = carrera.get("coche")
        coches_por_clase = carrera.get("coches_por_clase") or {}

        borde_color = BORDER_SUBTLE
        accent_bar_color = TEXT_MUTED if es_fixed else color_sec

        card = ctk.CTkFrame(
            self.scroll,
            fg_color=BG_SURFACE,
            corner_radius=10,
            border_width=1,
            border_color=borde_color
        )
        card.pack(fill="x", padx=8, pady=3)

        # Barra lateral de acento
        ctk.CTkFrame(
            card,
            width=4,
            corner_radius=2,
            fg_color=accent_bar_color
        ).pack(side="left", fill="y", padx=(8, 0), pady=8)

        # Bloque izquierdo: info de la carrera
        info_box = ctk.CTkFrame(card, fg_color="transparent")
        info_box.pack(side="left", fill="both", expand=True, padx=12, pady=10)

        top_row = ctk.CTkFrame(info_box, fg_color="transparent")
        top_row.pack(fill="x")

        ctk.CTkLabel(
            top_row,
            text=nombre,
            font=ui_font(13, "bold"),
            text_color=TEXT_SECONDARY if es_fixed else TEXT_PRIMARY
        ).pack(side="left")

        if es_fixed:
            ctk.CTkLabel(
                top_row,
                text="FIXED",
                font=ui_font(10, "bold"),
                text_color=TEXT_MUTED,
                fg_color=BG_SURFACE_ALT,
                corner_radius=5,
                padx=7,
                pady=1
            ).pack(side="left", padx=(8, 0))
        else:
            ctk.CTkLabel(
                top_row,
                text="OPEN",
                font=ui_font(10, "bold"),
                text_color=ACCENT_SUCCESS,
                fg_color="#122923",
                corner_radius=5,
                padx=7,
                pady=1
            ).pack(side="left", padx=(8, 0))

        # Fila inferior: circuito, carpeta, setups en disco y etiquetas de clase
        meta_row = ctk.CTkFrame(info_box, fg_color="transparent")
        meta_row.pack(fill="x", pady=(4, 0))

        ctk.CTkLabel(
            meta_row,
            text=f"Circuito: {circuito}",
            font=ui_font(11),
            text_color=TEXT_SECONDARY
        ).pack(side="left")

        if carpeta:
            ctk.CTkLabel(
                meta_row,
                text=carpeta,
                font=ui_font(10, mono=True),
                text_color=TEXT_MUTED,
                fg_color=BG_SURFACE_ALT,
                corner_radius=5,
                padx=6,
                pady=1
            ).pack(side="left", padx=(8, 0))
        elif not es_fixed:
            ctk.CTkLabel(
                meta_row,
                text="Carpeta no mapeada",
                font=ui_font(10, "bold"),
                text_color=ACCENT_WARNING,
                fg_color="#2b2312",
                corner_radius=5,
                padx=6,
                pady=1
            ).pack(side="left", padx=(8, 0))

        if not es_fixed and carpeta:
            locales = self._contar_setups_locales(carpeta, clases, coche_esp)
            if locales > 0:
                lbl_locales = ctk.CTkLabel(
                    meta_row,
                    text=f"{locales} en disco",
                    font=ui_font(10, "bold"),
                    text_color=ACCENT_SUCCESS,
                    fg_color="#122923",
                    corner_radius=5,
                    padx=6,
                    pady=1
                )
                lbl_locales.pack(side="left", padx=(8, 0))
                tip_locales = (
                    f"Setups guardados de {coche_esp} en {carpeta}"
                    if coche_esp
                    else f"Setups guardados en la carpeta {carpeta}"
                )
                ToolTip(lbl_locales, tip_locales)

        for clase in clases:
            fg_c, bg_c = COLORES_CLASE.get(clase, (ACCENT_INFO, BG_SURFACE_ALT))
            coche_clase = coches_por_clase.get(clase)
            etiqueta_clase = f"{clase} (ELMS)" if (coche_clase and "elms" in coche_clase.lower()) else clase
            ctk.CTkLabel(
                meta_row,
                text=etiqueta_clase.upper(),
                font=ui_font(10, "bold"),
                text_color=fg_c,
                fg_color=bg_c,
                corner_radius=5,
                padx=6,
                pady=1
            ).pack(side="left", padx=(6, 0))

        if coche_esp:
            ctk.CTkLabel(
                meta_row,
                text=coche_esp,
                font=ui_font(10),
                text_color=TEXT_MUTED
            ).pack(side="left", padx=(8, 0))

        # Bloque derecho: acciones de descarga (omitidas si es Fixed)
        action_box = ctk.CTkFrame(card, fg_color="transparent")
        action_box.pack(side="right", padx=(6, 12), pady=10)

        if es_fixed:
            ctk.CTkLabel(
                action_box,
                text="Sin setup personalizado",
                font=ui_font(11, slant="italic"),
                text_color=TEXT_MUTED
            ).pack(side="right")
            return

        if coche_esp and len(clases) == 1:
            btn = ctk.CTkButton(
                action_box,
                text="Descargar setup",
                width=136,
                height=30,
                corner_radius=8,
                fg_color=ACCENT_PRIMARY,
                hover_color=ACCENT_PRIMARY_HOVER,
                text_color=TEXT_PRIMARY,
                font=ui_font(11, "bold"),
                command=lambda c=carrera, cl=clases[0]: self.on_download(c, cl)
            )
            btn.pack(side="right")
            ToolTip(btn, f"Abrir descarga en el bot:\n{clases[0]} -> {coche_esp} -> {circuito}")
        elif len(clases) == 1:
            clase_unica = clases[0]
            btn = ctk.CTkButton(
                action_box,
                text=f"Descargar {clase_unica}",
                width=142,
                height=30,
                corner_radius=8,
                fg_color=ACCENT_PRIMARY,
                hover_color=ACCENT_PRIMARY_HOVER,
                text_color=TEXT_PRIMARY,
                font=ui_font(11, "bold"),
                command=lambda c=carrera, cl=clase_unica: self.on_download(c, cl)
            )
            btn.pack(side="right")
            ToolTip(btn, f"Abrir descarga en el bot:\n{clase_unica} -> elegir coche -> {circuito}")
        elif len(clases) > 1:
            # Botones compactos por cada clase elegible
            for clase in clases:
                coche_clase = coches_por_clase.get(clase)
                etiqueta_btn = f"{clase} (ELMS)" if (coche_clase and "elms" in coche_clase.lower()) else clase
                ancho_btn = 104 if len(etiqueta_btn) > 8 else 76
                btn = ctk.CTkButton(
                    action_box,
                    text=etiqueta_btn,
                    width=ancho_btn,
                    height=30,
                    corner_radius=8,
                    fg_color=BTN_NEUTRAL,
                    hover_color=ACCENT_PRIMARY,
                    text_color=TEXT_PRIMARY,
                    font=ui_font(11, "bold"),
                    command=lambda c=carrera, cl=clase: self.on_download(c, cl)
                )
                btn.pack(side="left", padx=(4, 0))
                tip_txt = (
                    f"Descargar setup de {coche_clase} para {circuito}"
                    if coche_clase
                    else f"Descargar setup de {clase} para {circuito}"
                )
                ToolTip(btn, tip_txt)
        else:
            btn = ctk.CTkButton(
                action_box,
                text="Abrir Bot",
                width=100,
                height=30,
                corner_radius=8,
                fg_color=BTN_NEUTRAL,
                hover_color=ACCENT_PRIMARY,
                text_color=TEXT_PRIMARY,
                font=ui_font(11, "bold"),
                command=lambda c=carrera: self.on_download(c, None)
            )
            btn.pack(side="right")
            ToolTip(btn, f"Abrir el menú del bot para buscar setup en {circuito}")
