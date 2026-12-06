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
ASG_COLS = ["asignacion_id", "account_id", "responsable_anterior", "responsable", "rol", "fecha"]
PANTALLAS = ["Cuentas en riesgo", "Detalle de cuenta", "Tareas y capacidad", "Exploración histórica",
             "Evidencia y resultados", "Registro y auditoría"]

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
def cargar():
    return L.load()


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
if "cuenta" in qp:            # ?cuenta=WS-xxxxx&rol=...&k=...&yo=...
    st.session_state["cuenta"] = qp["cuenta"]
    st.session_state["pagina"] = "Detalle de cuenta"
    if qp.get("rol") in ROLES:
        st.session_state["rol"] = qp["rol"]
    if qp.get("k", "").isdigit() and L.K_MIN <= int(qp["k"]) <= L.K_MAX:
        st.session_state["k"] = int(qp["k"])
    if qp.get("yo"):
        st.session_state["yo_enlace"] = qp["yo"]
    st.query_params.clear()
st.session_state.setdefault("k", L.K_DEFAULT)

# ---------- encabezado superior ----------
h = st.columns([3, 2, 1])
busqueda = h[0].text_input("Buscar", placeholder="Buscar cuenta (WS-00286)…", label_visibility="collapsed").strip()
rol = h[1].selectbox("Rol simulado", ROLES, key="rol", label_visibility="collapsed", format_func=lambda x: f"Rol: {x}")
campana = h[2].popover("🔔 3")
C = L.CORTE
MESES, EVAL = C["meses"], C["eval"]
base, ev, met = cargar()
ART = artefacto()

# asignaciones del supervisor (registro de solo agregar): la última de cada cuenta manda
asg = leer(ASG_CSV, ASG_COLS)
AGENTES = sorted(r for r in base["responsable"].unique() if r != "Sin asignar")
base = base.copy()
ultima = asg.groupby("account_id").tail(1).set_index("account_id")["responsable"]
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
    q = {"cuenta": acct, "rol": rol, "k": k}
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
                f'<a href="{enlace(r["account_id"])}" target="_self">{r["account_id"]}</a>'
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
    st.caption("Orden R-05 · probabilidad excluida · haz clic en una cuenta para abrir su detalle.")
    st.download_button("Exportar CSV (vista actual)", v.to_csv(index=False).encode("utf-8"),
                       "cola_revision_2026-10-31.csv", "text/csv")

