# lmu_tracks.py

MAPA_CIRCUITOS = {
    "silverstone (wec)": "Silverstonewec",
    "silverstone nat": "Silverstone_National",
    "silverstone int": "Silverstone_International",
    "silverstone": "Silverstone",
    "watkins glen short": "Watkinsglen Short",
    "watkins glen (short)": "Watkinsglen Short",
    "watkins glen - short": "Watkinsglen Short",
    "watkinsglen short": "Watkinsglen Short",
    "watkins glen": "Watkins Glen International",
    "indianapolis": "Indianapolis Road Course",
    "indy": "Indianapolis Road Course",
    "fuji cl": "Fuji_Cl",
    "fuji": "Fuji",
    "spa-francorchamps (endurance)": "Spa_Endce",
    "spa (endurance)": "Spa_Endce",
    "spa endurance": "Spa_Endce",
    "spa end": "Spa_Endce",
    "spa": "Spa",
    "algarve": "Portimao",
    "portimao": "Portimao",
    "barcelona": "Circuit De Barcelona",
    "daytona": "Daytonarc",
    "imola": "Imola",
    "laguna seca": "Lagunaseca",
    "long beach": "Longbeach",
    "monza": "Monza",
    "road atlanta": "Road Atlanta",
    "bahrain": "Bahrain",
    "cota": "Circuit Of The Americas",
    "circuit of the americas": "Circuit Of The Americas",
    "interlagos": "Interlagos",
    "le mans": "Lemans",
    "lusail": "Qatar",
    "qatar": "Qatar",
    "paul ricard": "Paulricard",
    "sebring": "Sebring"
}

def obtener_carpeta_circuito(texto_pista):
    """Detecta de qué circuito es el setup leyendo el mensaje de Telegram."""
    import unicodedata
    pista_sin_acentos = "".join(
        c for c in unicodedata.normalize("NFKD", texto_pista)
        if not unicodedata.combining(c)
    )
    pista_raw = pista_sin_acentos.strip().replace(":", "").replace("_", " ").lower()
    for clave_bot, carpeta_juego in MAPA_CIRCUITOS.items():
        if clave_bot in pista_raw:
            return carpeta_juego
    return ""