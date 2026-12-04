import os
import customtkinter as ctk
from ui_widgets import (
    BG_APP,
    BG_SURFACE,
    BG_SURFACE_ALT,
    BORDER_SUBTLE,
    BORDER_ACCENT,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    TEXT_MUTED,
    ACCENT_PRIMARY,
    ACCENT_DANGER,
    ACCENT_SUCCESS,
    ACCENT_INFO,
    BTN_NEUTRAL,
    BTN_NEUTRAL_HOVER,
    SmoothScrollableFrame,
    ToolTip,
    ui_font,
)


class SetupComparatorView(ctk.CTkFrame):
    def __init__(self, master, analyzer, ruta_base, ruta_nuevo, coche_base, on_close):
        super().__init__(master, fg_color="transparent")
        self.analyzer = analyzer
        self.on_close = on_close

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

        self.diferencias = self.analyzer.get_differences(ruta_base, ruta_nuevo, categoria_detectada)
        if "error" in self.diferencias:
            err_card = ctk.CTkFrame(self, fg_color=BG_SURFACE, corner_radius=12, border_width=1, border_color=BORDER_SUBTLE)
            err_card.pack(fill="both", expand=True, padx=10, pady=10)
            ctk.CTkButton(
                err_card, text="< Volver al Gestor", width=150, height=34, corner_radius=8,
                fg_color=BTN_NEUTRAL, hover_color=BTN_NEUTRAL_HOVER, command=self.on_close
            ).pack(anchor="w", padx=16, pady=16)
            ctk.CTkLabel(err_card, text=self.diferencias["error"], font=ui_font(14, "bold"), text_color=ACCENT_DANGER).pack(pady=40)
            return

        self.str_base = nombre_base[:34] + "..." if len(nombre_base) > 34 else nombre_base
        self.str_nuevo = nombre_nuevo[:34] + "..." if len(nombre_nuevo) > 34 else nombre_nuevo
        total_difs = self._contar_diferencias(self.diferencias)

        # Cabecera moderna
        header_card = ctk.CTkFrame(self, fg_color=BG_SURFACE, corner_radius=12, border_width=1, border_color=BORDER_SUBTLE)
        header_card.pack(fill="x", pady=(0, 10))

        ctk.CTkButton(
            header_card,
            text="< Volver al Gestor",
            width=145,
            height=34,
            corner_radius=8,
            fg_color=BTN_NEUTRAL,
            hover_color=BTN_NEUTRAL_HOVER,
            text_color=TEXT_PRIMARY,
            font=ui_font(12, "bold"),
            command=self.on_close
        ).pack(side="left", padx=12, pady=10)

        ctk.CTkLabel(
            header_card,
            text="Comparador de Setups",
            font=ui_font(17, "bold"),
            text_color=TEXT_PRIMARY
        ).pack(side="left", padx=(6, 10))

        ctk.CTkLabel(
            header_card,
            text=categoria_detectada.upper(),
            font=ui_font(11, "bold"),
            text_color=ACCENT_INFO,
            fg_color=BG_SURFACE_ALT,
            corner_radius=6,
            padx=10,
            pady=3
        ).pack(side="left", padx=4)

        badge_color = ACCENT_DANGER if total_difs > 0 else ACCENT_SUCCESS
        ctk.CTkLabel(
            header_card,
            text=f"{total_difs} diferencias",
            font=ui_font(11, "bold"),
            text_color=badge_color,
            fg_color=BG_SURFACE_ALT,
            corner_radius=6,
            padx=10,
            pady=3
        ).pack(side="left", padx=6)

        self.var_solo_dif = ctk.BooleanVar(value=False)
        self.switch_dif = ctk.CTkSwitch(
            header_card,
            text="Solo diferencias",
            variable=self.var_solo_dif,
            command=self._on_filtro_diferencias,
            font=ui_font(12, "bold"),
            text_color=TEXT_SECONDARY,
            progress_color=ACCENT_PRIMARY
        )
        self.switch_dif.pack(side="right", padx=14)

        # Pestañas por categoría con carga diferida (lazy rendering)
        self.tabs_comparador = ctk.CTkTabview(
            self,
            fg_color=BG_SURFACE,
            border_width=1,
            border_color=BORDER_SUBTLE,
            corner_radius=12,
            segmented_button_fg_color=BG_APP,
            segmented_button_selected_color=ACCENT_PRIMARY,
            segmented_button_selected_hover_color=ACCENT_PRIMARY,
            segmented_button_unselected_color=BG_SURFACE_ALT,
            segmented_button_unselected_hover_color=BTN_NEUTRAL_HOVER,
            text_color=TEXT_PRIMARY,
            command=self._on_tab_change
        )
        self.tabs_comparador.pack(fill="both", expand=True)

        mapa_activo = self.analyzer.mappings.get(categoria_detectada, self.analyzer.mappings.get("LMGT3", {}))
        self._orden_tabs = list(mapa_activo.keys())
        self._tab_scrolls = {}
        self._rendered_tabs = set()

        for nombre_tab in self._orden_tabs:
            tab_frame = self.tabs_comparador.add(nombre_tab)
            scroll_tab = SmoothScrollableFrame(tab_frame, fg_color=BG_APP, corner_radius=8, scroll_speed=5)
            scroll_tab.pack(fill="both", expand=True, padx=4, pady=4)
            self._tab_scrolls[nombre_tab] = scroll_tab

        if self._orden_tabs:
            self._render_tab(self._orden_tabs[0])

    def _contar_diferencias(self, nodo):
        total = 0
        for val in nodo.values():
            if isinstance(val, dict) and "base" in val and "nuevo" in val:
                if val.get("es_diferente", False):
                    total += 1
            elif isinstance(val, dict):
                total += self._contar_diferencias(val)
        return total

    def _on_tab_change(self):
        tab_actual = self.tabs_comparador.get()
        if tab_actual and tab_actual not in self._rendered_tabs:
            self._render_tab(tab_actual)

    def _on_filtro_diferencias(self):
        self._rendered_tabs.clear()
        tab_actual = self.tabs_comparador.get()
        if tab_actual:
            self._render_tab(tab_actual)

    def _filtrar_nodo(self, nodo):
        filtrado = {}
        for clave, val in nodo.items():
            if isinstance(val, dict) and "base" in val and "nuevo" in val:
                if val.get("es_diferente", False):
                    filtrado[clave] = val
            elif isinstance(val, dict):
                sub = self._filtrar_nodo(val)
                if sub:
                    filtrado[clave] = sub
        return filtrado

    def _render_tab(self, nombre_tab):
        scroll_tab = self._tab_scrolls.get(nombre_tab)
        if not scroll_tab:
            return
        for w in scroll_tab.winfo_children():
            w.destroy()

        frame_hdr = ctk.CTkFrame(scroll_tab, fg_color=BG_SURFACE_ALT, corner_radius=8, border_width=1, border_color=BORDER_SUBTLE)
        frame_hdr.pack(fill="x", pady=(2, 8), padx=4)
        frame_hdr.grid_columnconfigure(0, weight=2, minsize=300)
        frame_hdr.grid_columnconfigure(1, weight=1, minsize=190)
        frame_hdr.grid_columnconfigure(2, weight=1, minsize=190)

        ctk.CTkLabel(frame_hdr, text="PARÁMETRO", font=ui_font(11, "bold"), text_color=TEXT_SECONDARY, anchor="w").grid(row=0, column=0, padx=14, pady=9, sticky="w")
        ctk.CTkLabel(frame_hdr, text=f"BASE: {self.str_base}", font=ui_font(11, "bold"), text_color="#f87171", anchor="center").grid(row=0, column=1, padx=8, pady=9)
        ctk.CTkLabel(frame_hdr, text=f"NUEVO: {self.str_nuevo}", font=ui_font(11, "bold"), text_color="#34d399", anchor="center").grid(row=0, column=2, padx=8, pady=9)

        datos_tab = self.diferencias.get(nombre_tab, {})
        if self.var_solo_dif.get() and datos_tab:
            datos_tab = self._filtrar_nodo(datos_tab)

        if not datos_tab:
            msg = "No hay diferencias en esta sección." if self.var_solo_dif.get() else "No hay diferencias mecánicas."
            ctk.CTkLabel(scroll_tab, text=msg, font=ui_font(13, slant="italic"), text_color=TEXT_MUTED).pack(pady=60)
        else:
            self._dibujar_filas(datos_tab, scroll_tab)

        scroll_tab.scroll_to_top()
        self._rendered_tabs.add(nombre_tab)

    def _dibujar_filas(self, diccionario, parent_frame, prefijo=""):
        row_idx = 0
        for clave, valor in diccionario.items():
            if isinstance(valor, dict) and "base" in valor and "nuevo" in valor:
                es_dif = valor.get("es_diferente", False)
                bg_color = "#1b2333" if es_dif else (BG_SURFACE if row_idx % 2 == 0 else "transparent")
                fila = ctk.CTkFrame(parent_frame, fg_color=bg_color, corner_radius=6)
                fila.pack(fill="x", pady=1, padx=4)
                fila.grid_columnconfigure(0, weight=2, minsize=300)
                fila.grid_columnconfigure(1, weight=1, minsize=190)
                fila.grid_columnconfigure(2, weight=1, minsize=190)

                if es_dif:
                    param_color, col_base, col_nuevo, font_weight = TEXT_PRIMARY, "#f87171", "#34d399", "bold"
                else:
                    param_color, col_base, col_nuevo, font_weight = TEXT_SECONDARY, TEXT_SECONDARY, TEXT_SECONDARY, "normal"

                lbl_param = ctk.CTkLabel(
                    fila,
                    text=f"{prefijo}{clave}",
                    font=ui_font(12, "bold" if es_dif else "normal"),
                    anchor="w",
                    text_color=param_color
                )
                lbl_param.grid(row=0, column=0, padx=14, pady=5, sticky="w")

                desc = self.analyzer.tooltips.get(clave)
                if desc:
                    ToolTip(lbl_param, desc)

                ctk.CTkLabel(
                    fila, text=str(valor["base"]),
                    font=ui_font(12, font_weight, mono=True),
                    text_color=col_base
                ).grid(row=0, column=1, padx=8, pady=5)
                ctk.CTkLabel(
                    fila, text=str(valor["nuevo"]),
                    font=ui_font(12, font_weight, mono=True),
                    text_color=col_nuevo
                ).grid(row=0, column=2, padx=8, pady=5)
                row_idx += 1
            elif isinstance(valor, dict):
                lbl_cat = ctk.CTkLabel(
                    parent_frame,
                    text=f"  {clave}".upper(),
                    font=ui_font(11, "bold"),
                    text_color=ACCENT_INFO,
                    anchor="w",
                    fg_color=BG_SURFACE_ALT,
                    corner_radius=6
                )
                lbl_cat.pack(fill="x", pady=(14, 4), padx=4, ipady=4)
                self._dibujar_filas(valor, parent_frame, prefijo="  ")
