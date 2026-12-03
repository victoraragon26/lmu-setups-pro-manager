import os
import json

# --- DICCIONARIO DE TOOLTIPS EN ESPAÑOL ---
DEFAULT_TOOLTIPS = {
    "Combustible cargado": "Cantidad de litros de combustible en el depósito para el inicio de la sesión.",
    "Distribución de frenada": "Reparto de frenada (Brake Bias). Valores menores envían más fuerza atrás.",
    "Altura del chasis Izq": "Distancia al suelo. Más bajo genera más carga aerodinámica pero mayor riesgo de tocar fondo.",
    "Altura del chasis Der": "Distancia al suelo. Más bajo genera más carga aerodinámica pero mayor riesgo de tocar fondo.",
    "Control de tracción": "Nivel de intervención del TC. Corta la potencia del motor cuando las ruedas patinan.",
    "Precarga": "Bloqueo inicial del diferencial. Afecta a la estabilidad al entrar y salir de las curvas.",
    "Barra antivuelco": "Rigidez lateral de la suspensión (Anti-Roll Bar). Afecta al subviraje/sobreviraje en curva.",
    "Alerón trasero": "Carga aerodinámica en el eje trasero. Mayor valor = más agarre en curva lenta, menos velocidad punta.",
    "Convergencia Izquierda": "Ángulo Toe. Afecta a la estabilidad en recta y a la agilidad de entrada a curva.",
    "Caída Izquierda": "Ángulo Camber. Más negativo = más agarre en paso por curva, pero peor tracción en recta."
}

# --- TIEMPOS ESTIMADOS DE PÉRDIDA EN PIT LANE POR CIRCUITO (SEGUNDOS) ---
DEFAULT_PIT_TIMES = {
    "Personalizado": 35,
    "Bahrain": 38,
    "COTA": 36,
    "Fuji": 34,
    "Imola": 35,
    "Interlagos": 32,
    "Le Mans": 45,
    "Lusail (Qatar)": 36,
    "Monza": 30,
    "Portimão": 31,
    "Sebring": 37,
    "Spa-Francorchamps": 44,
}

# --- PLANTILLAS MULTI-CATEGORÍA ---
BASE_TABS = {
    "RUEDAS Y FRENOS": {
        "RUEDAS DELANTERAS": [
            ["Compuesto Izquierdo", "CompoundSetting", "frontleft"],
            ["Compuesto Derecho", "CompoundSetting", "frontright"],
            ["Presión Izquierda", "PressureSetting", "frontleft"],
            ["Presión Derecha", "PressureSetting", "frontright"],
            ["Caída Izquierda", "CamberSetting", "frontleft"],
            ["Caída Derecha", "CamberSetting", "frontright"]
        ],
        "RUEDAS TRASERAS": [
            ["Compuesto Izquierdo", "CompoundSetting", "rearleft"],
            ["Compuesto Derecho", "CompoundSetting", "rearright"],
            ["Presión Izquierda", "PressureSetting", "rearleft"],
            ["Presión Derecha", "PressureSetting", "rearright"],
            ["Caída Izquierda", "CamberSetting", "rearleft"],
            ["Caída Derecha", "CamberSetting", "rearright"]
        ],
        "FRENOS": [
            ["Distribución de frenada", "RearBrakeSetting", "controls"],
            ["Fuerza max pedal", "BrakePressureSetting", "controls"],
            ["Conducto delantero", "BrakeDuctSetting", "bodyaero"],
            ["Conducto trasero", "BrakeDuctRearSetting", "bodyaero"],
            ["Frenos antibloqueo (ABS)", "AntilockBrakeSystemMapSetting", "controls"]
        ]
    },
    "SUSPENSIÓN": {
        "SUSPENSIÓN DELANTERA": [
            ["Índice de muelles Izq", "SpringSetting", "frontleft"],
            ["Índice de muelles Der", "SpringSetting", "frontright"],
            ["Topes Izquierdo", "PackerSetting", "frontleft"],
            ["Topes Derecho", "PackerSetting", "frontright"],
            ["Altura del chasis Izq", "RideHeightSetting", "frontleft"],
            ["Altura del chasis Der", "RideHeightSetting", "frontright"]
        ],
        "SUSPENSIÓN TRASERA": [
            ["Índice de muelles Izq", "SpringSetting", "rearleft"],
            ["Índice de muelles Der", "SpringSetting", "rearright"],
            ["Topes Izquierdo", "PackerSetting", "rearleft"],
            ["Topes Derecho", "PackerSetting", "rearright"],
            ["Altura del chasis Izq", "RideHeightSetting", "rearleft"],
            ["Altura del chasis Der", "RideHeightSetting", "rearright"]
        ]
    },
    "AMORTIGUADORES": {
        "SUSPENSIÓN DELANTERA": [
            ["Compresión lenta Izq", "SlowBumpSetting", "frontleft"],
            ["Compresión lenta Der", "SlowBumpSetting", "frontright"],
            ["Rebote lento Izq", "SlowReboundSetting", "frontleft"],
            ["Rebote lento Der", "SlowReboundSetting", "frontright"],
            ["Compresión rápida Izq", "FastBumpSetting", "frontleft"],
            ["Compresión rápida Der", "FastBumpSetting", "frontright"],
            ["Rebote rápido Izq", "FastReboundSetting", "frontleft"],
            ["Rebote rápido Der", "FastReboundSetting", "frontright"]
        ],
        "SUSPENSIÓN TRASERA": [
            ["Compresión lenta Izq", "SlowBumpSetting", "rearleft"],
            ["Compresión lenta Der", "SlowBumpSetting", "rearright"],
            ["Rebote lento Izq", "SlowReboundSetting", "rearleft"],
            ["Rebote lento Der", "SlowReboundSetting", "rearright"],
            ["Compresión rápida Izq", "FastBumpSetting", "rearleft"],
            ["Compresión rápida Der", "FastBumpSetting", "rearright"],
            ["Rebote rápido Izq", "FastReboundSetting", "rearleft"],
            ["Rebote rápido Der", "FastReboundSetting", "rearright"]
        ]
    }
}