# =====================================================================
# 2 · DETALLE DE CUENTA
# =====================================================================
elif pagina == "Detalle de cuenta":
    st.title("Detalle de cuenta")
    ids = df.sort_values(["r05_rank", "account_id"], na_position="last")["account_id"].tolist()
    if not ids:
        st.info("Sin cuentas para este rol."); st.stop()
    actual = st.session_state.get("cuenta", ids[0])
    if busqueda.upper() in ids:
        actual = busqueda.upper()
    acct = st.selectbox("Cuenta", ids, index=ids.index(actual) if actual in ids else 0)
    st.session_state["cuenta"] = acct
    r = df[df["account_id"] == acct].iloc[0]
    regla = r["regla"]

    st.markdown(f'<span class="av big">{acct[-2:]}</span><span style="font-size:1.5rem;font-weight:700">{acct}</span> '
                f'<span style="color:#A9ACB0">· {r["plan"]} · {r["segmento"]}</span> &nbsp; '
                + chip(regla if regla != "—" else "SIN REGLA") + " " + chip(r["estado_efectivo"]),
                unsafe_allow_html=True)
    c = st.columns(5)
    kpi(c[0], r["plan"], "Plan", f"{r['segmento']} · {r['pais'] if pd.notna(r['pais']) else '—'}")
    kpi(c[1], f"{r['days_tenure'] // 30} meses", "Antigüedad", r["industria"])
    kpi(c[2], L.fmt_usd(r["mrr_usd"]), "MRR USD/mes (exposición)", "fin de mes")
    kpi(c[3], L.fmt_pct(r["cambio_pct"]), "Cambio de mensajes", f"{MESES[-1]} vs {MESES[-2]}")
    kpi(c[4], f"{r['churn_probability']:.1%}", "Prob. 30d", "baseline preliminar · no es éxito de intervención")

    izq, der = st.columns([3, 2])
    with izq.container(border=True):
        st.subheader("Uso de los últimos 4 meses")
        msgs = [r[f"msg_{m}"] for m in MESES]
        fig = go.Figure()
        fig.add_scatter(x=MESES, y=msgs, name="Mensajes", mode="lines+markers",
                        line=dict(color=VIOLETA, width=3))
        fig.add_scatter(x=MESES, y=[r[f"chats_{m}"] for m in MESES], name="Chats", mode="lines+markers",
                        line=dict(color="#A9ACB0", width=2, dash="dot"))
        fig.add_shape(type="line", x0=MESES[-2], x1=MESES[-2], y0=0, y1=1, yref="paper",
                      line=dict(color="#A9ACB0", dash="dot"))
        fig.add_annotation(x=MESES[-2], y=1, yref="paper", text="mes base", showarrow=False, yshift=10,
                           font=dict(size=11, color="#A9ACB0"))
        fig.add_annotation(x=MESES[-1], y=msgs[-1] if pd.notna(msgs[-1]) else 0, text=L.fmt_pct(r["cambio_pct"]),
                           showarrow=True, arrowcolor=CORAL, font=dict(color=CORAL, size=13), ay=-30)
        grafica(fig, arriba=30)
        st.caption(f"Mes base de la comparación: {MESES[-2]}. Valores faltantes se muestran vacíos, no como 0.")
    with der.container(border=True):
        st.subheader("Por qué esta alerta")
        st.write(f"**Regla:** {regla + ' v0.1' if regla != '—' else 'sin regla'} · **Corte:** {C['etiqueta']} · "
                 f"**Ventana:** {MESES[0]}–{MESES[-1]}")
        st.write("**m0–m3:** " + " · ".join(L.entero(r[f'msg_{m}']) for m in reversed(MESES)))
        st.write(f"**Completitud:** {sum(pd.notna(x) for x in msgs)} de 4 meses con datos")
        if regla == "R-02":
            st.caption("R-02: umbral candidato, evidencia exploratoria de dos caídas.")
        if pd.notna(r["motivo"]):
            st.write(r["motivo"])
        sube = L.explicar(r, ART)
        st.write("**Lo que más sube su probabilidad en el modelo:** "
                 + (", ".join(sube) if sube else "ninguna variable la sube sobre el promedio") + ".")
        with st.popover("¿Cómo se calcula?"):
            st.write("R-01: (mensajes mes actual − mes previo) / mes previo ≤ −50%, con base > 0 y "
                     "dos meses completos comparables. Revisión de CS en ≤ 15 días.")
            st.write("R-02: caídas consecutivas en cuatro meses completos. "
                     "La señal de sentimiento por sí sola no genera alerta (R-04).")
            st.write("Probabilidad: modelo de regresión logística guardado en models/. Compara cada variable "
                     "de la cuenta con el promedio de las cuentas de entrenamiento.")

    st.subheader("Responsable")
    st.write(f"Responsable actual: **{r['responsable']}**")
    if PUEDE_DECIDIR and regla in ("R-01", "R-02"):
        carga = alertas_eq.groupby("responsable").size()
        a = st.columns([2, 1, 2], vertical_alignment="bottom")
        nuevo_resp = a[0].selectbox("Asignar a", AGENTES, key=f"asg{acct}",
                                    index=AGENTES.index(r["responsable"]) if r["responsable"] in AGENTES else 0,
                                    format_func=lambda x: f"{x} · {int(carga.get(x, 0))} alertas asignadas")
        if a[1].button("Asignar", disabled=nuevo_resp == r["responsable"]):
            agregar(ASG_CSV, ASG_COLS, dict(
                asignacion_id=f"ASG-{acct}-{int((asg['account_id'] == acct).sum()) + 1:03d}", account_id=acct,
                responsable_anterior=r["responsable"], responsable=nuevo_resp, rol=rol, fecha=ahora()))
            st.rerun()
    elif PUEDE_DECIDIR:
        st.caption("Solo se asignan cuentas con regla R-01 o R-02.")

    st.subheader("Antes de actuar")
    k3 = st.columns(3)
    k3[0].checkbox("Estacionalidad del negocio", key=f"a1{acct}")
    k3[1].checkbox("Falla técnica temporal", key=f"a2{acct}")
    k3[2].checkbox("Cambio de operación del cliente", key=f"a3{acct}")
    revisada = st.checkbox("Revisé las explicaciones alternativas", key=f"rev{acct}")
    st.caption("Causa: hipótesis, no confirmada · fuente: —  · incertidumbre: —")

    rec = L.accion_recomendada(r)
    nombre, quien, costo, nota = L.CATALOGO[rec]
    ok, razon = L.puede_ejecutar(r)
    st.subheader("Acción recomendada")
    st.markdown(f"**{rec} · {nombre}** · {quien} · costo **${costo:,.1f} (HIPOTÉTICO)** · {nota}")
    if not ok:
        st.warning(f"Ejecución deshabilitada: {razon}")

    dec = leer(DEC_CSV, DEC_COLS)
    previas = dec[dec["account_id"] == acct]

    def registrar(estado, accion, motivo):
        n = len(previas) + 1
        did = f"DEC-{acct}-{n:03d}"
        agregar(DEC_CSV, DEC_COLS, dict(
            decision_id=did, account_id=acct, regla=regla + " v0.1", recomendada=rec, decidida=accion,
            estado=estado, override_humano="Sí" if accion != rec or estado in ("MODIFIED", "REJECTED") else "No",
            motivo=motivo, rol=rol, fecha=ahora()))
        if estado in ("APPROVED", "MODIFIED"):
            agregar(EXE_CSV, EXE_COLS, dict(
                execution_id=f"EXE-{acct}-{n:03d}", decision_id=did, account_id=acct, accion=accion,
                fecha_limite=str(r["plazo"].date()) if pd.notna(r["plazo"]) else "—",
                estado="NOT_STARTED", fecha=ahora()))
        st.rerun()

    if PUEDE_DECIDIR or PUEDE_PROPONER:
        motivo = st.text_input("Motivo (obligatorio para modificar o rechazar)", key=f"mot{acct}")
        nueva = st.selectbox("Acción si modificas", list(L.CATALOGO), index=list(L.CATALOGO).index(rec),
                             format_func=lambda x: f"{x} · {L.CATALOGO[x][0]}", key=f"nueva{acct}")
        b = st.columns(3)
        if PUEDE_DECIDIR:
            if b[0].button("Autorizar", type="primary", disabled=not ok):
                if not revisada:
                    st.error("Marca la revisión de explicaciones alternativas antes de autorizar.")
                else:
                    registrar("APPROVED", rec, motivo or "Revisión preventiva autorizada")
            if b[1].button("Modificar", disabled=not ok):
                if not motivo.strip():
                    st.error("El motivo es obligatorio.")
                elif nueva == "A02":
                    st.error("A02 requiere Dirección comercial y Finanzas.")
                else:
                    registrar("MODIFIED", nueva, motivo)
            if b[2].button("Rechazar", disabled=regla == "—"):
                if not motivo.strip():
                    st.error("El motivo es obligatorio.")
                else:
                    registrar("REJECTED", "A06", motivo)
        elif b[0].button("Proponer", type="primary", disabled=not ok):
            registrar("PENDING", rec, motivo or "Revisión humana pendiente")
    else:
        st.info("Este rol es de solo lectura.")

    st.subheader("Historial de decisiones (solo se agrega)")
    st.dataframe(previas.drop(columns=["account_id"]) if len(previas) else
                 pd.DataFrame({"": ["Sin decisiones registradas"]}),
                 hide_index=True, width="stretch")
    with st.expander("Contexto de soporte (exploratorio)"):
        st.write("No hay texto de soporte posterior al 16-ago en el paquete v3. "
                 "No es disparador; sin respaldo estadístico (el sentimiento no se usa para alertar).")

