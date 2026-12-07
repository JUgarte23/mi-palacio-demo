import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import date, timedelta
import io

# --- CONFIGURACIÓN DE PÁGINA Y ESTILOS ---
st.set_page_config(
    page_title="DEMO | Mi Palacio Day Care",
    page_icon="🧸",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    .block-container {
        padding-top: 3.5rem;
        padding-bottom: 2rem;
    }
    .metric-card {
        background-color: var(--secondary-background-color);
        color: var(--text-color);
        border: 1px solid rgba(128, 128, 128, 0.25);
        border-radius: 12px;
        padding: 16px 20px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.08);
        margin-bottom: 12px;
    }
    .badge {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        color: #ffffff;
    }
    .legend-box {
        display: flex;
        flex-wrap: wrap;
        gap: 14px;
        margin-bottom: 14px;
        padding: 12px 16px;
        background-color: var(--secondary-background-color);
        color: var(--text-color);
        border-radius: 10px;
        border: 1px solid rgba(128, 128, 128, 0.25);
        font-size: 0.88rem;
        align-items: center;
    }
    .legend-item {
        display: flex;
        align-items: center;
        gap: 6px;
        color: var(--text-color);
    }
    .legend-dot {
        width: 14px;
        height: 14px;
        border-radius: 4px;
        display: inline-block;
        flex-shrink: 0;
    }