DEFAULT_MAPPINGS = {
    "LMGT3": {
        "BÁSICA": {
            "ENERGÍA VIRTUAL": [
                ["Energía virtual", "VirtualEnergySetting", "general"],
                ["Combustible cargado", "FuelSetting", "general"]
            ],
            "ELECTRÓNICA": [
                ["Distribución de frenada", "RearBrakeSetting", "controls"],
                ["ABS", "AntilockBrakeSystemMapSetting", "controls"],
                ["Control de tracción", "TCPowerCutMapSetting", "controls"],
                ["Menor potencia del CT", "TractionControlMapSetting", "controls"],
                ["Ángulo de deslizamiento CT", "TCSlipAngleMapSetting", "controls"]
            ],
            "AERODINÁMICA": [
                ["Alerón trasero", "RearWingSetting", "bodyaero"]
            ]
        },
        "TRANSMISIÓN": {
            "MOTOR": [
                ["Energía virtual", "VirtualEnergySetting", "general"],
                ["Capacidad de combustible", "FuelCapacitySetting", "general"],
                ["Mezcla del motor", "EngineMixtureSetting", "engine"],
                ["Tapa del radiador de agua", "WaterRadiatorSetting", "bodyaero"],
                ["Tapa del radiador de aceite", "OilRadiatorSetting", "bodyaero"]
            ],
            "ELECTRÓNICA": [
                ["Control de tracción", "TCPowerCutMapSetting", "controls"],
                ["Menor potencia del CT", "TractionControlMapSetting", "controls"],
                ["Ángulo de deslizamiento CT", "TCSlipAngleMapSetting", "controls"]
            ],
            "DIFERENCIAL": [
                ["Precarga", "DiffPreloadSetting", "driveline"]
            ]
        },
        **BASE_TABS,
        "CHASIS Y AERODINÁMICA": {
            "CHASIS DELANTERO": [
                ["Convergencia Izquierda", "ToeSetting", "frontleft"],
                ["Convergencia Derecha", "ToeSetting", "frontright"],
                ["Barra antivuelco", "FrontAntiSwaySetting", "suspension"],
                ["Radio de giro", "SteerLockSetting", "controls"]
            ],
            "CHASIS TRASERO": [
                ["Convergencia Izquierda", "ToeSetting", "rearleft"],
                ["Convergencia Derecha", "ToeSetting", "rearright"],
                ["Barra antivuelco", "RearAntiSwaySetting", "suspension"],
                ["Alerón trasero", "RearWingSetting", "bodyaero"]
            ]
        }
    },
    "Hypercar": {
        "BÁSICA": {
            "ENERGÍA VIRTUAL": [
                ["Energía virtual", "VirtualEnergySetting", "general"],
                ["Combustible cargado", "FuelSetting", "general"]
            ],
            "ELECTRÓNICA": [
                ["Distribución de frenada", "RearBrakeSetting", "controls"],
                ["Control de tracción", "TCPowerCutMapSetting", "controls"],
                ["Menor potencia del CT", "TractionControlMapSetting", "controls"],
                ["Ángulo de deslizamiento CT", "TCSlipAngleMapSetting", "controls"],
                ["Nivel de regeneración", "RegenerationMapSetting", "engine"],
                ["Mapa motor eléctrico", "ElectricMotorMapSetting", "engine"]
            ],
            "AERODINÁMICA": [
                ["Alerón trasero", "RearWingSetting", "bodyaero"]
            ]
        },
        "TRANSMISIÓN": {
            "MOTOR": [
                ["Energía virtual", "VirtualEnergySetting", "general"],
                ["Capacidad de combustible", "FuelCapacitySetting", "general"],
                ["Mezcla del motor", "EngineMixtureSetting", "engine"],
                ["Tapa del radiador de agua", "WaterRadiatorSetting", "bodyaero"],
                ["Tapa del radiador de aceite", "OilRadiatorSetting", "bodyaero"],
                ["Nivel de regeneración", "RegenerationMapSetting", "engine"],
                ["Mapa motor eléctrico", "ElectricMotorMapSetting", "engine"]
            ],
            "ELECTRÓNICA": [
                ["Control de tracción", "TCPowerCutMapSetting", "controls"],
                ["Menor potencia del CT", "TractionControlMapSetting", "controls"],
                ["Ángulo de deslizamiento CT", "TCSlipAngleMapSetting", "controls"]
            ],
            "DIFERENCIAL": [
                ["Precarga", "DiffPreloadSetting", "driveline"]
            ]
        },
        **BASE_TABS,
        "CHASIS Y AERODINÁMICA": {
            "CHASIS DELANTERO": [
                ["Convergencia Izquierda", "ToeSetting", "frontleft"],
                ["Convergencia Derecha", "ToeSetting", "frontright"],
                ["Barra antivuelco", "FrontAntiSwaySetting", "suspension"],
                ["Radio de giro", "SteerLockSetting", "controls"],
                ["Alerón delantero", "FrontWingSetting", "bodyaero"]
            ],
            "CHASIS TRASERO": [
                ["Convergencia Izquierda", "ToeSetting", "rearleft"],
                ["Convergencia Derecha", "ToeSetting", "rearright"],
                ["Barra antivuelco", "RearAntiSwaySetting", "suspension"],
                ["Alerón trasero", "RearWingSetting", "bodyaero"]
            ]
        }
    },
    "LMP2": {
        "BÁSICA": {
            "ENERGÍA VIRTUAL": [
                ["Energía virtual", "VirtualEnergySetting", "general"],
                ["Combustible cargado", "FuelSetting", "general"]
            ],
            "ELECTRÓNICA": [
                ["Distribución de frenada", "RearBrakeSetting", "controls"],
                ["Control de tracción", "TCPowerCutMapSetting", "controls"]
            ],
            "AERODINÁMICA": [
                ["Alerón trasero", "RearWingSetting", "bodyaero"]
            ]
        },
        "TRANSMISIÓN": {
            "MOTOR": [
                ["Energía virtual", "VirtualEnergySetting", "general"],
                ["Capacidad de combustible", "FuelCapacitySetting", "general"],
                ["Mezcla del motor", "EngineMixtureSetting", "engine"],
                ["Tapa del radiador de agua", "WaterRadiatorSetting", "bodyaero"],
                ["Tapa del radiador de aceite", "OilRadiatorSetting", "bodyaero"]
            ],
            "ELECTRÓNICA": [
                ["Control de tracción", "TCPowerCutMapSetting", "controls"]
            ],
            "DIFERENCIAL": [
                ["Precarga", "DiffPreloadSetting", "driveline"]
            ]
        },
        **BASE_TABS,
        "CHASIS Y AERODINÁMICA": {
            "CHASIS DELANTERO": [
                ["Convergencia Izquierda", "ToeSetting", "frontleft"],
                ["Convergencia Derecha", "ToeSetting", "frontright"],
                ["Barra antivuelco", "FrontAntiSwaySetting", "suspension"],
                ["Radio de giro", "SteerLockSetting", "controls"],
                ["Alerón delantero", "FrontWingSetting", "bodyaero"]
            ],
            "CHASIS TRASERO": [
                ["Convergencia Izquierda", "ToeSetting", "rearleft"],
                ["Convergencia Derecha", "ToeSetting", "rearright"],
                ["Barra antivuelco", "RearAntiSwaySetting", "suspension"],
                ["Alerón trasero", "RearWingSetting", "bodyaero"]
            ]
        }
    },
    "LMP3": {
        "BÁSICA": {
            "ENERGÍA VIRTUAL": [
                ["Energía virtual", "VirtualEnergySetting", "general"],
                ["Combustible cargado", "FuelSetting", "general"]
            ],
            "ELECTRÓNICA": [
                ["Distribución de frenada", "RearBrakeSetting", "controls"],
                ["Control de tracción", "TCPowerCutMapSetting", "controls"]
            ],
            "AERODINÁMICA": [
                ["Alerón trasero", "RearWingSetting", "bodyaero"]
            ]
        },
        "TRANSMISIÓN": {
            "MOTOR": [
                ["Energía virtual", "VirtualEnergySetting", "general"],
                ["Capacidad de combustible", "FuelCapacitySetting", "general"],
                ["Mezcla del motor", "EngineMixtureSetting", "engine"],
                ["Tapa del radiador de agua", "WaterRadiatorSetting", "bodyaero"],
                ["Tapa del radiador de aceite", "OilRadiatorSetting", "bodyaero"]
            ],
            "ELECTRÓNICA": [
                ["Control de tracción", "TCPowerCutMapSetting", "controls"]
            ],
            "DIFERENCIAL": [
                ["Precarga", "DiffPreloadSetting", "driveline"]
            ]
        },
        **BASE_TABS,
        "CHASIS Y AERODINÁMICA": {
            "CHASIS DELANTERO": [
                ["Convergencia Izquierda", "ToeSetting", "frontleft"],
                ["Convergencia Derecha", "ToeSetting", "frontright"],
                ["Barra antivuelco", "FrontAntiSwaySetting", "suspension"],
                ["Radio de giro", "SteerLockSetting", "controls"],
                ["Alerón delantero", "FrontWingSetting", "bodyaero"]
            ],
            "CHASIS TRASERO": [
                ["Convergencia Izquierda", "ToeSetting", "rearleft"],
                ["Convergencia Derecha", "ToeSetting", "rearright"],
                ["Barra antivuelco", "RearAntiSwaySetting", "suspension"],
                ["Alerón trasero", "RearWingSetting", "bodyaero"]
            ]
        }
    }
}


