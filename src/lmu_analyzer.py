import os
from lmu_config import LMUConfigManager


class LMUSetupAnalyzer:
    def __init__(self):
        self.valores_basura = {"n/a", "fixed", "non-adjustable", "detached", "available"}
        self.config_manager = LMUConfigManager()
        self.mappings = self.config_manager.mappings
        self.tooltips = self.config_manager.tooltips

    def clean_val(self, v):
        if v and "//" in str(v):
            return str(v).split("//")[-1].strip()
        return str(v).strip() if v else "N/D"

    def load_setup(self, filepath: str) -> dict:
        if not os.path.exists(filepath):
            return {}
        data = {"general": {}}
        current_section = "general"
        try:
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("//"):
                        continue
                    if line.startswith("[") and line.endswith("]"):
                        current_section = line[1:-1].lower()
                        if current_section not in data:
                            data[current_section] = {}
                    elif "=" in line:
                        parts = line.split("=", 1)
                        if len(parts) == 2:
                            key, val = parts[0].strip(), parts[1].strip()
                            if val.startswith('"') and val.endswith('"'):
                                val = val[1:-1]
                            data[current_section][key] = val
        except Exception:
            pass
        return data

    def _procesar_lista_parametros(self, base_data, new_data, lista_items):
        res = {}
        for nombre_ui, clave_raw, sec_raw in lista_items:
            v_base = base_data.get(sec_raw, {}).get(clave_raw)
            v_nuevo = new_data.get(sec_raw, {}).get(clave_raw)
            if v_base is None and v_nuevo is None:
                continue
            c_base = self.clean_val(v_base)
            c_nuevo = self.clean_val(v_nuevo)
            es_diferente = c_base != c_nuevo
            res[nombre_ui] = {
                "base": c_base,
                "nuevo": c_nuevo,
                "es_diferente": es_diferente
            }
        return res

    def get_differences(self, base_filepath: str, new_filepath: str, categoria_coche: str = "LMGT3") -> dict:
        base_data = self.load_setup(base_filepath)
        new_data = self.load_setup(new_filepath)
        if not base_data or not new_data:
            return {"error": "Archivos no encontrados."}

        mapa_activo = self.mappings.get(categoria_coche, self.mappings.get("LMGT3", {}))
        diff_final = {}

        for seccion_principal, contenido in mapa_activo.items():
            sub_diffs = {}
            for subcat_nombre, lista_items in contenido.items():
                res = self._procesar_lista_parametros(base_data, new_data, lista_items)
                if res:
                    sub_diffs[subcat_nombre] = res
            if sub_diffs:
                diff_final[seccion_principal] = sub_diffs
        return diff_final