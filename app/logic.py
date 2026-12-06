"""Lógica del tablero (sin Streamlit): corte, carga de datos y modelo, capacidad y catálogo."""
import json
from pathlib import Path

import joblib
import pandas as pd

RAIZ = Path(__file__).parent.parent
DATA = RAIZ / "data"
MODELO = RAIZ / "models" / "modelo_churn.joblib"

# Corte mensual del tablero: el mismo de la presentación ejecutiva.
CORTE = dict(etiqueta="31 oct 2026", corto="31 oct", eval=pd.Timestamp("2026-11-03"), eval_txt="3 nov 2026",
             plazo=pd.Timestamp("2026-11-15"), plazo_txt="15 nov", ciclo="3–15 nov",
             meses=["jul", "ago", "sep", "oct"],
             nota="Último corte con datos completos (31 oct). Son las mismas cifras de la presentación.")
MES_TXT = {1: "enero", 2: "febrero", 3: "marzo", 4: "abril", 5: "mayo", 6: "junio", 7: "julio", 8: "agosto",
           9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre"}

# Capacidad HIPOTÉTICA de la presentación: atenciones por semana (2 h y USD 55 cada una).
# Conservador 3, base 6 (16 h del equipo menos 4 de reserva = 12 h) y optimista 13. Piloto de 8 semanas.
K_MIN, K_DEFAULT, K_MAX = 1, 6, 13
HORAS_POR_ATENCION = 2
COSTO_ATENCION = 55
SEMANAS_PILOTO = 8
SEMANAS_CICLO = 2   # ciclo de revisión de R-01: del corte + 3 días al plazo de 15 días

# Catálogo HIPOTÉTICO
CATALOGO = {
    "A01": ("Retener", "KAM", 42.5, "Solo con causa comercial confirmada"),
    "A02": ("Incentivar", "Comercial", 80.0, "Nunca automática; requiere Dirección comercial y Finanzas"),
    "A03": ("Resolver", "Soporte", 70.0, "Solo con incidencia verificada"),
    "A04": ("Personalizar (acompañamiento de adopción)", "CS/KAM", 55.0, "Acción por defecto para R-01 y R-02"),
    "A05": ("Escalar", "Supervisor", 45.0, "Conflicto o causa sin confirmar"),
    "A06": ("No intervenir", "Motor/CS", 5.0, "Sin acción elegible; reevaluar en el siguiente corte"),
}

ESTADOS = ["ELIGIBLE", "REVIEW_REQUIRED", "INSUFFICIENT_DATA", "CAPACITY_BLOCKED",
           "ALREADY_IN_PROGRESS", "NOT_APPLICABLE", "INELIGIBLE"]

# Nombres de las variables del modelo: (nombre, si está alta, si está baja)
VARIABLES = {
    "n_mensajes": ("mensajes del mes", "muchos mensajes", "pocos mensajes"),
    "dias_activos": ("días activos", "muchos días activos", "pocos días activos"),
    "n_chats": ("chats", "muchos chats", "pocos chats"),
    "n_leads": ("leads", "muchos leads", "pocos leads"),
    "mrr_usd": ("MRR", "MRR alto", "MRR bajo"),
    "days_tenure": ("antigüedad", "mucha antigüedad", "poca antigüedad"),
    "decline": ("caída de mensajes", "caída de mensajes", "aumento de mensajes"),
    "n_eventos_morosidad": ("eventos de mora", "eventos de mora", "sin eventos de mora"),
    "morosity": ("en mora al cierre", "en mora al cierre", "sin mora al cierre"),
}


def cargar_modelo():
    return joblib.load(MODELO)


def probabilidad(df, art):
    x = df[art["variables_numericas"] + art["variables_categoricas"]]
    return art["modelo"].predict_proba(x)[:, 1]


def load():
    df = pd.read_csv(DATA / "cuentas_corte.csv", parse_dates=["plazo"])
    df["churn_probability"] = probabilidad(df, cargar_modelo())
    ev = pd.read_csv(DATA / "evidencia_mensual.csv")
    met = json.loads((DATA / "metricas.json").read_text(encoding="utf-8"))
    return df, ev, met


def historico():
    return pd.read_csv(DATA / "historico_cuenta_mes.csv")


def efectos(art):
    """Coeficientes del modelo con nombres legibles, de menor a mayor."""
    prep, lr = art["modelo"].named_steps["prep"], art["modelo"].named_steps["lr"]
    nombres = []
    for col in prep.get_feature_names_out():
        tipo, var = col.split("__", 1)
        if tipo == "num":
            nombres.append(VARIABLES[var][0])
        else:
            nombres.append(var.replace("plan_", "plan ").replace("segmento_", "segmento "))
    return pd.Series(lr.coef_[0], index=nombres).sort_values()


def explicar(fila, art, n=3):
    """Variables numéricas que más suben la probabilidad de una cuenta frente al promedio."""
    num = art["variables_numericas"]
    tr = art["modelo"].named_steps["prep"].named_transformers_["num"]
    z = tr.transform(pd.DataFrame([fila[num].astype(float).values], columns=num))[0]
    coef = art["modelo"].named_steps["lr"].coef_[0][:len(num)]
    aporte = pd.Series(coef * z, index=num)
    sube = aporte[aporte > 0].sort_values(ascending=False).head(n)
    return [VARIABLES[v][1] if z[num.index(v)] > 0 else VARIABLES[v][2] for v in sube.index]


def cupo_ciclo(k):
    return k * SEMANAS_CICLO


def aplicar_capacidad(df, k):
    """ELIGIBLE en orden R-05; los que exceden el cupo del ciclo pasan a CAPACITY_BLOCKED."""
    out = df.copy()
    out["estado_efectivo"] = out["eligibility_status"]
    bloquear = (out["eligibility_status"] == "ELIGIBLE") & (out["r05_rank"] > cupo_ciclo(k))
    out.loc[bloquear, "estado_efectivo"] = "CAPACITY_BLOCKED"
    return out


def accion_recomendada(row):
    if row["estado_efectivo"] in ("ELIGIBLE", "CAPACITY_BLOCKED") and row["regla"] in ("R-01", "R-02"):
        return "A04"
    return "A06"


def puede_ejecutar(row):
    """(bool, razón)"""
    if row["estado_efectivo"] == "ELIGIBLE":
        return True, ""
    razones = {
        "CAPACITY_BLOCKED": "Sin cupo con la capacidad elegida; se reevalúa cada semana.",
        "REVIEW_REQUIRED": "Uso previo en cero o dato por revisar.",
        "INSUFFICIENT_DATA": "Datos insuficientes.",
        "ALREADY_IN_PROGRESS": "Ya hay un contacto de KAM en curso.",
        "NOT_APPLICABLE": "Sin regla activa en este corte.",
        "INELIGIBLE": "Cuenta no elegible.",
    }
    return False, razones.get(row["estado_efectivo"], "No elegible.")


def dias_restantes(plazo, ref):
    return None if pd.isna(plazo) else int((plazo - ref).days)


def entero(x):
    return "—" if pd.isna(x) else f"{int(x):,}"


def fmt_pct(x):
    return "—" if pd.isna(x) else f"{x:+.0f}%"


def fmt_usd(x):
    return "—" if pd.isna(x) else f"${x:,.0f}"
