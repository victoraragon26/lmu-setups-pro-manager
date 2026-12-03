import math


class LMURaceEngineer:
    def __init__(self):
        # --- DICCIONARIO DE RESPUESTAS (INGENIERO DE PISTA) ---
        self.ia_respuestas = {
            "neumaticos_cada_parada": "🟢 Neumáticos: Cambio de 4 ruedas en cada parada.",
            "neumaticos_cada_n": "🔄 Neumáticos: Cambio programado cada {n} paradas (reutilizando gomas en los stints intermedios).",
            "neumaticos_optima": "🧠 Estrategia Óptima: Se han asignado {cambios} cambios de ruedas (quedan {sobrantes} neumáticos libres) según un desgaste de {desgaste:.2f}%/vuelta.",
            "neumaticos_sin_cambio": "🛞 Sin Cambio de Gomas: Se prioriza ahorrar tiempo en boxes manteniendo los mismos neumáticos.",
            "warmers_on": "🔥 Calentadores activos: Saldrás de boxes con temperatura óptima para empujar desde la primera curva.",
            "warmers_off": "❄️ Sin calentadores: Precaución en la vuelta de salida tras cambiar gomas (cuenta con ~2-3s de pérdida inicial).",
            "pilotos_solo": "👤 Carrera en Solitario: 1 piloto asignado a todos los stints.",
            "pilotos_relevos": "👥 Relevos de Piloto: {pilotos} pilotos para {stints} stints (~{stints_por_piloto} stints por piloto, asignados en orden cíclico).",
            "modo_safe": "🛡️ Margen de Seguridad (Safe Lap): Se aplica un +{margen_pct:.1f}% sobre el consumo base.",
            "modo_push": "🔥 Ritmo de Ataque (Push): Cálculo basado en consumo nominal limpio.",
            "ahorro_critico": "💡 ¡OPORTUNIDAD DE AHORRO! Si reduces {ahorro_gas} L y {ahorro_ev}% por vuelta (Lift & Coast), podrías ahorrarte 1 parada en boxes.",
            "empujar": "⏱️ Ritmo Estable: El margen para eliminar una parada exige demasiado ahorro; mantén el ritmo objetivo."
        }

    def calcular_estrategia_avanzada(
        self,
        duracion_min,
        tiempo_vuelta_seg,
        ev_vuelta,
        gas_vuelta,
        cap_tanque,
        num_pilotos,
        max_ev_pct=100.0,
        modo_seguro=True,
        estrategia_ruedas="cada_1",
        neumaticos_disponibles=14,
        desgaste_vuelta=1.0,
        usar_calentadores=False,
        pit_base_seg=45.0,
        cambio_gomas_seg=25.0,
        etiqueta_contexto="LMGT3"
    ):
        if duracion_min <= 0 or tiempo_vuelta_seg <= 0 or (ev_vuelta <= 0 and gas_vuelta <= 0) or cap_tanque <= 0 or max_ev_pct <= 0:
            return {"error": "Revisa los datos: duración, tiempo de vuelta, capacidades y consumos deben ser mayores que 0."}

        margen_factor = 1.03 if modo_seguro else 1.0
        gas_efectivo = gas_vuelta * margen_factor if gas_vuelta > 0 else 0.0
        ev_efectivo = ev_vuelta * margen_factor if ev_vuelta > 0 else 0.0

        vueltas_max_ev = math.floor(max_ev_pct / ev_efectivo) if ev_efectivo > 0 else 9999
        vueltas_max_gas = math.floor(cap_tanque / gas_efectivo) if gas_efectivo > 0 else 9999
        vueltas_max_stint = max(1, min(vueltas_max_ev, vueltas_max_gas))

        duracion_seg = duracion_min * 60.0
        vueltas_totales = max(1, math.ceil(duracion_seg / tiempo_vuelta_seg))

        stints_necesarios = max(1, math.ceil(vueltas_totales / vueltas_max_stint))
        paradas = stints_necesarios - 1

        vueltas_base = vueltas_totales // stints_necesarios
        vueltas_sobrantes = vueltas_totales % stints_necesarios

        stints = []
        ruedas_restantes = max(0, neumaticos_disponibles)
        vida_rueda = 100.0
        cambios_realizados = 0

        for i in range(stints_necesarios):
            vueltas_este_stint = vueltas_base + (1 if i < vueltas_sobrantes else 0)
            req_ev = min(max_ev_pct, vueltas_este_stint * ev_efectivo) if ev_efectivo > 0 else 0.0
            req_gas = min(cap_tanque, vueltas_este_stint * gas_efectivo) if gas_efectivo > 0 else 0.0
            desgaste_stint = vueltas_este_stint * max(0.0, desgaste_vuelta)

            if i == 0:
                cambia_ruedas = True
                if estrategia_ruedas == "optima":
                    ruedas_restantes = max(0, ruedas_restantes - 4)
                vida_rueda = max(0.0, 100.0 - desgaste_stint)
            else:
                if estrategia_ruedas == "sin_cambio":
                    cambia_ruedas = False
                elif estrategia_ruedas == "cada_1":
                    cambia_ruedas = True
                elif estrategia_ruedas == "cada_2":
                    cambia_ruedas = (i % 2 == 0)
                elif estrategia_ruedas == "cada_3":
                    cambia_ruedas = (i % 3 == 0)
                elif estrategia_ruedas == "cada_4":
                    cambia_ruedas = (i % 4 == 0)
                elif estrategia_ruedas == "optima":
                    if (vida_rueda - desgaste_stint) < 25.0 and ruedas_restantes >= 4:
                        cambia_ruedas = True
                        ruedas_restantes -= 4
                        cambios_realizados += 1
                    else:
                        cambia_ruedas = False
                else:
                    cambia_ruedas = True

                if cambia_ruedas:
                    vida_rueda = max(0.0, 100.0 - desgaste_stint)
                else:
                    vida_rueda = max(0.0, vida_rueda - desgaste_stint)

            pit_duracion = 0.0 if i == 0 else (pit_base_seg + (cambio_gomas_seg if cambia_ruedas else 0.0))
            piloto_idx = (i % max(1, num_pilotos)) + 1

            stints.append({
                "id": i + 1,
                "vueltas": vueltas_este_stint,
                "target_gas": round(gas_efectivo, 2),
                "target_ev": round(ev_efectivo, 2),
                "req_gas": round(req_gas, 1),
                "req_ev": round(req_ev, 1),
                "ruedas_nuevas": cambia_ruedas,
                "vida_fin_stint": round(vida_rueda, 1),
                "pit_seg": round(pit_duracion, 1),
                "piloto": f"Piloto {piloto_idx}",
                "modo": "SAFE" if modo_seguro else "PUSH"
            })

        # --- MOTOR DE DECISIONES (SELECCIÓN DE RESPUESTAS) ---
        consejos_ia = []

        if modo_seguro:
            consejos_ia.append(self.ia_respuestas["modo_safe"].format(margen_pct=(margen_factor - 1.0) * 100.0))
        else:
            consejos_ia.append(self.ia_respuestas["modo_push"])

        if estrategia_ruedas == "sin_cambio":
            consejos_ia.append(self.ia_respuestas["neumaticos_sin_cambio"])
        elif estrategia_ruedas == "cada_1":
            consejos_ia.append(self.ia_respuestas["neumaticos_cada_parada"])
        elif estrategia_ruedas in ("cada_2", "cada_3", "cada_4"):
            n_val = estrategia_ruedas.split("_")[1]
            consejos_ia.append(self.ia_respuestas["neumaticos_cada_n"].format(n=n_val))
        elif estrategia_ruedas == "optima":
            consejos_ia.append(
                self.ia_respuestas["neumaticos_optima"].format(
                    cambios=cambios_realizados,
                    sobrantes=ruedas_restantes,
                    desgaste=desgaste_vuelta
                )
            )
            consejos_ia.append(self.ia_respuestas["warmers_on"] if usar_calentadores else self.ia_respuestas["warmers_off"])

        if num_pilotos <= 1:
            consejos_ia.append(self.ia_respuestas["pilotos_solo"])
        else:
            st_pil = round(stints_necesarios / num_pilotos, 1)
            consejos_ia.append(
                self.ia_respuestas["pilotos_relevos"].format(
                    pilotos=num_pilotos,
                    stints=stints_necesarios,
                    stints_por_piloto=st_pil
                )
            )

        if stints_necesarios > 1:
            vueltas_sin_parada_extra = vueltas_max_stint * (stints_necesarios - 1)
            vueltas_exceso = vueltas_totales - vueltas_sin_parada_extra
            if 0 < vueltas_exceso <= 2:
                nuevo_target_gas = (cap_tanque / (vueltas_max_stint + 1)) if gas_efectivo > 0 else 0.0
                nuevo_target_ev = (max_ev_pct / (vueltas_max_stint + 1)) if ev_efectivo > 0 else 0.0
                ahorro_gas_nec = max(0.0, gas_efectivo - nuevo_target_gas)
                ahorro_ev_nec = max(0.0, ev_efectivo - nuevo_target_ev)
                consejos_ia.append(
                    self.ia_respuestas["ahorro_critico"].format(
                        ahorro_gas=round(ahorro_gas_nec, 2),
                        ahorro_ev=round(ahorro_ev_nec, 1)
                    )
                )
            else:
                consejos_ia.append(self.ia_respuestas["empujar"])

        tiempo_total_pit_seg = round(sum(s["pit_seg"] for s in stints), 1)
        gas_total_est = round(sum(s["req_gas"] for s in stints), 1)
        ev_total_est = round(sum(s["req_ev"] for s in stints), 1)

        return {
            "resumen": {
                "contexto": etiqueta_contexto,
                "vueltas_totales": vueltas_totales,
                "total_stints": stints_necesarios,
                "pitstops": paradas,
                "tiempo_pit_total_seg": tiempo_total_pit_seg,
                "gas_total": gas_total_est,
                "ev_total": ev_total_est
            },
            "consejos": consejos_ia,
            "stints": stints
        }