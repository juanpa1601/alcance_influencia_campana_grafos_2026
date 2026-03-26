from __future__ import annotations

DATA_DIR: str = "."

COST_ATTRS: dict[str, str] = {
    "Menor resistencia  (100 - peso)": "cost_raw",
    "Menos intermediarios  (saltos uniformes)": "cost_uniform",
    "Logarítmico  (log(101) - log(1+peso))": "cost_log",
}

NODE_COLORS: dict[str, str] = {
    "candidato": "#e74c3c",
    "departamento": "#2ecc71",
    "medio": "#3498db",
    "franja": "#f39c12",
}

NODE_LABELS: dict[str, str] = {
    "candidato": "Candidato",
    "departamento": "Departamento",
    "medio": "Medio",
    "franja": "Franja demográfica",
}
