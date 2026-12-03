import customtkinter as ctk
from ui_widgets import ToolTip, CTkSpinbox


class StrategyTab(ctk.CTkFrame):
    def __init__(self, master, engineer, pit_times):
        super().__init__(master, fg_color="transparent")
        self.engineer = engineer
        self.pit_times = pit_times
        self.form_visible = True
        self._construir_ui()

    def _construir_ui(self):
        # Barra compacta para plegar/desplegar parámetros (oculta inicialmente)
        self.bar_collapsed = ctk.CTkFrame(self, fg_color="#1e1e1e", corner_radius=8)
        self.lbl_collapsed_info = ctk.CTkLabel(
            self.bar_collapsed,
            text="Parámetros ocultos",
            font=("Arial", 12, "bold"),
            text_color="#aaaaaa"
        )
        self.lbl_collapsed_info.pack(side="left", padx=12, pady=6)

        ctk.CTkButton(
            self.bar_collapsed,
            text="▼ Editar parámetros",
            font=("Arial", 12, "bold"),
            width=150,
            height=28,
            fg_color="#1f538d",
            hover_color="#14375e",
            command=self.mostrar_formulario
        ).pack(side="right", padx=(6, 10), pady=6)

        ctk.CTkButton(
            self.bar_collapsed,
            text="↺ Resetear",
            font=("Arial", 12, "bold"),
            width=95,
            height=28,
            fg_color="#4a4a4a",
            hover_color="#333333",
            command=self.resetear_estrategia
        ).pack(side="right", padx=4, pady=6)

        # Formulario principal de parámetros
        self.form_frame = ctk.CTkFrame(self, fg_color="#1e1e1e", corner_radius=8)
        self.form_frame.pack(pady=8, padx=10, fill="x")

        # Fila 0: Clase y Circuito
        ctk.CTkLabel(self.form_frame, text="Clase:", font=("Arial", 12, "bold")).grid(row=0, column=0, padx=8, pady=6, sticky="e")
        self.combo_clase_est = ctk.CTkOptionMenu(
            self.form_frame,
            values=["Hypercar / LMGT3", "LMP2 / LMP3 / GTE"],
            command=self.actualizar_ui_clase,
            width=165
        )
        self.combo_clase_est.set("Hypercar / LMGT3")
        self.combo_clase_est.grid(row=0, column=1, padx=8, pady=6, sticky="w")

        ctk.CTkLabel(self.form_frame, text="Circuito:", font=("Arial", 12, "bold")).grid(row=0, column=2, padx=8, pady=6, sticky="e")
        lista_circuitos = list(self.pit_times.keys())
        self.combo_circuito_est = ctk.CTkOptionMenu(
            self.form_frame,
            values=lista_circuitos,
            command=self.actualizar_pit_por_circuito,
            width=175
        )
        self.combo_circuito_est.set(lista_circuitos[0])
        self.combo_circuito_est.grid(row=0, column=3, padx=8, pady=6, sticky="w")

        # Fila 1: Duración Carrera y Tiempo Vuelta
        ctk.CTkLabel(self.form_frame, text="Duración Carrera:", font=("Arial", 12, "bold")).grid(row=1, column=0, padx=8, pady=6, sticky="e")
        dur_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        dur_frame.grid(row=1, column=1, padx=8, pady=6, sticky="w")
        self.inp_dur_hrs = CTkSpinbox(dur_frame, width=72, step_size=1, min_val=0, max_val=24, default=1)
        self.inp_dur_hrs.pack(side="left", padx=(0, 4))
        ctk.CTkLabel(dur_frame, text="h", text_color="gray").pack(side="left", padx=(0, 8))
        self.inp_dur_mins = CTkSpinbox(dur_frame, width=72, step_size=5, min_val=0, max_val=59, default=0)
        self.inp_dur_mins.pack(side="left", padx=(0, 4))
        ctk.CTkLabel(dur_frame, text="m", text_color="gray").pack(side="left")

        ctk.CTkLabel(self.form_frame, text="Tiempo Vuelta:", font=("Arial", 12, "bold")).grid(row=1, column=2, padx=8, pady=6, sticky="e")
        lap_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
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
        ctk.CTkLabel(self.form_frame, text="Gasolina/Vuelta (L):", font=("Arial", 12, "bold")).grid(row=2, column=0, padx=8, pady=6, sticky="e")
        self.inp_gas = CTkSpinbox(self.form_frame, width=140, step_size=0.1, min_val=0, max_val=50, default=3.0, decimals=2)
        self.inp_gas.grid(row=2, column=1, padx=8, pady=6, sticky="w")

        ctk.CTkLabel(self.form_frame, text="E. Virtual/Vuelta (%):", font=("Arial", 12, "bold")).grid(row=2, column=2, padx=8, pady=6, sticky="e")
        self.inp_ev = CTkSpinbox(self.form_frame, width=140, step_size=0.1, min_val=0, max_val=100, default=0.0, decimals=2)
        self.inp_ev.grid(row=2, column=3, padx=8, pady=6, sticky="w")

        # Fila 3: Capacidad tanque y Máx Energía Virtual
        ctk.CTkLabel(self.form_frame, text="Capacidad Tanque (L):", font=("Arial", 12, "bold")).grid(row=3, column=0, padx=8, pady=6, sticky="e")
        self.inp_tanque = CTkSpinbox(self.form_frame, width=140, step_size=1, min_val=1, max_val=200, default=100)
        self.inp_tanque.grid(row=3, column=1, padx=8, pady=6, sticky="w")

        ctk.CTkLabel(self.form_frame, text="Máx E. Virtual (%):", font=("Arial", 12, "bold")).grid(row=3, column=2, padx=8, pady=6, sticky="e")
        self.inp_max_ev = CTkSpinbox(self.form_frame, width=140, step_size=1, min_val=1, max_val=100, default=100)
        self.inp_max_ev.grid(row=3, column=3, padx=8, pady=6, sticky="w")

        # Fila 4: Pilotos y Pit base / Gomas
        ctk.CTkLabel(self.form_frame, text="Número de Pilotos:", font=("Arial", 12, "bold")).grid(row=4, column=0, padx=8, pady=6, sticky="e")
        self.inp_pilotos = CTkSpinbox(self.form_frame, width=140, step_size=1, min_val=1, max_val=6, default=1)
        self.inp_pilotos.grid(row=4, column=1, padx=8, pady=6, sticky="w")

        lbl_pit = ctk.CTkLabel(self.form_frame, text="Pit base / Gomas (s) ⓘ:", font=("Arial", 12, "bold"))
        lbl_pit.grid(row=4, column=2, padx=8, pady=6, sticky="e")
        ToolTip(
            lbl_pit,
            "Pit base: pérdida estimada de pit lane (se rellena según el circuito).\n"
            "Gomas: tiempo extra al cambiar las 4 ruedas (~12s en LMU)."
        )

        pit_sub = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        pit_sub.grid(row=4, column=3, padx=8, pady=6, sticky="w")
        self.inp_pit_base = CTkSpinbox(pit_sub, width=78, step_size=1, min_val=0, max_val=300, default=self.pit_times.get(lista_circuitos[0], 35))
        self.inp_pit_base.pack(side="left", padx=(0, 6))
        self.inp_pit_gomas = CTkSpinbox(pit_sub, width=78, step_size=1, min_val=0, max_val=120, default=12)
        self.inp_pit_gomas.pack(side="left")

        # Fila 5: Estrategia ruedas y Checkbox Safe Lap (+1 vuelta)
        ctk.CTkLabel(self.form_frame, text="Estrategia ruedas:", font=("Arial", 12, "bold")).grid(row=5, column=0, padx=8, pady=6, sticky="e")
        self.combo_est_ruedas = ctk.CTkOptionMenu(
            self.form_frame,
            values=[
                "Calcular estrategia óptima",
                "Sin cambio de ruedas",
                "Cambiar en cada parada",
                "Cambiar cada 2 paradas",
                "Cambiar cada 3 paradas",
                "Cambiar cada 4 paradas"
            ],
            command=self.actualizar_ui_ruedas,
            width=210
        )
        self.combo_est_ruedas.set("Cambiar en cada parada")
        self.combo_est_ruedas.grid(row=5, column=1, padx=8, pady=6, sticky="w")

        self.var_safe_lap = ctk.BooleanVar(value=True)
        self.chk_safe_lap = ctk.CTkCheckBox(
            self.form_frame,
            text="Safe Lap (+1 vuelta extra) ⓘ",
            variable=self.var_safe_lap,
            font=("Arial", 12, "bold")
        )
        self.chk_safe_lap.grid(row=5, column=2, columnspan=2, padx=12, pady=6, sticky="w")
        ToolTip(
            self.chk_safe_lap,
            "Añade 1 vuelta adicional al cálculo total de la carrera\n"
            "para evitar quedarte sin combustible si el líder cruza meta antes de 0:00."
        )

        # Fila 6: Panel dinámico para "Calcular estrategia óptima"
        self.frame_optima = ctk.CTkFrame(self.form_frame, fg_color="#252525", corner_radius=6)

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

        self.frame_desgaste_det = ctk.CTkFrame(self.frame_optima, fg_color="transparent")
        for idx, (lbl, attr) in enumerate([("DI %:", "inp_wear_fl"), ("DD %:", "inp_wear_fr"), ("TI %:", "inp_wear_rl"), ("TD %:", "inp_wear_rr")]):
            ctk.CTkLabel(self.frame_desgaste_det, text=lbl, font=("Arial", 11, "bold"), text_color="gray").grid(row=0, column=idx*2, padx=(8, 2), pady=4)
            ent = CTkSpinbox(self.frame_desgaste_det, width=78, step_size=0.1, min_val=0, max_val=25, default=1.00, decimals=2)
            ent.grid(row=0, column=idx*2 + 1, padx=(0, 8), pady=4)
            setattr(self, attr, ent)

        # Fila 7: Botones de Resetear y Generar Estrategia
        btn_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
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

        # Zona de resultados
        self.frame_resultados_estrategia = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_resultados_estrategia.pack(fill="both", expand=True)

        self.frame_resumen = ctk.CTkFrame(self.frame_resultados_estrategia, fg_color="#1e1e1e", corner_radius=8)
        self.frame_resumen.pack(pady=(4, 8), padx=10, fill="x")

        ctk.CTkLabel(
            self.frame_resumen,
            text="Introduce los parámetros de carrera y pulsa Generar Estrategia.",
            font=("Arial", 13),
            text_color="gray"
        ).pack(pady=12, padx=12, anchor="w")

        self.scroll_stints = ctk.CTkScrollableFrame(self.frame_resultados_estrategia, fg_color="#1a1a1a")
        self.scroll_stints.pack(fill="both", expand=True, padx=5, pady=5)

    def ocultar_formulario(self, texto_resumen_barra=""):
        if self.form_visible:
            self.form_frame.pack_forget()
            self.lbl_collapsed_info.configure(text=texto_resumen_barra or "Parámetros de carrera ocultos")
            self.bar_collapsed.pack(before=self.frame_resultados_estrategia, pady=(8, 4), padx=10, fill="x")
            self.form_visible = False

    def mostrar_formulario(self):
        if not self.form_visible:
            self.bar_collapsed.pack_forget()
            self.form_frame.pack(before=self.frame_resultados_estrategia, pady=8, padx=10, fill="x")
            self.form_visible = True

    def actualizar_pit_por_circuito(self, circuito):
        self.inp_pit_base.set(self.pit_times.get(circuito, 35))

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
        self.mostrar_formulario()
        self.combo_clase_est.set("Hypercar / LMGT3")
        self.actualizar_ui_clase("Hypercar / LMGT3")
        primer_circuito = list(self.pit_times.keys())[0]
        self.combo_circuito_est.set(primer_circuito)
        self.actualizar_pit_por_circuito(primer_circuito)
        self.var_safe_lap.set(True)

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
        self.inp_pit_gomas.set(12)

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
        for w in self.frame_resumen.winfo_children():
            w.destroy()
        ctk.CTkLabel(
            self.frame_resumen,
            text="Introduce los parámetros de carrera y pulsa Generar Estrategia.",
            font=("Arial", 13),
            text_color="gray"
        ).pack(pady=12, padx=12, anchor="w")

    def _to_float(self, texto, default=0.0):
        t = texto.strip().replace(",", ".")
        return float(t) if t else default

    def ejecutar_estrategia(self):
        try:
            clase_sel = self.combo_clase_est.get()
            circuito_sel = self.combo_circuito_est.get()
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
            pit_base = self._to_float(self.inp_pit_base.get(), 35.0)
            pit_gomas = self._to_float(self.inp_pit_gomas.get(), 12.0)

            modo_seguro = self.var_safe_lap.get()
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
                etiqueta_contexto=f"{clase_sel} | {circuito_sel}"
            )

            for w in self.frame_resumen.winfo_children():
                w.destroy()

            if "error" in resultado:
                ctk.CTkLabel(
                    self.frame_resumen,
                    text=resultado["error"],
                    font=("Arial", 13, "bold"),
                    text_color="#e74c3c"
                ).pack(pady=12, padx=12, anchor="w")
                return

            # Plegar el formulario automáticamente para dar protagonismo a los stints
            dur_txt = f"{int(hrs)}h {int(mins)}m" if mins > 0 else f"{int(hrs)}h"
            vuelta_txt = f"{int(lap_m)}:{int(lap_s):02d}.{int(lap_ms):03d}"
            self.ocultar_formulario(
                f"Configuración: {clase_sel} en {circuito_sel}  |  Duración: {dur_txt}  |  Vuelta: {vuelta_txt}  |  Gas: {gas:.2f} L/v"
            )

            for w in self.scroll_stints.winfo_children():
                w.destroy()

            res = resultado["resumen"]

            # 1. Barra superior de métricas clave
            barra_kpi = ctk.CTkFrame(self.frame_resumen, fg_color="#262626", corner_radius=6)
            barra_kpi.pack(fill="x", padx=10, pady=(10, 6))

            ev_txt = f"   |   EV Total: {res['ev_total']}%" if usa_ve else ""
            txt_kpi = (
                f"{res['contexto']}   |   "
                f"Vueltas: {res['vueltas_totales']}   |   "
                f"Stints: {res['total_stints']}   |   "
                f"Paradas: {res['pitstops']}   |   "
                f"Pit Total: {res['tiempo_pit_total_seg']}s   |   "
                f"Gas Total: {res['gas_total']} L{ev_txt}"
            )
            ctk.CTkLabel(
                barra_kpi,
                text=txt_kpi,
                font=("Arial", 13, "bold"),
                text_color="#ffffff"
            ).pack(pady=8, padx=12, anchor="w")

            # 2. Bloque de Análisis del Ingeniero
            ctk.CTkLabel(
                self.frame_resumen,
                text="ANÁLISIS DEL INGENIERO",
                font=("Arial", 11, "bold"),
                text_color="#4fc3f7"
            ).pack(padx=14, pady=(4, 2), anchor="w")

            for consejo in resultado["consejos"]:
                ctk.CTkLabel(
                    self.frame_resumen,
                    text=f"•  {consejo}",
                    font=("Arial", 12),
                    text_color="#dcdcdc",
                    justify="left",
                    wraplength=840
                ).pack(padx=18, pady=2, anchor="w")

            ctk.CTkFrame(self.frame_resumen, fg_color="transparent", height=6).pack()

            row_idx, col_idx = 0, 0
            for stint in resultado["stints"]:
                self.dibujar_tarjeta_stint(self.scroll_stints, stint, row_idx, col_idx)
                col_idx += 1
                if col_idx > 1:
                    col_idx = 0
                    row_idx += 1

        except ValueError:
            for w in self.frame_resumen.winfo_children():
                w.destroy()
            ctk.CTkLabel(
                self.frame_resumen,
                text="Error: Introduce valores numéricos válidos.",
                font=("Arial", 13, "bold"),
                text_color="#e74c3c"
            ).pack(pady=12, padx=12, anchor="w")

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

        target_ev_txt = f"   |   EV: {stint_data['target_ev']}%" if stint_data["target_ev"] > 0 else ""
        req_ev_txt = f"   |   EV: {stint_data['req_ev']:.1f}%" if stint_data["req_ev"] > 0 else ""

        ctk.CTkLabel(left_col, text="TARGET (PER LAP)", font=("Arial", 10, "bold"), text_color="gray").pack(anchor="w")
        ctk.CTkLabel(
            left_col,
            text=f"Gas: {stint_data['target_gas']} L{target_ev_txt}",
            font=("Arial", 13, "bold"),
            text_color="white"
        ).pack(anchor="w", pady=(0, 8))

        ctk.CTkLabel(left_col, text="REQUIREMENTS", font=("Arial", 10, "bold"), text_color="gray").pack(anchor="w")
        ctk.CTkLabel(
            left_col,
            text=f"Gas: {stint_data['req_gas']:.1f} L{req_ev_txt}",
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