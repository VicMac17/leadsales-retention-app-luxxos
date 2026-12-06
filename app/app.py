"""Prototipo Streamlit · Caída de uso como señal temprana de churn (LeadSales, Equipo 6 Luxxos).
Ejecutar desde la raíz del repositorio:  streamlit run app/app.py
"""
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import logic as L

st.set_page_config(page_title="LeadSales · Caída de uso", page_icon="📉", layout="wide")

INDIGO, VIOLETA, LAVANDA, TINTA, CORAL = "#3E3FC1", "#4E45E4", "#D5DBF6", "#202B37", "#F66F6F"
CHIP = {  # estado -> (fondo, texto)
    "ELIGIBLE": ("#E8F6EF", "#348465"), "APPROVED": ("#E8F6EF", "#348465"),
    "REVIEW_REQUIRED": ("#FFF1E6", "#C2641A"), "PENDING": ("#FFF1E6", "#C2641A"),
    "CAPACITY_BLOCKED": (LAVANDA, "#3438B5"), "ALREADY_IN_PROGRESS": (LAVANDA, "#3438B5"),
    "MODIFIED": (LAVANDA, "#3438B5"), "STARTED": (LAVANDA, "#3438B5"),
}
LOG_DIR = Path(__file__).parent / "registro"; LOG_DIR.mkdir(exist_ok=True)
DEC_CSV, EXE_CSV, ASG_CSV = LOG_DIR / "decisiones.csv", LOG_DIR / "ejecuciones.csv", LOG_DIR / "asignaciones.csv"
DEC_COLS = ["decision_id", "account_id", "regla", "recomendada", "decidida", "estado",
            "override_humano", "motivo", "rol", "fecha"]