# =====================================================================
# 3 · TAREAS Y CAPACIDAD
# =====================================================================
elif pagina == "Tareas y capacidad":
    st.title("Tareas y capacidad")
    st.subheader("Ejecuciones del piloto")
    exe = leer(EXE_CSV, EXE_COLS)
    dec = leer(DEC_CSV, DEC_COLS)
    if rol == "Agente CS":
        exe = exe[exe["account_id"].isin(df["account_id"])]
    if exe.empty:
        st.info("Aún no hay ejecuciones. Se crean al autorizar o modificar una decisión.")
    else:
        # último estado por ejecución: el registro se escribe en orden, la última fila es la vigente
        ult = exe.groupby("execution_id").tail(1)
        ult = ult.merge(dec[["decision_id", "decidida"]], on="decision_id", how="left")
        ult["costo_real_usd"] = "—"; ult["resultado_30d"] = "UNKNOWN · pendiente"
        filtro = st.multiselect("Estado", ["NOT_STARTED", "STARTED", "COMPLETED", "FAILED", "CANCELLED"],
                                placeholder="Todos")
        st.dataframe(ult[ult["estado"].isin(filtro)] if filtro else ult, hide_index=True,
                     width="stretch")
        if PUEDE_PROPONER:
            c = st.columns([2, 2, 1], vertical_alignment="bottom")
            e = c[0].selectbox("Ejecución", ult["execution_id"])
            nuevo = c[1].selectbox("Nuevo estado", ["STARTED", "COMPLETED", "FAILED", "CANCELLED"])
            if c[2].button("Registrar"):
                base_row = ult[ult["execution_id"] == e].iloc[0]
                agregar(EXE_CSV, EXE_COLS, dict(
                    execution_id=e, decision_id=base_row["decision_id"], account_id=base_row["account_id"],
                    accion=base_row["accion"], fecha_limite=base_row["fecha_limite"], estado=nuevo, fecha=ahora()))
                st.rerun()

    st.subheader("Capacidad del equipo · HIPOTÉTICO")
    st.caption(f"Se ajusta con «Atenciones por semana» en la barra lateral. No es capacidad real: la presentación usó 3, 6 y 13 "
               f"como escenarios conservador, base y optimista. Cada atención toma {L.HORAS_POR_ATENCION} h y cuesta "
               f"USD {L.COSTO_ATENCION}; el escenario base usa 16 h del equipo menos 4 de reserva. "
               f"Ciclo de revisión de 2 semanas ({C['ciclo']}). Las cuentas con contacto de KAM en curso no consumen cupo.")
    bloq_eq = int((equipo["estado_efectivo"] == "CAPACITY_BLOCKED").sum())
    usados = min(int((equipo["estado_efectivo"] == "ELIGIBLE").sum()), L.cupo_ciclo(k))
    c = st.columns(4)
    kpi(c[0], k, "Atenciones por semana", f"ciclo de 2 semanas: {L.cupo_ciclo(k)}")
    kpi(c[1], k * L.HORAS_POR_ATENCION, "Horas de atención / semana", "HIPOTÉTICO")
    kpi(c[2], L.fmt_usd(k * L.SEMANAS_PILOTO * L.COSTO_ATENCION), f"Costo del piloto · {L.SEMANAS_PILOTO} semanas",
        f"{k * L.SEMANAS_PILOTO} atenciones · {k * L.SEMANAS_PILOTO * L.HORAS_POR_ATENCION} h · HIPOTÉTICO")
    kpi(c[3], bloq_eq, "Cola bloqueada", "CAPACITY_BLOCKED · todo el equipo")
    st.progress(usados / L.cupo_ciclo(k), text=f"Uso del cupo del ciclo: {usados} de {L.cupo_ciclo(k)}")

    st.markdown("**Alertas por responsable** (todo el equipo)")
    por_resp = alertas_eq.groupby("responsable").size().sort_values(ascending=False)
    grafica(go.Figure(go.Bar(x=por_resp.index.astype(str), y=por_resp.values, marker_color=VIOLETA)), 280)
    st.caption("El supervisor reparte las cuentas desde el detalle de cada cuenta.")

    st.markdown("**Cola CAPACITY_BLOCKED** (reevaluar semanal)")
    blk = df[df["estado_efectivo"] == "CAPACITY_BLOCKED"].sort_values("r05_rank")
    urg = blk[(blk["regla"] == "R-01")]
    if len(urg):
        st.warning(f"{len(urg)} cuentas R-01 bloqueadas con plazo al {C['plazo_txt']}: escalar a supervisor.")
    st.dataframe(blk[["account_id", "regla", "r05_rank", "mrr_usd", "plazo", "responsable"]].head(50),
                 hide_index=True, width="stretch",
                 column_config={"mrr_usd": st.column_config.NumberColumn("MRR USD/mes (exposición)", format="$%.0f"),
                                "plazo": st.column_config.DateColumn(format="DD MMM")})
    st.caption(f"Se muestran {min(50, len(blk))} de {len(blk):,}.")

