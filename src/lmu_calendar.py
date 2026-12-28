import datetime
import json
import os
import re
import unicodedata

from lmu_tracks import obtener_carpeta_circuito

# Mapeo de abreviaturas en la linea "Classes: ..." del bot a nombres oficiales de clase
MAPA_ABREV_CLASES = {
    "hyp": "Hypercar",
    "hy": "Hypercar",
    "hyper": "Hypercar",
    "hypercar": "Hypercar",
    "lmh": "Hypercar",
    "lmdh": "Hypercar",
    "lmp2": "LMP2",
    "p2": "LMP2",
    "lmp3": "LMP3",
    "p3": "LMP3",
    "lmgt3": "LMGT3",
    "gt3": "LMGT3",
    "lmgte": "GTE",
    "gte": "GTE",
    "innovative": "Innovative",
    "inn": "Innovative",
    "g56": "Innovative",
    "garage 56": "Innovative",
}

# Series monomarca / de coche unico conocidas en el calendario semanal
SERIES_COCHE_ESPECIFICO = [
    (["garage 56", "garage56", "g56", "nascar", "camaro", "zl1"], "Innovative", "Chevrolet Camaro ZL1 (Garage 56)"),
    (["mclaren"], "LMGT3", "McLaren 720S GT3 Evo"),
]

# Nombres conocidos de categorias del bot
CATEGORIAS_CONOCIDAS = ["beginner", "intermediate", "advanced", "weekly race", "weekly races", "weekly", "special event", "special events"]
CATEGORIAS_IGNORADAS = ["championship", "championships", "championship race", "championship races"]

# Etiquetas cortas estilo lmuschedule.com
ABREV_CORTA_CLASE = {
    "Hypercar": "HYP",
    "LMP2": "LMP2",
    "LMP3": "LMP3",
    "LMGT3": "GT3",
    "GTE": "GTE",
    "Innovative": "G56",
}


def etiqueta_corta_clase(clase: str, coche_clase: str = None) -> str:
    """Devuelve la etiqueta corta de clase al estilo lmuschedule.com."""
    if coche_clase and "elms" in coche_clase.lower() and clase == "LMP2":
        return "LMP2 (ELMS)"
    return ABREV_CORTA_CLASE.get(clase, clase.upper())


def obtener_sr_seccion(nombre_seccion: str):
    """Devuelve (etiqueta_sr, color_bg, color_fg) segun el nivel de licencia de la seccion."""
    low = _sin_acentos(nombre_seccion).strip().lower()
    if "beginner" in low:
        return ("BRONZE", "#b45309", "#fef3c7")
    if "intermediate" in low:
        return ("SILVER", "#64748b", "#f8fafc")
    if "advanced" in low:
        return ("GOLD", "#ca8a04", "#0f172a")
    if "weekly" in low:
        return ("S2", "#475569", "#f8fafc")
    if "special" in low:
        return ("EVENT", "#e11d48", "#ffffff")
    return ("OPEN", "#2563eb", "#ffffff")


def _limpiar_linea_para_titulo(linea: str) -> str:
    """Elimina emojis, markdown y espacios sobrantes al inicio y final."""
    sin_md = linea.replace("**", "").replace("__", "").replace("*", "").replace("`", "")
    # Conservar letras (con acentos), digitos, signos habituales y guiones largos
    limpio = re.sub(r"^[^\w\(\[]+", "", sin_md).strip()
    return limpio


def _sin_acentos(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", str(texto))
        if not unicodedata.combining(c)
    )


