# LMU Setups Pro Manager - Reglas del Proyecto

## Arquitectura
- Lenguaje: Python 3 con `customtkinter`, `telethon` y `PIL`.
- Punto de entrada: `src/lmu_downloader.py`.
- Módulos UI: `src/ui_widgets.py`, `src/ui_strategy.py`, `src/ui_comparator.py`.
- Lógica y configuración: `src/lmu_strategy.py`, `src/lmu_analyzer.py`, `src/lmu_config.py`, `src/lmu_cars.py`, `src/lmu_tracks.py`, `src/lmu_parser.py`.
- Versión remota: `config/version.json` y `version.json` en la raíz (compatibilidad con versiones `<= 0.2.0`; sincronizar siempre ambos con `APP_VERSION` en `src/lmu_downloader.py`).

## Convenciones
- Mantener la arquitectura modular: no volver a meter widgets o pestañas grandes dentro de `lmu_downloader.py`.
- Evitar emoticonos en textos técnicos o de estrategia porque Tkinter en Windows los renderiza mal.
- Las configuraciones de usuario (`config.json`, `mappings.json`, `tooltips.json`, `pit_times.json`) se guardan en `%APPDATA%\LMU Setups Pro Manager`.
- NUNCA leer, modificar ni incluir `src/credentials.py` en commits.

## Compilación
- Comando oficial de build (ejecutar desde la raíz con `.venv` activo):
  `pyinstaller --clean --onefile --windowed --name "LMU_SetupsProManager" --icon="assets/LMU_Setups_Pro_Manager.ico" --add-data="assets;assets" --collect-all customtkinter --paths="src" src/lmu_downloader.py`
