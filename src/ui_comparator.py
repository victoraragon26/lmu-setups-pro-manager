import os
import customtkinter as ctk
from ui_widgets import ToolTip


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
            return

        frame_nav = ctk.CTkFrame(self, fg_color="transparent")
        frame_nav.pack(fill="x", pady=(0, 10))
        ctk.CTkButton(
            frame_nav,
            text="◀ Volver al Gestor",
            width=140,
            fg_color="#4a4a4a",
            hover_color="#333333",
            command=self.on_close
        ).pack(side="left")
        ctk.CTkLabel(
            frame_nav,
            text=f"Diferencias ({categoria_detectada})",
            font=("Arial", 20, "bold"),
            text_color="#3498db"
        ).pack(side="left", padx=30)

        self.tabs_comparador = ctk.CTkTabview(self)
        self.tabs_comparador.pack(fill="both", expand=True, pady=(0, 5))

        mapa_activo = self.analyzer.mappings.get(categoria_detectada, self.analyzer.mappings.get("LMGT3", {}))
        orden_tabs = list(mapa_activo.keys())

        str_base = nombre_base[:35] + "..." if len(nombre_base) > 35 else nombre_base
        str_nuevo = nombre_nuevo[:35] + "..." if len(nombre_nuevo) > 35 else nombre_nuevo

        for nombre_tab in orden_tabs:
            tab_frame = self.tabs_comparador.add(nombre_tab)
            scroll_tab = ctk.CTkScrollableFrame(tab_frame, fg_color="#1e1e1e", corner_radius=10)
            scroll_tab.pack(fill="both", expand=True)
            frame_hdr = ctk.CTkFrame(scroll_tab, fg_color="#333333", corner_radius=5)
            frame_hdr.pack(fill="x", pady=(0, 10))
            ctk.CTkLabel(frame_hdr, text="Parámetro", font=("Arial", 14, "bold"), width=330, anchor="w").grid(row=0, column=0, padx=10, pady=8)
            ctk.CTkLabel(frame_hdr, text=f"🔴 {str_base}", font=("Arial", 13, "bold"), width=200, text_color="#e74c3c", anchor="center").grid(row=0, column=1, padx=5, pady=8)
            ctk.CTkLabel(frame_hdr, text=f"🟢 {str_nuevo}", font=("Arial", 13, "bold"), width=200, text_color="#2ecc71", anchor="center").grid(row=0, column=2, padx=5, pady=8)

            datos_tab = self.diferencias.get(nombre_tab, {})
            if not datos_tab:
                ctk.CTkLabel(scroll_tab, text="No hay diferencias mecánicas.", font=("Arial", 14, "italic"), text_color="gray").pack(pady=60)
            else:
                self._dibujar_filas(datos_tab, scroll_tab)

    def _dibujar_filas(self, diccionario, parent_frame, prefijo=""):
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
                self._dibujar_filas(valor, parent_frame, prefijo="    ")