# =====================================================================
# 4 · EXPLORACIÓN HISTÓRICA
# =====================================================================
elif pagina == "Exploración histórica":
    st.title("Exploración histórica")
    hist = historico()
    ini, fin = pd.Period(hist["mes"].min()), pd.Period(hist["mes"].max())
    st.caption(f"Cuentas activas al cierre de cada mes, de {L.MES_TXT[ini.month]} a {L.MES_TXT[fin.month]} de {fin.year}, "
               "y si se dieron de baja en los 30 días siguientes. Asociación, no causalidad.")
    f = st.columns(2)
    sel_plan = f[0].multiselect("Plan", sorted(hist["plan"].unique()), placeholder="Todos", key="h_plan")
    sel_seg = f[1].multiselect("Segmento", sorted(hist["segmento"].unique()), placeholder="Todos", key="h_seg")
    if sel_plan:
        hist = hist[hist["plan"].isin(sel_plan)]
    if sel_seg:
        hist = hist[hist["segmento"].isin(sel_seg)]
    if hist.empty:
        st.info("No hay cuentas con estos filtros."); st.stop()
    c = st.columns(3)
    kpi(c[0], f"{len(hist):,}", "Cuentas-mes", "una cuenta en un mes")
    kpi(c[1], f"{int(hist['baja_30d'].sum()):,}", "Bajas a 30 días")
    kpi(c[2], f"{hist['baja_30d'].mean():.1%}", "Tasa de baja a 30 días")

    izq, der = st.columns(2)
    with izq.container(border=True):
        st.subheader("Por mes de cierre")
        pm = hist.groupby("mes")["baja_30d"].agg(["mean", "sum", "count"])
        etiquetas = [L.MES_TXT[pd.Period(m).month][:3] for m in pm.index]
        grafica(go.Figure(go.Bar(x=etiquetas, y=pm["mean"] * 100, marker_color=VIOLETA,
                                 text=[f"{x:.1%}" for x in pm["mean"]], textposition="outside",
                                 customdata=pm[["sum", "count"]],
                                 hovertemplate="%{y:.1f}% · %{customdata[0]} de %{customdata[1]}<extra></extra>"))
                .update_yaxes(title="% de baja a 30 días"))
    with der.container(border=True):
        st.subheader("Por antigüedad")
        grupos = pd.cut(hist["antiguedad_meses"], [-1, 3, 6, 12, 1000],
                        labels=["0 a 3 meses", "4 a 6 meses", "7 a 12 meses", "más de 12 meses"])
        pa = hist.groupby(grupos, observed=True)["baja_30d"].agg(["mean", "sum", "count"])
        grafica(go.Figure(go.Bar(x=pa.index.astype(str), y=pa["mean"] * 100, marker_color=VIOLETA,
                                 text=[f"{x:.1%}" for x in pa["mean"]], textposition="outside",
                                 customdata=pa[["sum", "count"]],
                                 hovertemplate="%{y:.1f}% · %{customdata[0]} de %{customdata[1]}<extra></extra>"))
                .update_yaxes(title="% de baja a 30 días"))

    with st.container(border=True):
        st.subheader("Con y sin cada señal")
        senales = {"Caída de mensajes ≥50%": hist.dropna(subset=["caida"]).assign(s=lambda x: x["caida"] == 1),
                   "En mora al cierre": hist.assign(s=hist["mora"]),
                   "Menos de 15 días activos": hist.assign(s=hist["poco_uso"])}
        con = [d.loc[d["s"], "baja_30d"].mean() * 100 for d in senales.values()]
        sin = [d.loc[~d["s"], "baja_30d"].mean() * 100 for d in senales.values()]
        pct = lambda x: f"{x:.1f}%" if pd.notna(x) else "sin casos"
        grafica(go.Figure([
            go.Bar(x=list(senales), y=con, name="Con la señal", marker_color=CORAL,
                   text=[pct(x) for x in con], textposition="outside"),
            go.Bar(x=list(senales), y=sin, name="Sin la señal", marker_color=LAVANDA,
                   text=[pct(x) for x in sin], textposition="outside")])
                .update_layout(barmode="group").update_yaxes(title="% de baja a 30 días"), 320)
        st.caption("La caída de mensajes solo se mide cuando el mes anterior es comparable. "
                   "La mora pasa a Cobranza con R-03 y el poco uso es contexto; ninguna de las dos genera alerta sola.")