EXE_COLS = ["execution_id", "decision_id", "account_id", "accion", "fecha_limite", "estado", "fecha"]
ASG_COLS = ["asignacion_id", "account_id", "corte", "responsable_anterior", "responsable", "rol", "fecha"]
PANTALLAS = ['Cuentas en riesgo']

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&display=swap');
html, body, [class*="css"], .stApp {{ font-family:'DM Sans',sans-serif; }}
h1,h2,h3 {{ color:{TINTA}; letter-spacing:-0.02em; font-weight:700; }}
.banner {{ background:{INDIGO}; color:#fff; padding:6px 14px; border-radius:10px; font-size:.85rem; margin-bottom:10px; }}
.chip {{ display:inline-block; padding:2px 10px; border-radius:999px; font-size:.7rem; font-weight:500;
        letter-spacing:.03em; text-transform:uppercase; }}
.kpi {{ background:#fff; border:1px solid #E3E4E5; border-radius:28px; padding:14px 18px;
       box-shadow:0 4px 18px rgba(32,43,55,.05); }}
.kpi .v {{ font-size:1.9rem; font-weight:700; color:#3438B5; line-height:1.1; }}
.kpi .l {{ font-size:.8rem; color:#2E353E; }} .kpi .s {{ font-size:.72rem; color:#A9ACB0; }}
.foot {{ color:#A9ACB0; font-size:.75rem; margin-top:2rem; }}
section[data-testid="stSidebar"] {{ background:#fff; }}
div.stButton > button[kind="primary"] {{ border-radius:10px; }}
</style>
<div class="banner">Versión candidata v0.1 · No autorizada para producción · Piloto supervisado</div>
""", unsafe_allow_html=True)

st.markdown("""
<style>
header[data-testid="stHeader"]{background:transparent}
[data-testid="stToolbarActions"], [data-testid="stAppDeployButton"], [data-testid="stMainMenu"], footer{display:none}
section[data-testid="stSidebar"]{width:260px!important;border-right:1px solid #E3E4E5}
div[role="radiogroup"] label{padding:8px 12px;border-radius:10px;width:100%}
section[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child{display:none}
div[role="radiogroup"] label:has(input:checked){background:#D5DBF6;color:#3438B5;font-weight:500}
.stTabs [data-baseweb="tab-list"]{gap:6px;background:#F1F2F4;border-radius:999px;padding:4px;width:fit-content}
.stTabs [data-baseweb="tab"]{border-radius:999px;padding:4px 16px}
.stTabs [aria-selected="true"]{background:#fff;box-shadow:0 1px 4px rgba(0,0,0,.12)}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"]{display:none}
div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:28px;border-color:#E3E4E5}
.av{display:inline-flex;width:28px;height:28px;border-radius:50%;background:#5D60E7;color:#fff;
    align-items:center;justify-content:center;font-size:.68rem;margin-right:8px;vertical-align:middle}
.av.big{width:48px;height:48px;font-size:1rem}
.bars{display:inline-flex;align-items:flex-end;gap:2px;height:30px;margin-right:6px;vertical-align:middle}
.bars i{width:6px;background:#4E45E4;border-radius:2px}
table.cola{width:100%;border-collapse:collapse;font-size:.82rem}
table.cola th{color:#0D0F61;font-weight:500;font-size:.72rem;letter-spacing:.04em;text-transform:uppercase}
table.cola td,table.cola th{padding:8px 6px;border-bottom:1px solid #E3E4E5;text-align:left}
table.cola a{color:#3438B5;font-weight:500;text-decoration:none}
</style>
""", unsafe_allow_html=True)


def chip(txt):
    bg, fg = CHIP.get(txt, ("#F1F2F4", "#2E353E"))
    return f'<span class="chip" style="background:{bg};color:{fg}">{txt}</span>'


def kpi(col, valor, label, sub="", color="#3438B5"):
    tam = "font-size:1.35rem;" if len(str(valor)) > 9 else ""
    col.markdown(f'<div class="kpi"><div class="l">{label}</div><div class="v" style="color:{color};{tam}">{valor}</div>'
                 f'<div class="s">{sub}</div></div>', unsafe_allow_html=True)


def grafica(fig, alto=300, arriba=10):
    fig.update_layout(height=alto, margin=dict(l=10, r=10, t=arriba, b=10), template="simple_white",
                      legend=dict(orientation="h", y=-0.2), font=dict(family="DM Sans"))
    st.plotly_chart(fig, width="stretch")


# ---------- datos ----------
@st.cache_data
def cargar(corte):
    return L.load(corte)


@st.cache_resource
def artefacto():
    return L.cargar_modelo()


@st.cache_data
def historico():
    return L.historico()


def leer(path, cols):
    return pd.read_csv(path) if path.exists() else pd.DataFrame(columns=cols)


def agregar(path, cols, fila):
    """Registro solo de agregar: nunca se sobrescribe una fila."""
    pd.DataFrame([fila], columns=cols).to_csv(path, mode="a", header=not path.exists(), index=False)


def ahora():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ---------- estado que llega en los enlaces de la tabla ----------
ROLES = ["Supervisor CS", "Agente CS", "Soporte", "Dirección comercial/Finanzas", "Analítica"]
qp = st.query_params
if "cuenta" in qp:            # ?cuenta=WS-xxxxx&corte=AAAA-MM-DD&rol=...&k=...&yo=...
    st.session_state["cuenta"] = qp["cuenta"]
    st.session_state["pagina"] = "Cuentas en riesgo"
    if qp.get("corte") in L.CORTES:
        st.session_state["corte"] = qp["corte"]
    if qp.get("rol") in ROLES:
        st.session_state["rol"] = qp["rol"]
    if qp.get("k", "").isdigit() and L.K_MIN <= int(qp["k"]) <= L.K_MAX:
        st.session_state["k"] = int(qp["k"])
    if qp.get("yo"):
        st.session_state["yo_enlace"] = qp["yo"]
    st.query_params.clear()
st.session_state.setdefault("k", L.K_DEFAULT)

# ---------- encabezado superior ----------
h = st.columns([3, 2, 1, 2])
busqueda = h[0].text_input("Buscar", placeholder="Buscar cuenta (WS-00286)…", label_visibility="collapsed").strip()
rol = h[1].selectbox("Rol simulado", ROLES, key="rol", label_visibility="collapsed", format_func=lambda x: f"Rol: {x}")
campana = h[2].popover("🔔 3")
corte = h[3].selectbox("Fecha de corte", list(L.CORTES), key="corte", label_visibility="collapsed",
                       format_func=lambda k: f"Corte {L.CORTES[k]['etiqueta']}"
                       + ("" if k == L.CORTE_DEFAULT else " · histórico"))
C = L.CORTES[corte]
MESES, EVAL = C["meses"], C["eval"]
base, ev, met = cargar(corte)
ART = artefacto()

# asignaciones del supervisor (registro de solo agregar): la última de cada cuenta en este corte manda
asg = leer(ASG_CSV, ASG_COLS)
AGENTES = sorted(r for r in base["responsable"].unique() if r != "Sin asignar")
base = base.copy()
ultima = asg[asg["corte"] == corte].groupby("account_id").tail(1).set_index("account_id")["responsable"]
base["responsable"] = base["account_id"].map(ultima).fillna(base["responsable"])

with st.sidebar:
    st.markdown(f"<h2 style='color:{INDIGO};margin:0'>leadsales</h2>"
                "<div style='letter-spacing:.25em;font-size:.65rem;color:#0D0F61;margin-bottom:12px'>INTELLIGENCE</div>",
                unsafe_allow_html=True)
    nav = st.container()
    st.divider()
    yo = None
    if rol == "Agente CS":
        if st.session_state.get("yo_enlace") in AGENTES:
            st.session_state["yo"] = st.session_state.pop("yo_enlace")
        yo = st.selectbox("Soy el responsable", AGENTES, key="yo")
    k = st.slider("Atenciones por semana", L.K_MIN, L.K_MAX, key="k",
                  help="Capacidad hipotética del equipo. La presentación usó 3, 6 y 13 como escenarios "
                       "conservador, base y optimista.")
    st.caption(f"Cupo del ciclo de 2 semanas: {L.cupo_ciclo(k)} cuentas · supuesto, no capacidad real")

equipo = L.aplicar_capacidad(base, k)
df = equipo[equipo["responsable"] == yo] if rol == "Agente CS" else equipo

alertas = df[df["estado_efectivo"].isin(["ELIGIBLE", "CAPACITY_BLOCKED"])]
alertas_eq = equipo[equipo["estado_efectivo"].isin(["ELIGIBLE", "CAPACITY_BLOCKED"])]
n_bloq = int((df["estado_efectivo"] == "CAPACITY_BLOCKED").sum())

with campana:
    st.write(f"**{(alertas['regla']=='R-01').sum()}** alertas R-01 en el corte del {C['corto']}")
    st.write(f"Plazo de revisión al {C['plazo_txt']} · quedan **{L.dias_restantes(C['plazo'], EVAL)}** días")
    st.write(f"**{n_bloq}** cuentas en cola por capacidad (revisión semanal)")

with nav:
    pagina = st.radio("Pantalla", PANTALLAS, key="pagina", label_visibility="collapsed",
                      format_func=lambda p: f"{p}   ·  {len(alertas)}" if p == "Cuentas en riesgo" else p)
    st.caption(f"Corte {C['etiqueta']} · evaluación {C['eval_txt']}")

PUEDE_DECIDIR = rol == "Supervisor CS"
PUEDE_PROPONER = rol in ("Supervisor CS", "Agente CS")


def enlace(acct):
    q = {"cuenta": acct, "corte": corte, "rol": rol, "k": k}
    if yo:
        q["yo"] = yo
    return "?" + urlencode(q)


# =====================================================================
# 1 · CUENTAS EN RIESGO
# =====================================================================
if pagina == "Cuentas en riesgo":
    st.title("Cuentas en riesgo")
    st.caption("Prioridad de revisión preventiva · mensajes como señal · una persona autoriza")

    st.caption(C["nota"])
    r01_todas = df[df["regla"] == "R-01"]
    r01_pos = r01_todas[r01_todas["mrr_usd"] > 0]
    c = st.columns(4)
    kpi(c[0], f"{len(df):,}", "Cuentas activas", f"corte {C['corto']}")
    kpi(c[1], f"{len(r01_todas):,}", "Caída de uso ≥50% · R-01",
        f"{len(r01_pos):,} con MRR > 0 · {len(r01_todas) - len(r01_pos)} en cero: revisar", color=CORAL)
    kpi(c[2], L.fmt_usd(r01_pos["mrr_usd"].sum()), "MRR de esas cuentas",
        "USD/mes · exposición, no pérdida")
    kpi(c[3], f"{len(alertas):,}", "En cola de revisión",
        f"R-01 y R-02 · plazo R-01 {C['plazo_txt']} · {n_bloq} esperan cupo")

    st.subheader("Cola de revisión")
    st.caption(f"Evaluación: {C['eval_txt']} · corte mensual completo · el cupo depende de las atenciones por semana")

    def limpiar():
        st.session_state["f_reg"] = ["R-01", "R-02"]
        st.session_state["f_est"] = ["ELIGIBLE", "CAPACITY_BLOCKED"]
        st.session_state["f_plan"] = []

    f = st.columns([1, 2, 1, 1, 1], vertical_alignment="bottom")
    reglas = f[0].multiselect("Regla", ["R-01", "R-02"], default=["R-01", "R-02"], key="f_reg",
                              help="Vacío = todas, incluidas cuentas sin regla")
    est = f[1].multiselect("Elegibilidad", L.ESTADOS, default=["ELIGIBLE", "CAPACITY_BLOCKED"], key="f_est")
    planes = f[2].multiselect("Plan", sorted(df["plan"].dropna().unique()), key="f_plan", placeholder="Todos")
    topn = f[3].number_input("Mostrar", 10, 300, 25, step=5)
    f[4].button("Limpiar", on_click=limpiar)

    if busqueda:
        v = df[df["account_id"].str.contains(busqueda, case=False, regex=False)]
        texto = (f"{len(v):,} cuenta{'' if len(v) == 1 else 's'} coincide{'' if len(v) == 1 else 'n'} con «{busqueda}»"
                 " · la búsqueda ignora los filtros")
    else:
        v = df[df["estado_efectivo"].isin(est)]
        if reglas:
            v = v[v["regla"].isin(reglas)]
        if planes:
            v = v[v["plan"].isin(planes)]
        texto = f"{len(v):,} cuentas con estos filtros"
    v = v.sort_values(["r05_rank", "account_id"], na_position="last")
    st.caption(f"{texto} · se muestran las primeras {int(topn)}")
    v = v.head(int(topn))

    def barras(vals):
        num = [x for x in vals if pd.notna(x)]
        mx = max(num) if num and max(num) > 0 else 1
        return '<span class="bars">' + "".join(
            f'<i style="height:{max(3, int(28 * (0 if pd.isna(x) else x) / mx))}px" title="{"—" if pd.isna(x) else int(x)}"></i>'
            for x in vals) + "</span>"

    def fila(r):
        d = L.dias_restantes(r["plazo"], EVAL)
        plazo = "—" if d is None else f'{r["plazo"]:%d %b} · {d} d'
        return (f'<tr><td><span class="av">{r["account_id"][-2:]}</span>'
                f'{r["account_id"]}'
                f'<br><small style="color:#A9ACB0;margin-left:36px">{r["plan"]}</small></td>'
                f'<td>{chip(r["regla"])}</td>'
                f'<td>{barras([r[f"msg_{m}"] for m in MESES])}<b>{L.fmt_pct(r["cambio_pct"])}</b></td>'
                f'<td>{L.fmt_usd(r["mrr_usd"])}</td>'
                f'<td>{r["churn_probability"]:.1%}<br><small style="color:#A9ACB0">baseline preliminar</small></td>'
                f'<td>{chip(r["estado_efectivo"])}</td><td>{plazo}</td>'
                f'<td>{r["responsable"]}</td></tr>')

    st.markdown(
        f'<table class="cola"><tr><th>Cuenta</th><th>Regla</th><th>Mensajes {MESES[0]}–{MESES[-1]}</th>'
        '<th>MRR USD/mes (exposición)</th><th>Prob. 30d</th><th>Elegibilidad</th>'
        '<th>Plazo</th><th>Responsable</th></tr>' + "".join(fila(r) for _, r in v.iterrows()) + "</table>",
        unsafe_allow_html=True)
    st.caption("Orden R-05 · probabilidad excluida · detalle de cuenta pendiente.")
    st.download_button("Exportar CSV (vista actual)", v.to_csv(index=False).encode("utf-8"),
                       f"cola_revision_{corte}.csv", "text/csv")


st.markdown('<div class="foot">Datos del paquete v3 · IDs seudonimizados · asociación, no causalidad · MRR = exposición, no pérdida ni CLV · '
            'Costos y capacidad HIPOTÉTICOS</div>', unsafe_allow_html=True)
