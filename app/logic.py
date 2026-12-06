"""Lógica compartida (sin Streamlit): cortes, carga de datos y modelo, capacidad y catálogo."""
import json
from pathlib import Path

import joblib
import pandas as pd

RAIZ = Path(__file__).parent.parent
DATA = RAIZ / "data"
MODELO = RAIZ / "models" / "modelo_churn.joblib"

# Cortes mensuales disponibles. El primero es el que abre el tablero.
CORTES = {
    "2026-10-31": dict(
        etiqueta="31 oct 2026", corto="31 oct", eval=pd.Timestamp("2026-11-03"), eval_txt="3 nov 2026",
        plazo=pd.Timestamp("2026-11-15"), plazo_txt="15 nov", ciclo="3–15 nov",
        meses=["jul", "ago", "sep", "oct"],
        nota="Último corte con datos completos (31 oct). Son las mismas cifras de la presentación."),
    "2026-09-30": dict(
        etiqueta="30 sep 2026", corto="30 sep", eval=pd.Timestamp("2026-10-03"), eval_txt="3 oct 2026",
        plazo=pd.Timestamp("2026-10-15"), plazo_txt="15 oct", ciclo="3–15 oct",
        meses=["jun", "jul", "ago", "sep"],
        nota="Corte histórico: lo que pasó en octubre con estas cuentas ya se conoce."),
}
CORTE_DEFAULT = "2026-10-31"
MES_TXT = {1: "enero", 2: "febrero", 3: "marzo", 4: "abril", 5: "mayo", 6: "junio", 7: "julio", 8: "agosto",
           9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre"}

# Capacidad HIPOTÉTICA de la presentación: atenciones por semana (2 h y USD 55 cada una).
# Conservador 3, base 6 (16 h del equipo menos 4 de reserva = 12 h) y optimista 13. Piloto de 8 semanas.
K_MIN, K_DEFAULT, K_MAX = 1, 6, 13
HORAS_POR_ATENCION = 2
COSTO_ATENCION = 55
SEMANAS_PILOTO = 8
SEMANAS_CICLO = 2   # ciclo de revisión de R-01: del corte + 3 días al plazo de 15 días

ESTADOS = ["ELIGIBLE", "REVIEW_REQUIRED", "INSUFFICIENT_DATA", "CAPACITY_BLOCKED",
           "ALREADY_IN_PROGRESS", "NOT_APPLICABLE", "INELIGIBLE"]

def cargar_modelo():
    return joblib.load(MODELO)


def probabilidad(df, art):
    x = df[art["variables_numericas"] + art["variables_categoricas"]]
    return art["modelo"].predict_proba(x)[:, 1]


def load(corte=CORTE_DEFAULT):
    df = pd.read_csv(DATA / f"cuentas_corte_{corte}.csv", parse_dates=["plazo", "cutoff_date"])
    df["churn_probability"] = probabilidad(df, cargar_modelo())
    ev = pd.read_csv(DATA / f"evidencia_mensual_{corte}.csv")
    met = json.loads((DATA / f"metricas_{corte}.json").read_text(encoding="utf-8"))
    return df, ev, met


def cupo_ciclo(k):
    return k * SEMANAS_CICLO


def aplicar_capacidad(df, k):
    """ELIGIBLE en orden R-05; los que exceden el cupo del ciclo pasan a CAPACITY_BLOCKED."""
    out = df.copy()
    out["estado_efectivo"] = out["eligibility_status"]
    bloquear = (out["eligibility_status"] == "ELIGIBLE") & (out["r05_rank"] > cupo_ciclo(k))
    out.loc[bloquear, "estado_efectivo"] = "CAPACITY_BLOCKED"
    return out


def dias_restantes(plazo, ref):
    return None if pd.isna(plazo) else int((plazo - ref).days)


def entero(x):
    return "—" if pd.isna(x) else f"{int(x):,}"


def fmt_pct(x):
    return "—" if pd.isna(x) else f"{x:+.0f}%"


def fmt_usd(x):
    return "—" if pd.isna(x) else f"${x:,.0f}"