# =====================================================================
# 5 · EVIDENCIA Y RESULTADOS
# =====================================================================
elif pagina == "Evidencia y resultados":
    st.title("Evidencia y resultados")
    st.subheader("Evidencia de la señal")
    t = met["evidencia_total"]
    st.caption(f"SOLO LECTURA · {met['evidencia_periodo']} · baja en los 30 días siguientes · "
               "asociación, no causalidad")
    c = st.columns(3)
    kpi(c[0], f"{t['True']['tasa']:.2%}", "Baja a 30 días CON caída de mensajes ≥50%",
        f"{t['True']['bajas']:,} de {t['True']['n']:,} cuentas-mes")
    kpi(c[1], f"{t['False']['tasa']:.2%}", "Baja a 30 días SIN caída",
        f"{t['False']['bajas']:,} de {t['False']['n']:,} cuentas-mes")
    o, lo, hi = met["odds_ratio"]
    kpi(c[2], f"OR {o:.2f}", "Asociación ajustada", f"mismo plan, antigüedad y mes · IC 95% {lo:.2f} a {hi:.2f}")
    piv = ev.pivot(index="mes", columns="caida", values="tasa_pct").rename(
        columns={True: "Con caída", False: "Sin caída"})
    meses_ev = [L.MES_TXT[pd.Period(m).month][:3] for m in piv.index]
    grafica(go.Figure([go.Bar(x=meses_ev, y=piv["Con caída"], name="Con caída", marker_color=VIOLETA),
                       go.Bar(x=meses_ev, y=piv["Sin caída"], name="Sin caída", marker_color=LAVANDA)])
            .update_layout(barmode="group").update_yaxes(title="% de baja a 30 días"), 320)

    st.subheader("Modelo de apoyo")
    mm = ART["metricas"]
    st.caption(f"Regresión logística entrenada con los {ART['entrenamiento']} y probada con los {ART['prueba']}: "
               f"{mm['test_n']:,} casos y {mm['test_eventos']} bajas. Unidad: una cuenta al cierre de mes. "
               "Horizonte: baja en los 30 días siguientes. Se eligió porque su probabilidad se puede explicar variable "
               "por variable; ordena el riesgo, pero no decide la acción ni ordena la cola.")
    c = st.columns(3)
    kpi(c[0], f"{mm['roc_auc']:.3f}", "ROC-AUC", "0.5 sería azar")
    kpi(c[1], f"{mm['pr_auc']:.3f}", "PR-AUC", f"azar: {mm['prevalencia']:.3f}")
    kpi(c[2], f"{mm['brier']:.4f}", "Brier", f"sin modelo: {mm['brier_sin_modelo']:.4f}")
    izq, der = st.columns(2)
    with izq.container(border=True):
        st.subheader("Probabilidad contra baja real")
        cal = ART["calibracion"]
        quintos = [f"Quinto {i}" for i in range(1, len(cal["predicha"]) + 1)]
        grafica(go.Figure([go.Bar(x=quintos, y=[x * 100 for x in cal["predicha"]], name="Probabilidad promedio",
                                  marker_color=VIOLETA),
                           go.Bar(x=quintos, y=[x * 100 for x in cal["real"]], name="Baja real", marker_color=LAVANDA)])
                .update_layout(barmode="group").update_yaxes(title="%"))
        st.caption("Cuentas de prueba ordenadas por probabilidad y divididas en cinco grupos del mismo tamaño.")
    with der.container(border=True):
        st.subheader("Qué variables mueven el riesgo")
        efe = L.efectos(ART)
        grafica(go.Figure(go.Bar(x=efe.values, y=efe.index, orientation="h",
                                 marker_color=[CORAL if x > 0 else VIOLETA for x in efe.values]))
                .update_xaxes(title="← baja el riesgo · sube el riesgo →"), 420)
        st.caption("Variables numéricas en la misma escala. La caída de mensajes casi no pesa en el modelo porque "
                   "algunas cuentas multiplican su uso de un mes a otro; por eso la alerta usa la regla R-01.")

    lb = met["linea_base"]
    st.subheader("Línea base · sin piloto")
    st.caption("Cuentas activas al 30 sep seguidas al 31 oct. Retención de ingreso con el MRR, no con la contabilidad.")
    c = st.columns(3)
    kpi(c[0], f"{lb['retencion_cuentas']:.2%}", "Retención de cuentas",
        f"{lb['cuentas'] - lb['bajas']:,} de {lb['cuentas']:,} siguieron activas")
    kpi(c[1], f"{lb['grr']:.2%}", "Ingreso retenido",
        f"USD {lb['mrr_retenido']:,.0f} de {lb['mrr_inicial']:,.0f} · sin contar aumentos")
    kpi(c[2], f"{lb['nrr']:.2%}", "Ingreso con aumentos",
        f"USD {lb['mrr_con_aumentos']:,.0f} de {lb['mrr_inicial']:,.0f}")

    st.subheader("Resultados del piloto")
    c = st.columns(4)
    for col, n in zip(c, ["Retención a 30 días", "Retención de ingresos", "Lift incremental",
                          "Costo por cuenta retenida"]):
        kpi(col, "UNKNOWN", n, "Pendiente · piloto sin resultados")
    st.info("El efecto de las intervenciones no es medible sin grupo de comparación y piloto aleatorizado.")
    dec = leer(DEC_CSV, DEC_COLS); exe = leer(EXE_CSV, EXE_COLS)
    st.markdown("**Flujo operativo** (solo actividad, no resultado)")
    f = st.columns(3)
    kpi(f[0], len(alertas), "Alerta", "abiertas")
    kpi(f[1], dec["account_id"].nunique() if len(dec) else 0, "Revisada", "con decisión")
    kpi(f[2], int((exe.groupby("execution_id").tail(1)["estado"] != "NOT_STARTED").sum()) if len(exe) else 0,
        "Contactada / en curso", "ejecuciones iniciadas")