</style>
""", unsafe_allow_html=True)

GRUPOS = [
    "Abejas (0-1 años)",
    "Caballitos (1-2 años)",
    "Delfines (2-3 años)",
    "Pollitos (3-5 años)"
]
CAPACIDAD_MAX = 8
MESES_ES = {
    1: "Ene", 2: "Feb", 3: "Mar", 4: "Abr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dic"
}
MESES_LARGO = {
    1: "enero", 2: "febrero", 3: "marzo", 4: "abril", 5: "mayo", 6: "junio",
    7: "julio", 8: "agosto", 9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre"
}
COLUMNAS_BASE = ["ID", "Nombre", "Fecha_Nacimiento", "Fecha_Ingreso", "Fecha_Termino", "Estado", "Notas"]

# --- FUNCIONES DE UTILIDAD ---
def fmt_fecha(d):
    return f"{d.day} de {MESES_LARGO[d.month]} de {d.year}"

def sumar_5_anos(d):
    if pd.isna(d):
        return date.today()
    try:
        return d.replace(year=d.year + 5)
    except ValueError:
        return d.replace(year=d.year + 5, day=28)

def crear_datos_demo():
    hoy = date.today()
    alumnos_raw = [
        # --- ABEJAS (0-1 años): 5 activos hoy + 2 ingresos futuros ---
        ("Mateo Rojas", 95, -30, None, "Activo", "Lactancia materna"),
        ("Sofía Silva", 160, -60, None, "Activo", ""),
        ("Lucas Pérez", 230, -90, None, "Activo", "Alergia leve a la proteína de leche"),
        ("Elena Morales", 310, -120, None, "Activo", "Pasa a Caballitos en ~2 meses"),
        ("Noah Herrera", 340, -140, None, "Activo", "Pasa a Caballitos el próximo mes"),
        ("Emilia Fuentes", 110, 60, None, "Activo", "Ingreso futuro confirmado"),
        ("Gael Navarro", 70, 120, None, "Activo", "Ingreso futuro reservado"),

        # --- CABALLITOS (1-2 años): 8 activos hoy (LLENO) ---
        ("Emma Díaz", 390, -180, None, "Activo", "Alergia a frutos secos"),
        ("Benjamín Soto", 430, -200, None, "Activo", ""),
        ("Isabella Vera", 470, -210, None, "Activo", ""),
        ("Tomás Muñoz", 510, -240, None, "Activo", ""),
        ("Valentina Cruz", 550, -260, None, "Activo", ""),
        ("Liam Castillo", 600, -300, None, "Activo", ""),
        ("Mía Contreras", 640, -320, None, "Activo", ""),
        ("Bruno Paredes", 695, -350, None, "Activo", "Pasa a Delfines pronto"),

        # --- DELFINES (2-3 años): 6 activos hoy ---
        ("Martín Lagos", 760, -400, None, "Activo", ""),
        ("Antonia Castro", 820, -420, None, "Activo", ""),
        ("Joaquín Reyes", 880, -450, None, "Activo", "Retiro anticipado por cambio de ciudad"),
        ("Amparo Vidal", 930, -480, None, "Activo", ""),
        ("Santiago Ortiz", 990, -500, None, "Activo", ""),
        ("Renata Campos", 1040, -520, None, "Activo", "Pasa a Pollitos en ~2 meses"),

        # --- POLLITOS (3-5 años): 6 activos hoy ---
        ("Catalina Mora", 1180, -600, None, "Activo", ""),
        ("Vicente Tapia", 1320, -650, None, "Activo", ""),
        ("Julieta Bravo", 1490, -700, None, "Activo", ""),
        ("Agustín Leiva", 1620, -750, None, "Activo", "Egresa en ~7 meses"),
        ("Florencia Peña", 1710, -800, None, "Activo", "Egresa en ~4 meses"),
        ("Diego Araya", 1760, -820, None, "Activo", "Egresa en ~2 meses"),
    ]

    filas = []
    for idx, (nom, dias_vida, offset_ing, retiro_en_dias, est, nota) in enumerate(alumnos_raw, start=1):
        f_nac = hoy - timedelta(days=dias_vida)
        f_ing = hoy + timedelta(days=offset_ing)
        if nom == "Joaquín Reyes":
            f_term = hoy + timedelta(days=90)
        elif retiro_en_dias is not None:
            f_term = hoy + timedelta(days=retiro_en_dias)
        else:
            f_term = sumar_5_anos(f_nac)

        filas.append({
            "ID": idx,
            "Nombre": nom,
            "Fecha_Nacimiento": f_nac,
            "Fecha_Ingreso": f_ing,
            "Fecha_Termino": f_term,
            "Estado": est,
            "Notas": nota
        })
    return pd.DataFrame(filas)

def normalizar_dataframe(df):
    df = df.copy()
    if "Nombre" not in df.columns or "Fecha_Nacimiento" not in df.columns:
        raise ValueError("El archivo debe tener al menos las columnas 'Nombre' y 'Fecha_Nacimiento'.")

    df["Nombre"] = df["Nombre"].astype(str).str.strip()
    df = df[df["Nombre"] != ""]
    df["Fecha_Nacimiento"] = pd.to_datetime(df["Fecha_Nacimiento"], errors="coerce").dt.date
    df = df.dropna(subset=["Fecha_Nacimiento"])

    if "Fecha_Ingreso" not in df.columns:
        df["Fecha_Ingreso"] = date.today()
    else:
        df["Fecha_Ingreso"] = pd.to_datetime(df["Fecha_Ingreso"], errors="coerce").dt.date
        df["Fecha_Ingreso"] = df["Fecha_Ingreso"].fillna(date.today())

    if "Fecha_Termino" not in df.columns:
        df["Fecha_Termino"] = df["Fecha_Nacimiento"].apply(sumar_5_anos)
    else:
        df["Fecha_Termino"] = pd.to_datetime(df["Fecha_Termino"], errors="coerce").dt.date
        faltantes = df["Fecha_Termino"].isna()
        df.loc[faltantes, "Fecha_Termino"] = df.loc[faltantes, "Fecha_Nacimiento"].apply(sumar_5_anos)

    if "Estado" not in df.columns:
        df["Estado"] = "Activo"
    else:
        df["Estado"] = df["Estado"].fillna("Activo").astype(str).str.strip()
        df["Estado"] = df["Estado"].apply(lambda x: x if x in ["Activo", "Inactivo"] else "Activo")

    if "Notas" not in df.columns:
        df["Notas"] = ""
    else:
        df["Notas"] = df["Notas"].fillna("").astype(str)

    df["ID"] = range(1, len(df) + 1)
    return df[COLUMNAS_BASE].reset_index(drop=True)

def calcular_edad_meses(fecha_nac, fecha_eval):
    meses = (fecha_eval.year - fecha_nac.year) * 12 + (fecha_eval.month - fecha_nac.month)
    if fecha_eval.day < fecha_nac.day:
        meses -= 1
    return meses

def grupo_por_edad(fecha_nac, fecha_eval):
    meses = calcular_edad_meses(fecha_nac, fecha_eval)
    if meses < 0:
        return "Aún no nace"
    elif 0 <= meses < 12:
        return GRUPOS[0]
    elif 12 <= meses < 24:
        return GRUPOS[1]
    elif 24 <= meses < 36:
        return GRUPOS[2]
    elif 36 <= meses < 72:
        return GRUPOS[3]
    else:
        return "Egresado / Retirado"

def evaluar_grupo(row, fecha_eval):
    if row["Estado"] != "Activo":
        return "Inactivo"
    if row["Fecha_Ingreso"] > fecha_eval:
        return "Ingreso futuro"
    if row["Fecha_Termino"] < fecha_eval:
        return "Egresado / Retirado"
    return grupo_por_edad(row["Fecha_Nacimiento"], fecha_eval)

def clasificar_ocupacion(ocupados):
    if ocupados > CAPACIDAD_MAX:
        return 4, "Crítico (sobrecupo)", "#E74C3C"
    elif ocupados == CAPACIDAD_MAX:
        return 3, "Óptimo (lleno)", "#27AE60"
    elif ocupados >= 6:
        return 2, "Pocos cupos libres", "#D4AC0D"
    elif ocupados >= 4:
        return 1, "Intermedio", "#E67E22"
    else:
        return 0, "Crítico (muy vacío)", "#E74C3C"

def exportar_a_excel_bytes(df):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Base_Alumnos")
    return output.getvalue()

def evaluar_solicitud_rango(df, f_nac, f_ing, f_term):
    """Evalúa día a día la disponibilidad para un postulante entre f_ing y f_term."""
    activos = [
        (r["Fecha_Nacimiento"], r["Fecha_Ingreso"], r["Fecha_Termino"])
        for _, r in df.iterrows()
        if r["Estado"] == "Activo"
    ]

    total_dias = (f_term - f_ing).days + 1
    dias_info = []

    for i in range(total_dias):
        d = f_ing + timedelta(days=i)
        grp_cand = grupo_por_edad(f_nac, d)
        if grp_cand not in GRUPOS:
            dias_info.append((d, grp_cand, 0, False))
            continue

        ocupados = 0
        for a_nac, a_ing, a_term in activos:
            if a_ing <= d <= a_term:
                if grupo_por_edad(a_nac, d) == grp_cand:
                    ocupados += 1

        disponible = ocupados < CAPACIDAD_MAX
        dias_info.append((d, grp_cand, ocupados, disponible))

    # Agrupar bloques de recorrido por sala
    recorrido = []
    for d, grp, occ, disp in dias_info:
        if not recorrido or recorrido[-1]["Grupo"] != grp:
            recorrido.append({"Grupo": grp, "Desde": d, "Hasta": d, "Max_Con_Postulante": occ + 1})
        else:
            recorrido[-1]["Hasta"] = d
            if occ + 1 > recorrido[-1]["Max_Con_Postulante"]:
                recorrido[-1]["Max_Con_Postulante"] = occ + 1

    # Agrupar bloques de conflicto (sin cupo)
    conflictos = []
    for d, grp, occ, disp in dias_info:
        if not disp:
            if not conflictos or conflictos[-1]["Grupo"] != grp or (d - conflictos[-1]["Hasta"]).days > 1:
                conflictos.append({"Grupo": grp, "Desde": d, "Hasta": d, "Max_Ocupados": occ})
            else:
                conflictos[-1]["Hasta"] = d
                if occ > conflictos[-1]["Max_Ocupados"]:
                    conflictos[-1]["Max_Ocupados"] = occ

    # Agrupar ventanas disponibles dentro del rango
    ventanas_disp = []
    for d, grp, occ, disp in dias_info:
        if disp:
            if not ventanas_disp or (d - ventanas_disp[-1]["Hasta"]).days > 1:
                ventanas_disp.append({"Desde": d, "Hasta": d, "Dias": 1})
            else:
                ventanas_disp[-1]["Hasta"] = d
                ventanas_disp[-1]["Dias"] += 1

    return recorrido, conflictos, ventanas_disp

# --- INICIALIZACIÓN DE DATOS DEMO EN MEMORIA ---
if "df_demo" not in st.session_state:
    st.session_state.df_demo = crear_datos_demo()

df = st.session_state.df_demo

# --- ENCABEZADO ---
col_tit, col_kpi, col_reset = st.columns([2.5, 2.3, 0.9], vertical_alignment="center")
with col_tit:
    st.title("🧸 Mi Palacio Day Care")
    st.caption("MODO DEMO — Datos simulados precargados para pruebas interactivas")

with col_kpi:
    hoy = date.today()
    grupos_hoy = df.apply(lambda r: evaluar_grupo(r, hoy), axis=1) if not df.empty else pd.Series(dtype=str)
    activos_hoy = grupos_hoy.isin(GRUPOS).sum() if not df.empty else 0
    cap_total = CAPACIDAD_MAX * len(GRUPOS)
    occ_hoy = (activos_hoy / cap_total * 100) if cap_total > 0 else 0
    k1, k2, k3 = st.columns(3)
    k1.metric("Activos hoy", f"{activos_hoy}/{cap_total}")
    k2.metric("Cupos hoy", f"{cap_total - activos_hoy}")
    k3.metric("Ocupación", f"{occ_hoy:.0f}%")

with col_reset:
    if st.button("🔄 Reiniciar Demo", use_container_width=True):
        st.session_state.df_demo = crear_datos_demo()
        st.rerun()

# --- PESTAÑAS ---
tab_eval, tab_timeline, tab_diario, tab_alumnos, tab_datos = st.tabs([
    "🔎 Evaluar Solicitud",
    "📅 Línea de Tiempo de Cupos",
    "🏫 Detalle por Fecha",
    "👥 Gestionar Alumnos",
    "📂 Cargar / Exportar Base"
])

# ==============================================================================
# PESTAÑA 1: EVALUAR SOLICITUD (VEREDICTO SÍ / NO + ALTERNATIVAS)
# ==============================================================================
with tab_eval:
    st.subheader("Simulador rápido de admisión")
    st.caption("Ingresa los datos del postulante para saber de inmediato si puedes aceptar la solicitud o qué fechas alternativas ofrecer.")

    c1, c2, c3, c4 = st.columns([1.2, 1.2, 1.2, 1.2])
    with c1:
        ev_fnac = st.date_input("Fecha de nacimiento del niño:", value=date.today() - timedelta(days=450), min_value=date(2018, 1, 1), key="ev_fnac")
    with c2:
        ev_fing = st.date_input("Fecha de ingreso solicitada:", value=date.today() + timedelta(days=15), key="ev_fing")
    with c3:
        ev_auto5 = st.checkbox("Hasta cumplir 5 años", value=False, key="ev_auto5")
        ev_fterm_default = sumar_5_anos(ev_fnac) if ev_auto5 else (date.today() + timedelta(days=270))
        ev_fterm = st.date_input("Fecha de término:", value=ev_fterm_default, disabled=ev_auto5, key="ev_fterm")
        if ev_auto5:
            ev_fterm = sumar_5_anos(ev_fnac)
    with c4:
        st.write("")
        st.write("")
        st.info(f"Edad al ingresar:\n**{calcular_edad_meses(ev_fnac, ev_fing)} meses** ({grupo_por_edad(ev_fnac, ev_fing)})")

    if ev_fterm < ev_fing:
        st.error("La fecha de término debe ser igual o posterior a la fecha de ingreso.")
    else:
        recorrido, conflictos, ventanas_disp = evaluar_solicitud_rango(df, ev_fnac, ev_fing, ev_fterm)

        st.divider()

        if not conflictos:
            # --- VEREDICTO: SÍ ---
            st.success(f"### 🟢 SÍ, SE PUEDE ACEPTAR LA SOLICITUD\nHay cupo disponible de forma continua desde el **{fmt_fecha(ev_fing)}** hasta el **{fmt_fecha(ev_fterm)}** sin generar sobrecupo en ninguna sala.")

            st.markdown("**Recorrido proyectado del alumno por curso:**")
            df_rec = pd.DataFrame([
                {
                    "Curso": r["Grupo"],
                    "Desde": r["Desde"].strftime("%d/%m/%Y"),
                    "Hasta": r["Hasta"].strftime("%d/%m/%Y"),
                    "Ocupación máxima (con este niño)": f"{r['Max_Con_Postulante']}/{CAPACIDAD_MAX}"
                }
                for r in recorrido
            ])
            st.dataframe(df_rec, hide_index=True, use_container_width=True)

            with st.expander("➕ Matricular a este alumno directamente con estas fechas"):
                with st.form("form_matricula_rapida", clear_on_submit=True):
                    r_nom = st.text_input("Nombre completo del alumno *")
                    r_notas = st.text_input("Notas (opcional)")
                    if st.form_submit_button("Confirmar matrícula", type="primary"):
                        if not r_nom.strip():
                            st.error("Ingresa el nombre del alumno.")
                        else:
                            nuevo_id = int(df["ID"].max()) + 1 if not df.empty else 1
                            nuevo_reg = pd.DataFrame([{
                                "ID": nuevo_id, "Nombre": r_nom.strip(),
                                "Fecha_Nacimiento": ev_fnac, "Fecha_Ingreso": ev_fing,
                                "Fecha_Termino": ev_fterm, "Estado": "Activo", "Notas": r_notas.strip()
                            }])
                            st.session_state.df_demo = pd.concat([df, nuevo_reg], ignore_index=True)
                            st.success(f"✅ {r_nom.strip()} matriculado correctamente.")
                            st.rerun()
        else:
            # --- VEREDICTO: NO + ALTERNATIVAS ---
            st.error(f"### 🔴 NO HAY CUPO PARA EL RANGO COMPLETO\nLa solicitud del **{fmt_fecha(ev_fing)}** al **{fmt_fecha(ev_fterm)}** genera sobrecupo o fuera de rango en los siguientes períodos:")

            df_conf = pd.DataFrame([
                {
                    "Curso con tope": c["Grupo"],
                    "Desde": c["Desde"].strftime("%d/%m/%Y"),
                    "Hasta": c["Hasta"].strftime("%d/%m/%Y"),
                    "Días de conflicto": (c["Hasta"] - c["Desde"]).days + 1,
                    "Situación": "Fuera de edad" if c["Grupo"] not in GRUPOS else f"Sala llena ({c['Max_Ocupados']}/{CAPACIDAD_MAX})"
                }
                for c in conflictos
            ])
            st.dataframe(df_conf, hide_index=True, use_container_width=True)

            st.subheader("💡 Alternativas de disponibilidad encontradas")
            ventanas_utiles = [v for v in ventanas_disp if v["Dias"] >= 15]

            if ventanas_utiles:
                mejor = max(ventanas_utiles, key=lambda x: x["Dias"])
                st.warning(
                    f"**Opción recomendada:** No hay cupo para el rango completo solicitado, pero **sí hay disponibilidad continua desde el {fmt_fecha(mejor['Desde'])} hasta el {fmt_fecha(mejor['Hasta'])}** ({mejor['Dias']} días)."
                )

                if len(ventanas_utiles) > 1:
                    with st.expander("Ver todas las ventanas disponibles dentro del rango"):
                        df_vent = pd.DataFrame([
                            {
                                "Disponible desde": v["Desde"].strftime("%d/%m/%Y"),
                                "Hasta": v["Hasta"].strftime("%d/%m/%Y"),
                                "Duración (días)": v["Dias"]
                            }
                            for v in ventanas_utiles
                        ])
                        st.dataframe(df_vent, hide_index=True, use_container_width=True)

                mensaje_familia = (
                    f"Hola, gracias por escribirnos a Mi Palacio Day Care. "
                    f"Revisamos nuestra disponibilidad para el período solicitado (del {fmt_fecha(ev_fing)} al {fmt_fecha(ev_fterm)}) "
                    f"y lamentablemente no contamos con cupo para el rango completo debido a que la sala correspondiente se encuentra llena al inicio.\n\n"
                    f"Sin embargo, sí tenemos disponibilidad continua para recibirlos desde el {fmt_fecha(mejor['Desde'])} hasta el {fmt_fecha(mejor['Hasta'])}. "
                    f"Avísennos si les acomoda esta alternativa para reservar el cupo o si prefieren quedar en lista de espera."
                )
            else:
                st.info("No se encontraron ventanas continuas de al menos 15 días dentro del rango solicitado. Prueba extendiendo la fecha de término o consultando la pestaña **Línea de Tiempo de Cupos**.")
                mensaje_familia = (
                    f"Hola, gracias por escribirnos a Mi Palacio Day Care. "
                    f"Revisamos nuestra disponibilidad para el período del {fmt_fecha(ev_fing)} al {fmt_fecha(ev_fterm)} "
                    f"y por el momento la sala correspondiente a su edad se encuentra completa. "
                    f"Si desean, podemos anotarlos en nuestra lista de espera para avisarles apenas se libere un cupo."
                )

            st.markdown("**Mensaje sugerido para responder a la familia (listo para copiar):**")
            st.code(mensaje_familia, language=None)

# ==============================================================================
# PESTAÑA 2: LÍNEA DE TIEMPO VISUAL
# ==============================================================================
with tab_timeline:
    c_ctrl1, c_ctrl2, c_ctrl3 = st.columns([1.2, 1.2, 2])
    with c_ctrl1:
        fecha_inicio = st.date_input("Iniciar proyección desde:", value=date(date.today().year, date.today().month, 1))
    with c_ctrl2:
        horizonte = st.slider("Meses a proyectar:", min_value=6, max_value=24, value=12, step=1)
    with c_ctrl3:
        mostrar_texto = st.radio(
            "Texto dentro de cada celda:",
            ["Cupos libres (ej: 2 libres)", "Ocupación (ej: 6/8)"],
            horizontal=True
        )

    st.markdown("""
    <div class="legend-box">
        <strong>Código de colores:</strong>
        <div class="legend-item"><span class="legend-dot" style="background:#27AE60;"></span> Óptimo / Lleno (8/8)</div>
        <div class="legend-item"><span class="legend-dot" style="background:#D4AC0D;"></span> Pocos cupos libres (1-2 libres)</div>
        <div class="legend-item"><span class="legend-dot" style="background:#E67E22;"></span> Intermedio (3-4 libres)</div>
        <div class="legend-item"><span class="legend-dot" style="background:#E74C3C;"></span> Crítico (5-8 libres o sobrecupo)</div>
    </div>
    """, unsafe_allow_html=True)

    fechas_meses, etiquetas_meses = [], []
    for i in range(horizonte):
        m = (fecha_inicio.month + i - 1) % 12 + 1
        a = fecha_inicio.year + (fecha_inicio.month + i - 1) // 12
        fechas_meses.append(date(a, m, 1))
        etiquetas_meses.append(f"{MESES_ES[m]} {str(a)[2:]}")

    z_matrix, text_matrix, hover_matrix, registros_resumen = [], [], [], []

    for grupo in GRUPOS:
        fila_z, fila_txt, fila_hover = [], [], []
        for f_eval, etiq in zip(fechas_meses, etiquetas_meses):
            grupos_mes = df.apply(lambda r: evaluar_grupo(r, f_eval), axis=1)
            ninos = df[grupos_mes == grupo]
            ocupados = len(ninos)
            libres = CAPACIDAD_MAX - ocupados
            cod, estado_txt, _ = clasificar_ocupacion(ocupados)

            fila_z.append(cod)
            if mostrar_texto.startswith("Cupos"):
                if libres == 0:
                    celda = "LLENO"
                elif libres < 0:
                    celda = f"+{abs(libres)} EXCESO"
                else:
                    celda = f"{libres} libre" if libres == 1 else f"{libres} libres"
            else:
                celda = f"{ocupados}/{CAPACIDAD_MAX}"
            fila_txt.append(celda)

            lista_nombres = "<br>• ".join(ninos["Nombre"].tolist()) if ocupados > 0 else "Sin alumnos"
            fila_hover.append(
                f"<b>{grupo} — {etiq}</b><br>"
                f"Estado: {estado_txt}<br>"
                f"Ocupación: {ocupados}/{CAPACIDAD_MAX} | Cupos libres: {max(libres, 0)}<br><br>"
                f"<b>Alumnos:</b><br>• {lista_nombres}"
            )
            registros_resumen.append({
                "Mes": etiq, "Grupo": grupo, "Ninos_Activos": ocupados, "Cupos_Libres": max(libres, 0)
            })

        z_matrix.append(fila_z)
        text_matrix.append(fila_txt)
        hover_matrix.append(fila_hover)

    colorscale = [
        [0.0, "#E74C3C"], [0.2, "#E74C3C"],
        [0.2, "#E67E22"], [0.4, "#E67E22"],
        [0.4, "#D4AC0D"], [0.6, "#D4AC0D"],
        [0.6, "#27AE60"], [0.8, "#27AE60"],
        [0.8, "#E74C3C"], [1.0, "#E74C3C"],
    ]

    fig = go.Figure(data=go.Heatmap(
        z=z_matrix, x=etiquetas_meses, y=GRUPOS,
        text=text_matrix, texttemplate="<b>%{text}</b>",
        textfont={"size": 12, "color": "white"},
        hovertext=hover_matrix, hoverinfo="text",
        colorscale=colorscale, zmin=-0.5, zmax=4.5,
        showscale=False, xgap=4, ygap=6
    ))
    fig.update_layout(
        height=360,
        margin=dict(l=10, r=10, t=25, b=10),
        yaxis=dict(autorange="reversed", tickfont=dict(size=13)),
        xaxis=dict(side="top", tickfont=dict(size=12)),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)"
    )
    st.plotly_chart(fig, use_container_width=True, theme="streamlit")

    df_resumen = pd.DataFrame(registros_resumen)
    col_a, col_b = st.columns(2)
    with col_a:
        criticos = df_resumen[df_resumen["Ninos_Activos"] <= 3]
        if not criticos.empty:
            st.warning(f"⚠️ Hay **{len(criticos)}** bloques curso-mes en estado **crítico (muy vacío)**.")
            with st.expander("Ver meses críticos (5 o más cupos libres)"):
                st.dataframe(criticos, hide_index=True, use_container_width=True)
        else:
            st.success("✅ Sin meses críticos en este horizonte.")
    with col_b:
        sobrecupos = df_resumen[df_resumen["Ninos_Activos"] > CAPACIDAD_MAX]
        if not sobrecupos.empty:
            st.error(f"🚨 Hay **{len(sobrecupos)}** bloques curso-mes con **sobrecupo (>8 niños)**.")
            with st.expander("Ver meses con sobrecupo"):
                st.dataframe(sobrecupos[["Mes", "Grupo", "Ninos_Activos"]], hide_index=True, use_container_width=True)
        else:
            st.info("👍 Sin sobrecupos proyectados.")

# ==============================================================================
# PESTAÑA 3: DETALLE POR FECHA
# ==============================================================================
with tab_diario:
    col_f, _ = st.columns([1.2, 3])
    with col_f:
        fecha_sim = st.date_input("Selecciona una fecha específica:", value=date.today(), key="fecha_diario")

    df_sim = df.copy()
    df_sim["Grupo_Proyectado"] = df_sim.apply(lambda r: evaluar_grupo(r, fecha_sim), axis=1)
    df_sim["Edad_Meses"] = df_sim["Fecha_Nacimiento"].apply(lambda d: calcular_edad_meses(d, fecha_sim))

    cols = st.columns(4)
    for i, grupo in enumerate(GRUPOS):
        sub = df_sim[df_sim["Grupo_Proyectado"] == grupo]
        ocupados = len(sub)
        libres = CAPACIDAD_MAX - ocupados
        _, estado_txt, color_hex = clasificar_ocupacion(ocupados)

        with cols[i]:
            st.markdown(f"""
            <div class="metric-card" style="border-top: 4px solid {color_hex};">
                <div style="font-weight:700; font-size:1rem; margin-bottom:6px;">{grupo}</div>
                <div style="font-size:1.8rem; font-weight:800;">{ocupados} / {CAPACIDAD_MAX}</div>
                <div style="margin: 6px 0 8px 0;">
                    <span class="badge" style="background-color:{color_hex};">{estado_txt}</span>
                </div>
                <div style="font-size:0.88rem; opacity:0.85;">
                    {"Sin cupos disponibles" if libres <= 0 else f"<b>{libres}</b> cupo(s) libre(s)"}
                </div>
            </div>
            """, unsafe_allow_html=True)
            st.progress(min(ocupados / CAPACIDAD_MAX, 1.0))

            with st.expander(f"Ver alumnos ({ocupados})"):
                if ocupados > 0:
                    vista = sub[["Nombre", "Edad_Meses", "Notas"]].copy()
                    vista["Edad"] = vista["Edad_Meses"].apply(lambda m: f"{m // 12}a {m % 12}m")
                    st.dataframe(vista[["Nombre", "Edad", "Notas"]], hide_index=True, use_container_width=True)
                else:
                    st.caption("Sala vacía en esta fecha.")

# ==============================================================================
# PESTAÑA 4: GESTIONAR ALUMNOS
# ==============================================================================
with tab_alumnos:
    col_add, col_edit = st.columns([1, 1.2], gap="large")

    with col_add:
        st.subheader("➕ Matricular nuevo alumno")
        with st.form("form_nuevo", clear_on_submit=True):
            n_nombre = st.text_input("Nombre completo *")
            c1, c2 = st.columns(2)
            with c1:
                n_fnac = st.date_input("Fecha de nacimiento *", value=date(2025, 6, 1), min_value=date(2018, 1, 1))
            with c2:
                n_fing = st.date_input("Fecha de ingreso *", value=date.today())
            auto_5 = st.checkbox("Asignar término automático al cumplir 5 años", value=True)
            n_fterm_manual = st.date_input("Fecha de término manual", value=sumar_5_anos(date(2025, 6, 1)))
            n_notas = st.text_area("Notas", height=70)

            if st.form_submit_button("Guardar matrícula", type="primary", use_container_width=True):
                if not n_nombre.strip():
                    st.error("El nombre es obligatorio.")
                else:
                    nuevo_id = int(df["ID"].max()) + 1 if not df.empty else 1
                    nuevo_reg = pd.DataFrame([{
                        "ID": nuevo_id, "Nombre": n_nombre.strip(),
                        "Fecha_Nacimiento": n_fnac, "Fecha_Ingreso": n_fing,
                        "Fecha_Termino": sumar_5_anos(n_fnac) if auto_5 else n_fterm_manual,
                        "Estado": "Activo", "Notas": n_notas.strip()
                    }])
                    st.session_state.df_demo = pd.concat([df, nuevo_reg], ignore_index=True)
                    st.rerun()

    with col_edit:
        st.subheader("✏️ Editar o eliminar alumno")
        if not df.empty:
            opciones = df.apply(lambda r: f"{r['ID']} - {r['Nombre']} ({r['Estado']})", axis=1).tolist()
            seleccion = st.selectbox("Buscar alumno:", opciones)
            id_sel = int(seleccion.split(" - ")[0])
            fila = df[df["ID"] == id_sel].iloc[0]

            with st.form("form_editar"):
                e_nombre = st.text_input("Nombre completo", value=fila["Nombre"])
                ec1, ec2, ec3 = st.columns(3)
                with ec1:
                    e_fnac = st.date_input("Nacimiento", value=fila["Fecha_Nacimiento"], min_value=date(2018, 1, 1))
                with ec2:
                    e_fing = st.date_input("Ingreso", value=fila["Fecha_Ingreso"])
                with ec3:
                    e_fterm = st.date_input("Término", value=fila["Fecha_Termino"])
                e_estado = st.selectbox("Estado", ["Activo", "Inactivo"], index=0 if fila["Estado"] == "Activo" else 1)
                e_notas = st.text_area("Notas", value=fila["Notas"], height=70)

                b1, b2 = st.columns(2)
                with b1:
                    guardar_btn = st.form_submit_button("💾 Guardar cambios", type="primary", use_container_width=True)
                with b2:
                    eliminar_btn = st.form_submit_button("🗑️ Eliminar", use_container_width=True)

            if guardar_btn:
                st.session_state.df_demo.loc[df["ID"] == id_sel, ["Nombre", "Fecha_Nacimiento", "Fecha_Ingreso", "Fecha_Termino", "Estado", "Notas"]] = [
                    e_nombre.strip(), e_fnac, e_fing, e_fterm, e_estado, e_notas.strip()
                ]
                st.rerun()
            if eliminar_btn:
                st.session_state.df_demo = df[df["ID"] != id_sel].reset_index(drop=True)
                st.rerun()

    st.divider()
    st.subheader("📋 Base actual")
    st.dataframe(df, use_container_width=True, hide_index=True)

# ==============================================================================
# PESTAÑA 5: CARGAR / EXPORTAR BASE
# ==============================================================================
with tab_datos:
    col_up, col_down = st.columns([1.3, 1], gap="large")
    with col_up:
        st.subheader("Probar carga de Excel o CSV")
        archivo_subido = st.file_uploader("Sube un archivo .xlsx o .csv:", type=["xlsx", "xls", "csv"])
        modo = st.radio("Acción:", ["Reemplazar base", "Sumar a la base actual"], horizontal=True)
        if archivo_subido is not None:
            try:
                df_nuevo = pd.read_csv(archivo_subido) if archivo_subido.name.endswith(".csv") else pd.read_excel(archivo_subido)
                df_val = normalizar_dataframe(df_nuevo)
                st.success(f"Leídos {len(df_val)} alumnos correctamente.")
                st.dataframe(df_val.head(6), use_container_width=True, hide_index=True)
                if st.button("🚀 Aplicar en la demo", type="primary"):
                    if modo.startswith("Reemplazar"):
                        st.session_state.df_demo = df_val
                    else:
                        comb = pd.concat([df, df_val], ignore_index=True)
                        comb["ID"] = range(1, len(comb) + 1)
                        st.session_state.df_demo = comb
                    st.rerun()
            except Exception as e:
                st.error(f"Error al leer archivo: {e}")

    with col_down:
        st.subheader("Descargar esta base de prueba")
        st.download_button(
            "📥 Descargar base demo (Excel .xlsx)",
            data=exportar_a_excel_bytes(df),
            file_name="demo_mi_palacio.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
        st.download_button(
            "📥 Descargar base demo (CSV)",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name="demo_mi_palacio.csv",
            mime="text/csv",
            use_container_width=True
        )