class LMUConfigManager:
    def __init__(self):
        self.mappings = {}
        self.tooltips = {}
        self.pit_times = {}
        self._cargar_configuraciones_externas()

    def _fusionar_datos(self, base, usuario):
        for clave, valor in base.items():
            if clave not in usuario:
                usuario[clave] = valor
            elif isinstance(valor, dict) and isinstance(usuario[clave], dict):
                self._fusionar_datos(valor, usuario[clave])
        return usuario

    def _cargar_o_fusionar(self, ruta_archivo, por_defecto):
        if not os.path.exists(ruta_archivo):
            datos = json.loads(json.dumps(por_defecto))
        else:
            try:
                with open(ruta_archivo, "r", encoding="utf-8") as f:
                    datos_usuario = json.load(f)
                datos = self._fusionar_datos(json.loads(json.dumps(por_defecto)), datos_usuario)
            except Exception:
                datos = json.loads(json.dumps(por_defecto))
        try:
            with open(ruta_archivo, "w", encoding="utf-8") as f:
                json.dump(datos, f, indent=4, ensure_ascii=False)
        except Exception:
            pass
        return datos

    def _cargar_configuraciones_externas(self):
        carpeta_app = os.path.join(os.getenv("APPDATA"), "LMU Setups Pro Manager")
        os.makedirs(carpeta_app, exist_ok=True)

        self.mappings = self._cargar_o_fusionar(
            os.path.join(carpeta_app, "mappings.json"), DEFAULT_MAPPINGS
        )
        self.tooltips = self._cargar_o_fusionar(
            os.path.join(carpeta_app, "tooltips.json"), DEFAULT_TOOLTIPS
        )
        self.pit_times = self._cargar_o_fusionar(
            os.path.join(carpeta_app, "pit_times.json"), DEFAULT_PIT_TIMES
        )