# =====================================================================
# 6 · REGISTRO Y AUDITORÍA
# =====================================================================
else:
    st.title("Registro y auditoría")
    if rol not in ("Supervisor CS", "Analítica"):
        st.warning("Sin acceso para este rol."); st.stop()
    dec = leer(DEC_CSV, DEC_COLS)
    c = st.columns(4)
    kpi(c[0], len(dec), "Decisiones", "registradas")
    kpi(c[1], "—", "Abstenciones R-04", "no derivable con v3")
    kpi(c[2], int((df["estado_efectivo"] == "REVIEW_REQUIRED").sum()), "Uso previo en cero / por revisar", "REVIEW_REQUIRED")
    kpi(c[3], int((df["estado_efectivo"] == "INSUFFICIENT_DATA").sum()), "Datos insuficientes", "INSUFFICIENT_DATA")
    t1, t2, t3 = st.tabs(["Decisiones", "Asignaciones", "Abstenciones R-04"])
    with t1:
        st.dataframe(dec if len(dec) else pd.DataFrame({"": ["Sin decisiones registradas"]}),
                     hide_index=True, width="stretch")
        st.caption("Registro de solo agregar: las decisiones nunca se sobrescriben.")
    with t2:
        st.dataframe(asg if len(asg) else pd.DataFrame({"": ["Sin asignaciones registradas"]}),
                     hide_index=True, width="stretch")
        st.caption("Cada cambio de responsable queda como una fila nueva.")
    with t3:
        st.info("R-04 (sentimiento aislado sin alerta) no se puede derivar con v3: el texto de "
                "Intercom llega solo hasta el 16-ago.")
    st.markdown("**Banderas de suspensión de regla**")
    b = st.columns(3)
    b[0].checkbox("Contactos duplicados", disabled=True)
    b[1].checkbox("Incentivos sin autorización", disabled=True)
    b[2].checkbox("Datos críticos ausentes", disabled=True)
    st.caption("R-01 / R-02 sin suspensión registrada.")

st.markdown('<div class="foot">Datos del paquete v3 · IDs seudonimizados · asociación, no causalidad · MRR = exposición, no pérdida ni CLV · '
            'Costos y capacidad HIPOTÉTICOS</div>', unsafe_allow_html=True)