def _normalizar_para_match(texto: str) -> str:
    t = _sin_acentos(texto).lower()
    t = re.sub(r"\(\d+\)\s*$", "", t)  # quitar contadores tipo "(18)"
    t = t.replace("_", " ").replace("-", " ")
    t = re.sub(r"[^\w\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def es_mensaje_calendario(texto: str) -> bool:
    """Indica si un mensaje de Telegram corresponde al calendario semanal de LMU."""
    if not texto:
        return False
    low = _sin_acentos(texto).lower().replace("*", "")
    return (
        "this week in lmu" in low
        or ("online races" in low and "beginner" in low)
        or ("lmuschedule" in low and ("beginner" in low or "intermediate" in low or "weekly" in low))
    )


def _parsear_clases_linea(texto_clases: str):
    partes = re.split(r"[,/|]+", texto_clases)
    clases = []
    for p in partes:
        key = _sin_acentos(p).strip().lower()
        oficial = MAPA_ABREV_CLASES.get(key)
        if oficial and oficial not in clases:
            clases.append(oficial)
    return clases


def _inferir_clases_y_coche(nombre_carrera: str):
    low = _sin_acentos(nombre_carrera).lower()
    clases = []
    coche_especifico = None
    coches_por_clase = {}

    for keywords, clase_obj, coche_obj in SERIES_COCHE_ESPECIFICO:
        if any(kw in low for kw in keywords):
            if clase_obj not in clases:
                clases.append(clase_obj)
            coche_especifico = coche_obj

    if not clases:
        if "lmgte" in low or re.search(r"\bgte\b", low):
            clases.append("GTE")
        if "lmgt3" in low or re.search(r"\bgt3\b", low):
            clases.append("LMGT3")
        if "lmp2" in low:
            clases.append("LMP2")
        if "lmp3" in low:
            clases.append("LMP3")
        if "hyper" in low or re.search(r"\b(hyp|lmh|lmdh)\b", low):
            clases.append("Hypercar")

    if not clases:
        if "elms" in low:
            clases = ["LMP2", "LMP3", "LMGT3"]
            coches_por_clase = {"LMP2": "Oreca 07 (ELMS)"}
        elif "wec" in low:
            clases = ["Hypercar", "LMGT3"]
        elif "prototype" in low:
            clases = ["LMP2", "GTE"]
        elif "innovative" in low:
            clases = ["Innovative"]
            coche_especifico = "Chevrolet Camaro ZL1 (Garage 56)"

    return clases, coche_especifico, coches_por_clase


def parsear_calendario_semanal(texto: str) -> dict:
    """
    Convierte el texto de 'This week in LMU - online races' en una estructura JSON limpia.
    """
    secciones = []
    seccion_actual = None
    ultima_carrera = None
    fuente = ""

    for linea_raw in (texto or "").splitlines():
        linea = _limpiar_linea_para_titulo(linea_raw)
        if not linea:
            continue

        low = _sin_acentos(linea).lower()

        if "this week in lmu" in low:
            continue

        if low.startswith("source:"):
            fuente = linea.split(":", 1)[1].strip()
            continue

        if low.startswith("classes:") and ultima_carrera is not None:
            clases_linea = _parsear_clases_linea(linea.split(":", 1)[1])
            if clases_linea:
                ultima_carrera["clases"] = clases_linea
                if len(clases_linea) == 1 and clases_linea[0] == "Innovative":
                    ultima_carrera["coche"] = "Chevrolet Camaro ZL1 (Garage 56)"
            continue

        # Ignorar secciones de Championship Races
        if any(ign in low for ign in CATEGORIAS_IGNORADAS):
            seccion_actual = None
            ultima_carrera = None
            continue

        # Detectar separador de carrera: "Serie — Circuito"
        partes = re.split(r"\s*[—–]\s*", linea, maxsplit=1)
        if len(partes) == 2 and partes[0].strip() and partes[1].strip():
            nombre_carrera = partes[0].strip()
            circuito_texto = partes[1].strip()

            if seccion_actual is None:
                continue

            es_fixed = bool(re.search(r"\bfixed\b", nombre_carrera, re.IGNORECASE))
            clases, coche_especifico, coches_por_clase = _inferir_clases_y_coche(nombre_carrera)
            carpeta = obtener_carpeta_circuito(circuito_texto)

            carrera = {
                "nombre": nombre_carrera,
                "circuito": circuito_texto,
                "carpeta_circuito": carpeta,
                "es_fixed": es_fixed,
                "clases": clases,
                "coche": coche_especifico,
                "coches_por_clase": coches_por_clase,
            }
            seccion_actual["carreras"].append(carrera)
            ultima_carrera = carrera
            continue

        # Si no es carrera, comprobar si es cabecera de seccion
        if low in CATEGORIAS_CONOCIDAS or (len(linea) <= 28 and not any(ch.isdigit() for ch in linea)):
            if any(ign in low for ign in CATEGORIAS_IGNORADAS):
                seccion_actual = None
            else:
                nombre_sec = "Weekly Races" if low in ("weekly race", "weekly") else linea
                seccion_actual = {"nombre": nombre_sec, "carreras": []}
                secciones.append(seccion_actual)
            ultima_carrera = None

    return {
        "actualizado": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"),
        "fuente": fuente or "lmuschedule.com",
        "secciones": [s for s in secciones if s["carreras"]],
    }


def guardar_cache_calendario(ruta_archivo: str, datos: dict):
    try:
        os.makedirs(os.path.dirname(ruta_archivo), exist_ok=True)
        with open(ruta_archivo, "w", encoding="utf-8") as f:
            json.dump(datos, f, indent=4, ensure_ascii=False)
    except Exception:
        pass


def cargar_cache_calendario(ruta_archivo: str) -> dict:
    if not os.path.exists(ruta_archivo):
        return {}
    try:
        with open(ruta_archivo, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def buscar_boton_clase(botones_telegram, clase_objetivo: str):
    """Encuentra el boton del menu del bot correspondiente a una clase."""
    if not botones_telegram or not clase_objetivo:
        return None
    target = _sin_acentos(clase_objetivo).lower()
    for fila in botones_telegram:
        for btn in fila:
            txt = _normalizar_para_match(btn.text)
            if target in txt.split() or target in txt:
                return btn
    return None


def buscar_boton_coche(botones_telegram, coche_objetivo: str, normalizar_fn):
    """Encuentra el boton del menu del bot correspondiente a un coche especifico."""
    if not botones_telegram or not coche_objetivo:
        return None
    target_norm = normalizar_fn(coche_objetivo).lower()
    for fila in botones_telegram:
        for btn in fila:
            txt_sin_conteo = re.sub(r"\(\d+\)\s*$", "", btn.text).strip()
            if "back" in txt_sin_conteo.lower() or "main menu" in txt_sin_conteo.lower():
                continue
            if normalizar_fn(txt_sin_conteo).lower() == target_norm:
                return btn
    return None


def buscar_boton_circuito(botones_telegram, circuito_texto: str, carpeta_objetivo: str = ""):
    """
    Encuentra el boton del circuito en el paso 3 del bot.
    Evita seleccionar una variante incorrecta si hay varias ambiguas.
    """
    if not botones_telegram or not (circuito_texto or carpeta_objetivo):
        return None

    candidatos = []
    for fila in botones_telegram:
        for btn in fila:
            txt = re.sub(r"\(\d+\)\s*$", "", btn.text).strip()
            low = txt.lower()
            if "back" in low or "main menu" in low:
                continue
            candidatos.append((btn, txt))

    target_full = _normalizar_para_match(circuito_texto)
    target_base = _normalizar_para_match(re.sub(r"\([^)]*\)", "", circuito_texto))
    carpeta_ref = carpeta_objetivo or obtener_carpeta_circuito(circuito_texto)

    # 1. Coincidencia exacta normalizada
    for btn, txt in candidatos:
        if _normalizar_para_match(txt) == target_full:
            return btn

    # 2. Coincidencia por carpeta oficial de LMU (resuelve alias como Lusail/Qatar, Algarve/Portimao, Spa Endurance)
    if carpeta_ref:
        coinc_carpeta = [btn for btn, txt in candidatos if obtener_carpeta_circuito(txt) == carpeta_ref]
        if len(coinc_carpeta) == 1:
            return coinc_carpeta[0]
        if len(coinc_carpeta) > 1:
            # Intentar desempatar con la variante entre parentesis si existe
            for btn in coinc_carpeta:
                txt = re.sub(r"\(\d+\)\s*$", "", btn.text).strip()
                norm_txt = _normalizar_para_match(txt)
                if target_full and target_full in norm_txt:
                    return btn
            return None

    # 3. Coincidencia por nombre base si es unica
    if target_base:
        coinc_base = [btn for btn, txt in candidatos if target_base in _normalizar_para_match(txt)]
        if len(coinc_base) == 1:
            return coinc_base[0]

    return None
