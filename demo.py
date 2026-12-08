import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import date, datetime, timedelta
import io
import re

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

# --- CONSTANTES Y CONFIGURACIÓN ---
DEFAULT_SHEET_URL = "https://docs.google.com/spreadsheets/d/1eYvb_o49vtgWnKQkC9sXxKqVsr1XumxI9q_JcOVYmZU/edit?resourcekey=&gid=1437495001#gid=1437495001"
CAPACIDAD_MAX = 8
GROUP_KEYS = ["G1", "G2", "G3", "G4"]
COLUMNAS_BASE = ["ID", "Nombre", "Fecha_Nacimiento", "Fecha_Ingreso", "Fecha_Termino", "Estado", "Notas"]
REQ_STATES = ["Abierta", "En revisión", "Lista de espera", "Aceptada", "Cerrada"]

REQ_STATE_LABELS = {
    "ES": {
        "Abierta": "🟡 Abierta",
        "En revisión": "🔵 En revisión",
        "Lista de espera": "🟠 Lista de espera",
        "Aceptada": "🟢 Aceptada",
        "Cerrada": "⚪ Cerrada",
    },
    "EN": {
        "Abierta": "🟡 Open",
        "En revisión": "🔵 In review",
        "Lista de espera": "🟠 Waitlist",
        "Aceptada": "🟢 Accepted",
        "Cerrada": "⚪ Closed",
    }
}

GROUP_LABELS = {
    "ES": {
        "G1": "Abejas (0-1 años)",
        "G2": "Caballitos (1-2 años)",
        "G3": "Delfines (2-3 años)",
        "G4": "Pollitos (3-5 años)",
    },
    "EN": {
        "G1": "Abejas (0-1 yrs)",
        "G2": "Caballitos (1-2 yrs)",
        "G3": "Delfines (2-3 yrs)",
        "G4": "Pollitos (3-5 yrs)",
    }
}

MESES_CORTO = {
    "ES": {1: "Ene", 2: "Feb", 3: "Mar", 4: "Abr", 5: "May", 6: "Jun",
           7: "Jul", 8: "Ago", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dic"},
    "EN": {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
           7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"}
}

MESES_LARGO = {
    "ES": {1: "enero", 2: "febrero", 3: "marzo", 4: "abril", 5: "mayo", 6: "junio",
           7: "julio", 8: "agosto", 9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre"},
    "EN": {1: "January", 2: "February", 3: "March", 4: "April", 5: "May", 6: "June",
           7: "July", 8: "August", 9: "September", 10: "October", 11: "November", 12: "December"}
}

T = {
    "ES": {
        "subtitle": "MODO DEMO — Datos simulados + Bandeja conectada a Google Sheets",
        "m_active": "Activos hoy",
        "m_spots": "Cupos hoy",
        "m_occ": "Ocupación",
        "m_early": "Retiro anticipado",
        "early_good": "Óptimo (≤5%)",
        "early_mid": "Regular (6-15%)",
        "early_high": "Alto (>15%)",
        "early_exp_title": "📉 Ver detalle de retiros anticipados ({n} de {tot} activos — {pct:.1f}%)",
        "early_none": "No hay alumnos activos con fecha de término anticipada.",
        "col_early_end": "Fecha término registrada",
        "col_nat_grad": "Egreso natural (5 años)",
        "reset_btn": "🔄 Reiniciar Demo",
        "tabs": [
            "📥 Manejo de Solicitudes",
            "🔎 Evaluar Solicitud",
            "📅 Línea de Tiempo de Cupos",
            "🏫 Detalle por Fecha",
            "👥 Gestionar Alumnos",
            "📂 Cargar / Exportar Base"
        ],
        # --- Bandeja de Solicitudes ---
        "req_title": "Bandeja de solicitudes (Google Forms)",
        "req_refresh": "🔄 Actualizar desde Google Sheets",
        "req_config": "⚙️ Configurar enlace y columnas del Google Form",
        "req_sheet_url": "Enlace del Google Sheet de respuestas:",
        "req_load_err": "No se pudo leer el Google Sheet automáticamente. Verifica que esté compartido como **'Cualquier persona con el enlace (Lector)'**. Mientras tanto, se muestran solicitudes de prueba para que puedas probar el flujo.",
        "req_loaded_ok": "Conectado a Google Sheets ({n} solicitudes encontradas).",
        "req_filter_label": "Filtrar por estado:",
        "req_filter_opts": ["Todas", "Abiertas (pendientes)", "Lista de espera", "Aceptadas", "Cerradas"],
        "req_m_total": "Total solicitudes",
        "req_m_open": "Abiertas",
        "req_m_wait": "Lista de espera",
        "req_m_avg_time": "Espera promedio (abiertas)",
        "req_click_hint": "👆 Haz clic en una fila de la tabla para ver el detalle completo, evaluar choques de cupo y generar la respuesta.",
        "req_col_id": "#",
        "req_col_arrived": "Fecha de llegada",
        "req_col_child": "Postulante",
        "req_col_start": "Ingreso solicitado",
        "req_col_resp_time": "Tiempo respuesta / espera",
        "req_col_status": "Estado",
        "req_detail_title": "Detalle de la solicitud seleccionada",
        "req_change_status": "Cambiar estado:",
        "req_save_status": "💾 Actualizar estado",
        "req_status_saved": "Estado actualizado.",
        "req_enroll_btn": "➕ Aceptar y matricular alumno",
        "req_missing_dates": "No se detectaron fechas válidas de nacimiento o ingreso en esta fila. Ajústalas abajo para simular disponibilidad:",
        "req_raw_data": "Ver todas las respuestas originales del formulario",
        "req_note_session": "Nota: En modo lectura por link (Opción 1), los cambios de estado se guardan durante tu sesión actual.",
        # --- Evaluador ---
        "ev_title": "Simulador rápido de admisión",
        "ev_caption": "Ingresa los datos del postulante para saber de inmediato si puedes aceptar la solicitud o qué fechas alternativas ofrecer.",
        "ev_dob": "Fecha de nacimiento del niño:",
        "ev_start": "Fecha de ingreso solicitada:",
        "ev_auto5": "Hasta cumplir 5 años",
        "ev_end": "Fecha de término:",
        "ev_age_label": "Edad al ingresar:",
        "months": "meses",
        "ev_date_err": "La fecha de término debe ser igual o posterior a la fecha de ingreso.",
        "ev_yes_title": "🟢 SÍ, SE PUEDE ACEPTAR LA SOLICITUD",
        "ev_yes_body": "Hay cupo disponible de forma continua desde el **{start}** hasta el **{end}** sin generar sobrecupo en ninguna sala.",
        "ev_path_title": "**Recorrido proyectado del alumno por curso:**",
        "col_course": "Curso",
        "col_from": "Desde",
        "col_to": "Hasta",
        "col_max_occ": "Ocupación máxima (con este niño)",
        "ev_quick_enroll": "➕ Matricular a este alumno directamente con estas fechas",
        "ev_full_name": "Nombre completo del alumno *",
        "ev_notes_opt": "Notas (opcional)",
        "ev_confirm_btn": "Confirmar matrícula",
        "ev_name_req": "Ingresa el nombre del alumno.",
        "ev_no_title": "🔴 NO HAY CUPO PARA EL RANGO COMPLETO",
        "ev_no_body": "La solicitud del **{start}** al **{end}** genera sobrecupo o queda fuera de rango en los siguientes períodos:",
        "col_conflict_course": "Curso con tope",
        "col_conflict_days": "Días de conflicto",
        "col_situation": "Situación",
        "sit_out_age": "Fuera de rango de edad",
        "sit_full": "Sala llena",
        "ev_alt_title": "💡 Alternativas de disponibilidad encontradas",
        "ev_alt_rec": "**Opción recomendada:** No hay cupo para el rango completo solicitado, pero **sí hay disponibilidad continua desde el {start} hasta el {end}** ({days} días).",
        "ev_all_windows": "Ver todas las ventanas disponibles dentro del rango",
        "col_avail_from": "Disponible desde",
        "col_duration": "Duración (días)",
        "ev_no_windows": "No se encontraron ventanas continuas de al menos 15 días dentro del rango solicitado. Prueba extendiendo la fecha de término o revisando la pestaña **Línea de Tiempo de Cupos**.",
        "email_header": "✉️ Correo sugerido para responder a la familia",
        "email_lang_label": "Idioma del correo:",
        # --- Timeline & otros ---
        "tl_start": "Iniciar proyección desde:",
        "tl_horizon": "Meses a proyectar:",
        "tl_text_mode": "Texto dentro de cada celda:",
        "tl_opt_free": "Cupos libres (ej: 2 libres)",
        "tl_opt_occ": "Ocupación (ej: 6/8)",
        "legend_title": "Código de colores:",
        "leg_full": "Óptimo / Lleno (8/8)",
        "leg_few": "Pocos cupos libres (1-2 libres)",
        "leg_mid": "Intermedio (3-4 libres)",
        "leg_crit": "Crítico (5-8 libres o sobrecupo)",
        "cell_full": "LLENO",
        "cell_excess": "EXCESO",
        "cell_free_one": "libre",
        "cell_free_many": "libres",
        "hover_status": "Estado",
        "hover_occ": "Ocupación",
        "hover_free": "Cupos libres",
        "hover_students": "Alumnos",
        "hover_none": "Sin alumnos",
        "warn_crit": "⚠️ Hay **{n}** bloques curso-mes en estado **crítico (muy vacío)**.",
        "exp_crit": "Ver meses críticos (5 o más cupos libres)",
        "ok_crit": "✅ Sin meses críticos en este horizonte.",
        "err_over": "🚨 Hay **{n}** bloques curso-mes con **sobrecupo (>8 niños)**.",
        "exp_over": "Ver meses con sobrecupo",
        "ok_over": "👍 Sin sobrecupos proyectados.",
        "col_month": "Mes",
        "col_active_kids": "Niños activos",
        "col_free_spots": "Cupos libres",
        "st_over": "Crítico (sobrecupo)",
        "st_full": "Óptimo (lleno)",
        "st_few": "Pocos cupos libres",
        "st_mid": "Intermedio",
        "st_empty": "Crítico (muy vacío)",
        "st_unborn": "Aún no nace",
        "st_grad": "Egresado / Retirado",
        "st_future": "Ingreso futuro",
        "st_inactive": "Inactivo",
        "day_pick": "Selecciona una fecha específica:",
        "day_no_spots": "Sin cupos disponibles",
        "day_spots_avail": "<b>{n}</b> cupo(s) libre(s)",
        "day_see_kids": "Ver alumnos ({n})",
        "day_empty": "Sala vacía en esta fecha.",
        "col_name": "Nombre",
        "col_age": "Edad",
        "col_notes": "Notas",
        "add_title": "➕ Matricular nuevo alumno",
        "add_name": "Nombre completo *",
        "add_dob": "Fecha de nacimiento *",
        "add_ing": "Fecha de ingreso *",
        "add_auto5": "Asignar término automático al cumplir 5 años",
        "add_end_man": "Fecha de término manual",
        "add_notes": "Notas",
        "add_btn": "Guardar matrícula",
        "edit_title": "✏️ Editar o eliminar alumno",
        "edit_search": "Buscar alumno:",
        "edit_dob": "Nacimiento",
        "edit_ing": "Ingreso",
        "edit_end": "Término",
        "edit_status": "Estado",
        "edit_save": "💾 Guardar cambios",
        "edit_del": "🗑️ Eliminar",
        "base_title": "📋 Base actual",
        "up_title": "Probar carga de Excel o CSV",
        "up_label": "Sube un archivo .xlsx o .csv:",
        "up_action": "Acción:",
        "up_replace": "Reemplazar base",
        "up_append": "Sumar a la base actual",
        "up_ok": "Leídos {n} alumnos correctamente.",
        "up_apply": "🚀 Aplicar en la demo",
        "up_err": "Error al leer archivo:",
        "down_title": "Descargar esta base de prueba",
        "down_xlsx": "📥 Descargar base demo (Excel .xlsx)",
        "down_csv": "📥 Descargar base demo (CSV)"
    },
    "EN": {
        "subtitle": "DEMO MODE — Sample data + Google Sheets Request Inbox",
        "m_active": "Active today",
        "m_spots": "Open spots",
        "m_occ": "Occupancy",
        "m_early": "Early withdrawal",
        "early_good": "Good (≤5%)",
        "early_mid": "Watch (6-15%)",
        "early_high": "High (>15%)",
        "early_exp_title": "📉 View early withdrawals breakdown ({n} of {tot} active — {pct:.1f}%)",
        "early_none": "No active students have an early withdrawal date.",
        "col_early_end": "Recorded end date",
        "col_nat_grad": "Natural graduation (age 5)",
        "reset_btn": "🔄 Reset Demo",
        "tabs": [
            "📥 Admission Requests",
            "🔎 Evaluate Request",
            "📅 Availability Timeline",
            "🏫 Daily Snapshot",
            "👥 Manage Students",
            "📂 Import / Export Data"
        ],
        # --- Requests Inbox ---
        "req_title": "Admission Requests Inbox (Google Forms)",
        "req_refresh": "🔄 Refresh from Google Sheets",
        "req_config": "⚙️ Configure Google Sheet link & form columns",
        "req_sheet_url": "Responses Google Sheet URL:",
        "req_load_err": "Could not read the Google Sheet automatically. Make sure sharing is set to **'Anyone with the link (Viewer)'**. Sample requests are loaded below so you can test the workflow.",
        "req_loaded_ok": "Connected to Google Sheets ({n} requests found).",
        "req_filter_label": "Filter by status:",
        "req_filter_opts": ["All", "Open (pending)", "Waitlist", "Accepted", "Closed"],
        "req_m_total": "Total requests",
        "req_m_open": "Open",
        "req_m_wait": "Waitlist",
        "req_m_avg_time": "Avg wait time (open)",
        "req_click_hint": "👆 Click any row in the table to view details, check classroom conflicts, and generate a suggested reply.",
        "req_col_id": "#",
        "req_col_arrived": "Received date",
        "req_col_child": "Applicant",
        "req_col_start": "Requested start",
        "req_col_resp_time": "Response / wait time",
        "req_col_status": "Status",
        "req_detail_title": "Selected Request Details",
        "req_change_status": "Update status:",
        "req_save_status": "💾 Save status",
        "req_status_saved": "Status updated.",
        "req_enroll_btn": "➕ Accept & enroll student",
        "req_missing_dates": "Could not detect valid birth or start dates in this row. Adjust them below to run the availability check:",
        "req_raw_data": "View all original form responses",
        "req_note_session": "Note: In link read-only mode (Option 1), status updates persist during your current session.",
        # --- Evaluator ---
        "ev_title": "Quick Admission Evaluator",
        "ev_caption": "Enter the child's details to immediately see if you can accept the request or which alternative dates to offer.",
        "ev_dob": "Child's date of birth:",
        "ev_start": "Requested start date:",
        "ev_auto5": "Until turning 5 years old",
        "ev_end": "End date:",
        "ev_age_label": "Age at start:",
        "months": "months",
        "ev_date_err": "End date must be on or after the start date.",
        "ev_yes_title": "🟢 YES, THIS REQUEST CAN BE ACCEPTED",
        "ev_yes_body": "Continuous availability confirmed from **{start}** to **{end}** without exceeding classroom capacity.",
        "ev_path_title": "**Projected classroom path for this child:**",
        "col_course": "Classroom",
        "col_from": "From",
        "col_to": "To",
        "col_max_occ": "Peak occupancy (with child)",
        "ev_quick_enroll": "➕ Enroll this child directly with these dates",
        "ev_full_name": "Child's full name *",
        "ev_notes_opt": "Notes (optional)",
        "ev_confirm_btn": "Confirm enrollment",
        "ev_name_req": "Please enter the child's name.",
        "ev_no_title": "🔴 NO AVAILABILITY FOR THE FULL RANGE",
        "ev_no_body": "The request from **{start}** to **{end}** exceeds capacity or falls outside age limits during the following periods:",
        "col_conflict_course": "Classroom with conflict",
        "col_conflict_days": "Conflict days",
        "col_situation": "Status",
        "sit_out_age": "Outside age range",
        "sit_full": "Classroom full",
        "ev_alt_title": "💡 Available Alternatives Found",
        "ev_alt_rec": "**Recommended option:** Full range is unavailable, but **continuous availability exists from {start} to {end}** ({days} days).",
        "ev_all_windows": "View all open windows within the requested range",
        "col_avail_from": "Available from",
        "col_duration": "Duration (days)",
        "ev_no_windows": "No continuous windows of at least 15 days were found within this range. Try extending the end date or checking the **Availability Timeline** tab.",
        "email_header": "✉️ Suggested email reply for the family",
        "email_lang_label": "Email language:",
        # --- Timeline & others ---
        "tl_start": "Start projection from:",
        "tl_horizon": "Months to project:",
        "tl_text_mode": "Cell display:",
        "tl_opt_free": "Open spots (e.g., 2 open)",
        "tl_opt_occ": "Occupancy (e.g., 6/8)",
        "legend_title": "Color code:",
        "leg_full": "Optimal / Full (8/8)",
        "leg_few": "Few open spots (1-2 open)",
        "leg_mid": "Moderate (3-4 open)",
        "leg_crit": "Critical (5-8 open or overbooked)",
        "cell_full": "FULL",
        "cell_excess": "OVER",
        "cell_free_one": "open",
        "cell_free_many": "open",
        "hover_status": "Status",
        "hover_occ": "Occupancy",
        "hover_free": "Open spots",
        "hover_students": "Students",
        "hover_none": "No students",
        "warn_crit": "⚠️ There are **{n}** classroom-month blocks in **critical (very empty)** status.",
        "exp_crit": "View critical months (5 or more open spots)",
        "ok_crit": "✅ No critical low-occupancy months in this horizon.",
        "err_over": "🚨 There are **{n}** classroom-month blocks **over capacity (>8 kids)**.",
        "exp_over": "View overbooked months",
        "ok_over": "👍 No overbooking projected.",
        "col_month": "Month",
        "col_active_kids": "Active kids",
        "col_free_spots": "Open spots",
        "st_over": "Critical (overbooked)",
        "st_full": "Optimal (full)",
        "st_few": "Few open spots",
        "st_mid": "Moderate",
        "st_empty": "Critical (very empty)",
        "st_unborn": "Not born yet",
        "st_grad": "Graduated / Withdrawn",
        "st_future": "Future start",
        "st_inactive": "Inactive",
        "day_pick": "Select a specific date:",
        "day_no_spots": "No spots available",
        "day_spots_avail": "<b>{n}</b> open spot(s)",
        "day_see_kids": "View students ({n})",
        "day_empty": "Empty classroom on this date.",
        "col_name": "Name",
        "col_age": "Age",
        "col_notes": "Notes",
        "add_title": "➕ Enroll new student",
        "add_name": "Full name *",
        "add_dob": "Date of birth *",
        "add_ing": "Start date *",
        "add_auto5": "Auto-set end date at age 5",
        "add_end_man": "Manual end date",
        "add_notes": "Notes",
        "add_btn": "Save enrollment",
        "edit_title": "✏️ Edit or remove student",
        "edit_search": "Find student:",
        "edit_dob": "Birth date",
        "edit_ing": "Start",
        "edit_end": "End",
        "edit_status": "Status",
        "edit_save": "💾 Save changes",
        "edit_del": "🗑️ Delete",
        "base_title": "📋 Current student database",
        "up_title": "Test Excel or CSV upload",
        "up_label": "Upload an .xlsx or .csv file:",
        "up_action": "Action:",
        "up_replace": "Replace database",
        "up_append": "Append to current database",
        "up_ok": "Successfully loaded {n} students.",
        "up_apply": "🚀 Apply to demo",
        "up_err": "Error reading file:",
        "down_title": "Download sample database",
        "down_xlsx": "📥 Download demo data (Excel .xlsx)",
        "down_csv": "📥 Download demo data (CSV)"
    }
}

# --- FUNCIONES DE UTILIDAD ---
def fmt_fecha_larga(d, lang):
    if lang == "EN":
        return f"{MESES_LARGO['EN'][d.month]} {d.day}, {d.year}"
    return f"{d.day} de {MESES_LARGO['ES'][d.month]} de {d.year}"

def fmt_fecha_corta(d, lang):
    if pd.isna(d) or d is None:
        return "—"
    return d.strftime("%m/%d/%Y") if lang == "EN" else d.strftime("%d/%m/%Y")

def fmt_duracion(delta_seg):
    if delta_seg is None or delta_seg < 0:
        return "—"
    total_min = int(delta_seg // 60)
    dias = total_min // (60 * 24)
    horas = (total_min % (60 * 24)) // 60
    mins = total_min % 60
    if dias > 0:
        return f"{dias}d {horas}h"
    if horas > 0:
        return f"{horas}h {mins}m"
    return f"{mins}m"

def sumar_5_anos(d):
    if pd.isna(d):
        return date.today()
    try:
        return d.replace(year=d.year + 5)
    except ValueError:
        return d.replace(year=d.year + 5, day=28)

def parse_fecha_segura(val):
    if pd.isna(val) or str(val).strip() == "":
        return None
    ts = pd.to_datetime(val, errors="coerce")
    if pd.isna(ts):
        ts = pd.to_datetime(val, errors="coerce", dayfirst=True)
    return ts.date() if not pd.isna(ts) else None

def parse_timestamp_seguro(val):
    if pd.isna(val) or str(val).strip() == "":
        return None
    ts = pd.to_datetime(val, errors="coerce")
    if pd.isna(ts):
        ts = pd.to_datetime(val, errors="coerce", dayfirst=True)
    return ts.to_pydatetime() if not pd.isna(ts) else None

def sheet_url_a_csv(url):
    m_id = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", url)
    if not m_id:
        return None
    sheet_id = m_id.group(1)
    m_gid = re.search(r"gid=([0-9]+)", url)
    gid = m_gid.group(1) if m_gid else "0"
    return f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"

@st.cache_data(ttl=60, show_spinner=False)
def cargar_google_sheet_csv(url):
    csv_url = sheet_url_a_csv(url)
    if not csv_url:
        raise ValueError("URL de Google Sheets inválida.")
    df_raw = pd.read_csv(csv_url)
    return df_raw

def detectar_columna(cols, keywords, excluir=None):
    excluir = excluir or []
    for kw in keywords:
        for c in cols:
            if c in excluir:
                continue
            if kw in str(c).lower():
                return c
    return None

def crear_solicitudes_ejemplo():
    ahora = datetime.now()
    hoy = date.today()
    return pd.DataFrame([
        {
            "Marca temporal": (ahora - timedelta(days=3, hours=4)).strftime("%Y-%m-%d %H:%M:%S"),
            "Nombre del niño": "Oliver Smith",
            "Fecha de nacimiento": (hoy - timedelta(days=460)).strftime("%Y-%m-%d"),
            "Fecha de ingreso deseada": (hoy + timedelta(days=15)).strftime("%Y-%m-%d"),
            "Fecha de término": (hoy + timedelta(days=270)).strftime("%Y-%m-%d"),
            "Nombre apoderado": "Sarah Smith",
            "Correo electrónico": "sarah.smith@example.com",
            "Comentarios": "Full-time preferred"
        },
        {
            "Marca temporal": (ahora - timedelta(days=1, hours=2)).strftime("%Y-%m-%d %H:%M:%S"),
            "Nombre del niño": "Camila Torres",
            "Fecha de nacimiento": (hoy - timedelta(days=210)).strftime("%Y-%m-%d"),
            "Fecha de ingreso deseada": (hoy + timedelta(days=30)).strftime("%Y-%m-%d"),
            "Fecha de término": "",
            "Nombre apoderado": "Andrés Torres",
            "Correo electrónico": "atorres@example.com",
            "Comentarios": "Bilingual program"
        },
        {
            "Marca temporal": (ahora - timedelta(hours=5)).strftime("%Y-%m-%d %H:%M:%S"),
            "Nombre del niño": "Leo Johnson",
            "Fecha de nacimiento": (hoy - timedelta(days=850)).strftime("%Y-%m-%d"),
            "Fecha de ingreso deseada": (hoy + timedelta(days=20)).strftime("%Y-%m-%d"),
            "Fecha de término": "",
            "Nombre apoderado": "Emily Johnson",
            "Correo electrónico": "emily.j@example.com",
            "Comentarios": ""
        }
    ])

def calcular_retiros_anticipados(df):
    if df.empty:
        return pd.DataFrame(), 0, 0.0
    activos = df[df["Estado"] == "Activo"].copy()
    if activos.empty:
        return pd.DataFrame(), 0, 0.0
    activos["Egreso_Natural"] = activos["Fecha_Nacimiento"].apply(sumar_5_anos)
    retiros = activos[activos["Fecha_Termino"] < activos["Egreso_Natural"]].copy()
    tasa = (len(retiros) / len(activos)) * 100
    return retiros, len(activos), tasa

def crear_datos_demo():
    hoy = date.today()
    alumnos_raw = [
        ("Mateo Rojas", 95, -30, None, "Activo", "Lactancia / Breastfeeding"),
        ("Sofía Silva", 160, -60, None, "Activo", ""),
        ("Lucas Pérez", 230, -90, None, "Activo", "Mild dairy allergy"),
        ("Elena Morales", 310, -120, None, "Activo", "Moves to Caballitos in ~2 mo"),
        ("Noah Herrera", 340, -140, None, "Activo", "Moves to Caballitos next month"),
        ("Emilia Fuentes", 110, 60, None, "Activo", "Confirmed future start"),
        ("Gael Navarro", 70, 120, None, "Activo", "Reserved future start"),
        ("Emma Díaz", 390, -180, None, "Activo", "Nut allergy"),
        ("Benjamín Soto", 430, -200, None, "Activo", ""),
        ("Isabella Vera", 470, -210, None, "Activo", ""),
        ("Tomás Muñoz", 510, -240, None, "Activo", ""),
        ("Valentina Cruz", 550, -260, None, "Activo", ""),
        ("Liam Castillo", 600, -300, None, "Activo", ""),
        ("Mía Contreras", 640, -320, None, "Activo", ""),
        ("Bruno Paredes", 695, -350, None, "Activo", "Moves to Delfines soon"),
        ("Martín Lagos", 760, -400, None, "Activo", ""),
        ("Antonia Castro", 820, -420, None, "Activo", ""),
        ("Joaquín Reyes", 880, -450, None, "Activo", "Early withdrawal (relocation)"),
        ("Amparo Vidal", 930, -480, None, "Activo", ""),
        ("Santiago Ortiz", 990, -500, None, "Activo", ""),
        ("Renata Campos", 1040, -520, None, "Activo", "Moves to Pollitos in ~2 mo"),
        ("Catalina Mora", 1180, -600, None, "Activo", ""),
        ("Vicente Tapia", 1320, -650, None, "Activo", ""),
        ("Julieta Bravo", 1490, -700, None, "Activo", ""),
        ("Agustín Leiva", 1620, -750, None, "Activo", "Graduates in ~7 mo"),
        ("Florencia Peña", 1710, -800, None, "Activo", "Graduates in ~4 mo"),
        ("Diego Araya", 1760, -820, None, "Activo", "Graduates in ~2 mo"),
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
            "ID": idx, "Nombre": nom, "Fecha_Nacimiento": f_nac,
            "Fecha_Ingreso": f_ing, "Fecha_Termino": f_term,
            "Estado": est, "Notas": nota
        })
    return pd.DataFrame(filas)

def normalizar_dataframe(df):
    df = df.copy()
    if "Nombre" not in df.columns or "Fecha_Nacimiento" not in df.columns:
        raise ValueError("Required columns: 'Nombre' and 'Fecha_Nacimiento'.")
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
        df["Estado"] = df["Estado"].fillna("Activo").apply(
            lambda v: "Inactivo" if str(v).strip().lower() in ["inactivo", "inactive"] else "Activo"
        )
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

def grupo_key_por_edad(fecha_nac, fecha_eval):
    meses = calcular_edad_meses(fecha_nac, fecha_eval)
    if meses < 0:
        return "UNBORN"
    elif 0 <= meses < 12:
        return "G1"
    elif 12 <= meses < 24:
        return "G2"
    elif 24 <= meses < 36:
        return "G3"
    elif 36 <= meses < 72:
        return "G4"
    else:
        return "GRAD"

def evaluar_grupo_key(row, fecha_eval):
    if row["Estado"] != "Activo":
        return "INACTIVE"
    if row["Fecha_Ingreso"] > fecha_eval:
        return "FUTURE"
    if row["Fecha_Termino"] < fecha_eval:
        return "GRAD"
    return grupo_key_por_edad(row["Fecha_Nacimiento"], fecha_eval)

def nombre_grupo(gkey, lang):
    if gkey in GROUP_LABELS[lang]:
        return GROUP_LABELS[lang][gkey]
    return {
        "UNBORN": T[lang]["st_unborn"],
        "GRAD": T[lang]["st_grad"],
        "FUTURE": T[lang]["st_future"],
        "INACTIVE": T[lang]["st_inactive"],
    }.get(gkey, gkey)

def clasificar_ocupacion(ocupados, lang):
    if ocupados > CAPACIDAD_MAX:
        return 4, T[lang]["st_over"], "#E74C3C"
    elif ocupados == CAPACIDAD_MAX:
        return 3, T[lang]["st_full"], "#27AE60"
    elif ocupados >= 6:
        return 2, T[lang]["st_few"], "#D4AC0D"
    elif ocupados >= 4:
        return 1, T[lang]["st_mid"], "#E67E22"
    else:
        return 0, T[lang]["st_empty"], "#E74C3C"

def exportar_a_excel_bytes(df):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Base_Alumnos")
    return output.getvalue()

def evaluar_solicitud_rango(df, f_nac, f_ing, f_term):
    activos = [
        (r["Fecha_Nacimiento"], r["Fecha_Ingreso"], r["Fecha_Termino"])
        for _, r in df.iterrows()
        if r["Estado"] == "Activo"
    ]
    total_dias = (f_term - f_ing).days + 1
    dias_info = []

    for i in range(total_dias):
        d = f_ing + timedelta(days=i)
        gkey = grupo_key_por_edad(f_nac, d)
        if gkey not in GROUP_KEYS:
            dias_info.append((d, gkey, 0, False))
            continue

        ocupados = 0
        for a_nac, a_ing, a_term in activos:
            if a_ing <= d <= a_term and grupo_key_por_edad(a_nac, d) == gkey:
                ocupados += 1
        dias_info.append((d, gkey, ocupados, ocupados < CAPACIDAD_MAX))

    recorrido, conflictos, ventanas_disp = [], [], []
    for d, grp, occ, disp in dias_info:
        if not recorrido or recorrido[-1]["Grupo"] != grp:
            recorrido.append({"Grupo": grp, "Desde": d, "Hasta": d, "Max_Con_Postulante": occ + 1})
        else:
            recorrido[-1]["Hasta"] = d
            recorrido[-1]["Max_Con_Postulante"] = max(recorrido[-1]["Max_Con_Postulante"], occ + 1)

        if not disp:
            if not conflictos or conflictos[-1]["Grupo"] != grp or (d - conflictos[-1]["Hasta"]).days > 1:
                conflictos.append({"Grupo": grp, "Desde": d, "Hasta": d, "Max_Ocupados": occ})
            else:
                conflictos[-1]["Hasta"] = d
                conflictos[-1]["Max_Ocupados"] = max(conflictos[-1]["Max_Ocupados"], occ)
        else:
            if not ventanas_disp or (d - ventanas_disp[-1]["Hasta"]).days > 1:
                ventanas_disp.append({"Desde": d, "Hasta": d, "Dias": 1})
            else:
                ventanas_disp[-1]["Hasta"] = d
                ventanas_disp[-1]["Dias"] += 1

    return recorrido, conflictos, ventanas_disp

def redactar_correo(tipo, f_ing, f_term, mail_lang, mejor_ventana=None, nombre_nino="", nombre_apoderado=""):
    ini_txt = fmt_fecha_larga(f_ing, mail_lang)
    fin_txt = fmt_fecha_larga(f_term, mail_lang)
    saludo_en = f"Hello {nombre_apoderado}," if nombre_apoderado else "Hello,"
    saludo_es = f"Hola {nombre_apoderado}," if nombre_apoderado else "Hola,"
    ref_en = f" for {nombre_nino}" if nombre_nino else ""
    ref_es = f" para {nombre_nino}" if nombre_nino else ""

    if tipo == "SI":
        if mail_lang == "EN":
            return (
                f"Subject: Spot Availability at Mi Palacio Day Care\n\n"
                f"{saludo_en}\n\n"
                f"Thank you for reaching out to Mi Palacio Day Care! We are happy to let you know that we have "
                f"availability{ref_en} for your requested dates (from {ini_txt} to {fin_txt}).\n\n"
                f"Please let us know if you would like to schedule a tour or move forward with the enrollment process "
                f"to reserve your spot.\n\n"
                f"Warm regards,\nMi Palacio Day Care Team"
            )
        return (
            f"Asunto: Disponibilidad de cupo en Mi Palacio Day Care\n\n"
            f"{saludo_es}\n\n"
            f"¡Gracias por escribirnos a Mi Palacio Day Care! Nos alegra confirmarles que sí contamos con "
            f"disponibilidad{ref_es} para el período solicitado (del {ini_txt} al {fin_txt}).\n\n"
            f"Avísennos si les gustaría agendar una visita o avanzar con el proceso de matrícula para reservar el cupo.\n\n"
            f"Saludos cordiales,\nEquipo Mi Palacio Day Care"
        )

    if tipo == "ALTERNATIVA" and mejor_ventana is not None:
        v_ini = fmt_fecha_larga(mejor_ventana["Desde"], mail_lang)
        v_fin = fmt_fecha_larga(mejor_ventana["Hasta"], mail_lang)
        if mail_lang == "EN":
            return (
                f"Subject: Availability Update — Mi Palacio Day Care\n\n"
                f"{saludo_en}\n\n"
                f"Thank you for contacting Mi Palacio Day Care. We reviewed our classroom availability{ref_en} for your "
                f"requested dates (from {ini_txt} to {fin_txt}) and unfortunately we do not have an opening for the full period, "
                f"as the corresponding classroom is currently at full capacity.\n\n"
                f"However, we do have continuous availability starting {v_ini} through {v_fin}. "
                f"Please let us know if this alternative timeframe works for your family to reserve the spot, "
                f"or if you would prefer to join our waitlist.\n\n"
                f"Warm regards,\nMi Palacio Day Care Team"
            )
        return (
            f"Asunto: Información de disponibilidad — Mi Palacio Day Care\n\n"
            f"{saludo_es}\n\n"
            f"Gracias por escribirnos a Mi Palacio Day Care. Revisamos nuestra disponibilidad{ref_es} para el período solicitado "
            f"(del {ini_txt} al {fin_txt}) y lamentablemente no contamos con cupo para el rango completo, ya que la sala "
            f"correspondiente se encuentra llena.\n\n"
            f"Sin embargo, sí tenemos disponibilidad continua para recibirlos desde el {v_ini} hasta el {v_fin}. "
            f"Avísennos si les acomoda esta alternativa para reservar el cupo o si prefieren quedar en lista de espera.\n\n"
            f"Saludos cordiales,\nEquipo Mi Palacio Day Care"
        )

    if mail_lang == "EN":
        return (
            f"Subject: Waitlist Information — Mi Palacio Day Care\n\n"
            f"{saludo_en}\n\n"
            f"Thank you for reaching out to Mi Palacio Day Care. We reviewed our availability{ref_en} from {ini_txt} to {fin_txt}, "
            f"and unfortunately the classroom for your child's age group is currently full.\n\n"
            f"If you would like, we would be happy to add your family to our waitlist and notify you as soon as a spot opens up.\n\n"
            f"Warm regards,\nMi Palacio Day Care Team"
        )
    return (
        f"Asunto: Información de disponibilidad — Mi Palacio Day Care\n\n"
        f"{saludo_es}\n\n"
        f"Gracias por escribirnos a Mi Palacio Day Care. Revisamos nuestra disponibilidad{ref_es} del {ini_txt} al {fin_txt} "
        f"y por el momento la sala correspondiente a su edad se encuentra completa.\n\n"
        f"Si desean, podemos anotarlos en nuestra lista de espera para avisarles apenas se libere un cupo.\n\n"
        f"Saludos cordiales,\nEquipo Mi Palacio Day Care"
    )

# --- INICIALIZACIÓN DE ESTADO ---
if "df_demo" not in st.session_state:
    st.session_state.df_demo = crear_datos_demo()
if "sheet_url" not in st.session_state:
    st.session_state.sheet_url = DEFAULT_SHEET_URL
if "req_meta" not in st.session_state:
    st.session_state.req_meta = {}  # {sol_id: {"estado": "Abierta", "fecha_respuesta": None}}

df = st.session_state.df_demo

# --- ENCABEZADO ---
col_tit, col_kpi, col_ctrl = st.columns([2.1, 2.7, 1.1], vertical_alignment="center")

with col_ctrl:
    lang_choice = st.radio(
        "Idioma / Language",
        ["🇪🇸 ES", "🇺🇸 EN"],
        horizontal=True,
        label_visibility="collapsed"
    )
    lang = "ES" if "ES" in lang_choice else "EN"
    if st.button(T[lang]["reset_btn"], use_container_width=True):
        st.session_state.df_demo = crear_datos_demo()
        st.session_state.req_meta = {}
        st.rerun()

with col_tit:
    st.title("🧸 Mi Palacio Day Care")
    st.caption(T[lang]["subtitle"])

df_retiros, total_activos_base, tasa_retiro = calcular_retiros_anticipados(df)

with col_kpi:
    hoy = date.today()
    grupos_hoy = df.apply(lambda r: evaluar_grupo_key(r, hoy), axis=1) if not df.empty else pd.Series(dtype=str)
    activos_hoy = grupos_hoy.isin(GROUP_KEYS).sum() if not df.empty else 0
    cap_total = CAPACIDAD_MAX * len(GROUP_KEYS)
    occ_hoy = (activos_hoy / cap_total * 100) if cap_total > 0 else 0

    if tasa_retiro <= 5:
        retiro_label, retiro_color = T[lang]["early_good"], "normal"
    elif tasa_retiro <= 15:
        retiro_label, retiro_color = T[lang]["early_mid"], "off"
    else:
        retiro_label, retiro_color = T[lang]["early_high"], "inverse"

    k1, k2, k3, k4 = st.columns(4)
    k1.metric(T[lang]["m_active"], f"{activos_hoy}/{cap_total}")
    k2.metric(T[lang]["m_spots"], f"{cap_total - activos_hoy}")
    k3.metric(T[lang]["m_occ"], f"{occ_hoy:.0f}%")
    k4.metric(T[lang]["m_early"], f"{tasa_retiro:.1f}%", delta=retiro_label, delta_color=retiro_color)

# --- PESTAÑAS ---
tab_inbox, tab_eval, tab_timeline, tab_diario, tab_alumnos, tab_datos = st.tabs(T[lang]["tabs"])

# ==============================================================================
# PESTAÑA 1: MANEJO DE SOLICITUDES (GOOGLE FORMS / SHEETS)
# ==============================================================================
with tab_inbox:
    c_top1, c_top2 = st.columns([2.5, 1], vertical_alignment="center")
    with c_top1:
        st.subheader(T[lang]["req_title"])
    with c_top2:
        if st.button(T[lang]["req_refresh"], use_container_width=True):
            cargar_google_sheet_csv.clear()
            st.rerun()

    # Carga del Google Sheet (con fallback a datos de ejemplo si el Sheet no es público)
    usando_ejemplo_req = False
    try:
        df_form_raw = cargar_google_sheet_csv(st.session_state.sheet_url)
        if df_form_raw.empty:
            st.info("El Google Sheet está conectado pero aún no tiene respuestas.")
    except Exception:
        usando_ejemplo_req = True
        st.warning(T[lang]["req_load_err"])
        df_form_raw = crear_solicitudes_ejemplo()

    if not df_form_raw.empty:
        cols_form = list(df_form_raw.columns)
        opciones_col = ["(Ninguna)"] + cols_form

        # Detección automática de columnas
        auto_ts = detectar_columna(cols_form, ["marca temporal", "timestamp", "submitted", "enviado"]) or cols_form[0]
        auto_child = detectar_columna(cols_form, ["niño", "nino", "alumno", "child", "student", "nombre", "name"], excluir=[auto_ts])
        auto_dob = detectar_columna(cols_form, ["nacimiento", "birth", "dob", "cumple"], excluir=[auto_ts])
        auto_start = detectar_columna(cols_form, ["ingreso", "inicio", "start", "entrada", "fecha deseada"], excluir=[auto_ts, auto_dob])
        auto_end = detectar_columna(cols_form, ["término", "termino", "salida", "fin", "end", "hasta"], excluir=[auto_ts, auto_dob, auto_start])
        auto_parent = detectar_columna(cols_form, ["apoderado", "padre", "madre", "parent", "guardian", "tutor"], excluir=[auto_ts, auto_child])
        auto_email = detectar_columna(cols_form, ["correo", "email", "e-mail", "mail"], excluir=[auto_ts])

        with st.expander(T[lang]["req_config"], expanded=False):
            nueva_url = st.text_input(T[lang]["req_sheet_url"], value=st.session_state.sheet_url)
            if nueva_url != st.session_state.sheet_url:
                st.session_state.sheet_url = nueva_url
                cargar_google_sheet_csv.clear()
                st.rerun()

            mc1, mc2, mc3 = st.columns(3)
            with mc1:
                col_ts = st.selectbox("Fecha de llegada (Timestamp)", opciones_col, index=opciones_col.index(auto_ts) if auto_ts in opciones_col else 0)
                col_child = st.selectbox("Nombre del niño", opciones_col, index=opciones_col.index(auto_child) if auto_child in opciones_col else 0)
            with mc2:
                col_dob = st.selectbox("Fecha de nacimiento", opciones_col, index=opciones_col.index(auto_dob) if auto_dob in opciones_col else 0)
                col_start = st.selectbox("Fecha de ingreso", opciones_col, index=opciones_col.index(auto_start) if auto_start in opciones_col else 0)
            with mc3:
                col_end = st.selectbox("Fecha de término (opcional)", opciones_col, index=opciones_col.index(auto_end) if auto_end in opciones_col else 0)
                col_parent = st.selectbox("Apoderado (opcional)", opciones_col, index=opciones_col.index(auto_parent) if auto_parent in opciones_col else 0)
            col_email = st.selectbox("Correo (opcional)", opciones_col, index=opciones_col.index(auto_email) if auto_email in opciones_col else 0)
            st.caption(T[lang]["req_note_session"])

        if not usando_ejemplo_req:
            st.caption(f"✅ {T[lang]['req_loaded_ok'].format(n=len(df_form_raw))}")

        # Construir tabla enriquecida de solicitudes
        ahora = datetime.now()
        filas_bandeja = []
        tiempos_abiertas = []

        for idx, row in df_form_raw.iterrows():
            sol_id = idx + 1
            if sol_id not in st.session_state.req_meta:
                st.session_state.req_meta[sol_id] = {"estado": "Abierta", "fecha_respuesta": None}

            meta = st.session_state.req_meta[sol_id]
            estado_act = meta["estado"]
            dt_llegada = parse_timestamp_seguro(row[col_ts]) if col_ts != "(Ninguna)" else None

            if dt_llegada is not None:
                dt_fin = meta["fecha_respuesta"] if (estado_act not in ["Abierta", "En revisión"] and meta["fecha_respuesta"]) else ahora
                delta_seg = (dt_fin - dt_llegada).total_seconds()
                if estado_act in ["Abierta", "En revisión"]:
                    tiempos_abiertas.append(max(delta_seg, 0))
                tiempo_txt = fmt_duracion(delta_seg)
                if estado_act in ["Abierta", "En revisión"] and delta_seg > 48 * 3600:
                    tiempo_txt = f"⚠️ {tiempo_txt}"
                llegada_txt = dt_llegada.strftime("%m/%d/%Y %H:%M") if lang == "EN" else dt_llegada.strftime("%d/%m/%Y %H:%M")
            else:
                tiempo_txt = "—"
                llegada_txt = str(row[col_ts]) if col_ts != "(Ninguna)" else "—"

            nom_nino = str(row[col_child]).strip() if (col_child != "(Ninguna)" and pd.notna(row[col_child])) else f"Solicitud #{sol_id}"
            f_nac_s = parse_fecha_segura(row[col_dob]) if col_dob != "(Ninguna)" else None
            f_ing_s = parse_fecha_segura(row[col_start]) if col_start != "(Ninguna)" else None
            f_term_s = parse_fecha_segura(row[col_end]) if col_end != "(Ninguna)" else None
            nom_apod = str(row[col_parent]).strip() if (col_parent != "(Ninguna)" and pd.notna(row[col_parent])) else ""
            mail_apod = str(row[col_email]).strip() if (col_email != "(Ninguna)" and pd.notna(row[col_email])) else ""

            filas_bandeja.append({
                "_sol_id": sol_id,
                "_raw_idx": idx,
                "_estado_key": estado_act,
                "_fnac": f_nac_s,
                "_fing": f_ing_s,
                "_fterm": f_term_s,
                "_apoderado": nom_apod,
                "_email": mail_apod,
                T[lang]["req_col_id"]: sol_id,
                T[lang]["req_col_arrived"]: llegada_txt,
                T[lang]["req_col_child"]: nom_nino,
                T[lang]["req_col_start"]: fmt_fecha_corta(f_ing_s, lang),
                T[lang]["req_col_resp_time"]: tiempo_txt,
                T[lang]["req_col_status"]: REQ_STATE_LABELS[lang][estado_act],
            })

        df_bandeja = pd.DataFrame(filas_bandeja)

        # Métricas de la bandeja
        bm1, bm2, bm3, bm4 = st.columns(4)
        bm1.metric(T[lang]["req_m_total"], len(df_bandeja))
        bm2.metric(T[lang]["req_m_open"], int(df_bandeja["_estado_key"].isin(["Abierta", "En revisión"]).sum()))
        bm3.metric(T[lang]["req_m_wait"], int((df_bandeja["_estado_key"] == "Lista de espera").sum()))
        avg_seg = sum(tiempos_abiertas) / len(tiempos_abiertas) if tiempos_abiertas else None
        bm4.metric(T[lang]["req_m_avg_time"], fmt_duracion(avg_seg))

        # Filtro por estado
        filtro_opts = T[lang]["req_filter_opts"]
        filtro_sel = st.radio(T[lang]["req_filter_label"], filtro_opts, horizontal=True)

        if filtro_sel == filtro_opts[1]:  # Abiertas
            df_filt = df_bandeja[df_bandeja["_estado_key"].isin(["Abierta", "En revisión"])]
        elif filtro_sel == filtro_opts[2]:  # Lista de espera
            df_filt = df_bandeja[df_bandeja["_estado_key"] == "Lista de espera"]
        elif filtro_sel == filtro_opts[3]:  # Aceptadas
            df_filt = df_bandeja[df_bandeja["_estado_key"] == "Aceptada"]
        elif filtro_sel == filtro_opts[4]:  # Cerradas
            df_filt = df_bandeja[df_bandeja["_estado_key"] == "Cerrada"]
        else:
            df_filt = df_bandeja

        df_filt = df_filt.reset_index(drop=True)
        cols_visibles = [
            T[lang]["req_col_id"],
            T[lang]["req_col_arrived"],
            T[lang]["req_col_child"],
            T[lang]["req_col_start"],
            T[lang]["req_col_resp_time"],
            T[lang]["req_col_status"],
        ]

        st.caption(T[lang]["req_click_hint"])
        evento_tabla = st.dataframe(
            df_filt[cols_visibles],
            use_container_width=True,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            key="tabla_solicitudes"
        )

        filas_sel = evento_tabla.selection.rows if evento_tabla and hasattr(evento_tabla, "selection") else []

        if filas_sel:
            sol = df_filt.iloc[filas_sel[0]]
            sol_id = int(sol["_sol_id"])
            raw_row = df_form_raw.iloc[int(sol["_raw_idx"])]

            st.divider()
            d_hdr1, d_hdr2 = st.columns([2, 1.5], vertical_alignment="center")
            with d_hdr1:
                st.subheader(f"📋 {T[lang]['req_detail_title']} — #{sol_id}: {sol[T[lang]['req_col_child']]}")
                info_extra = []
                if sol["_apoderado"]:
                    info_extra.append(f"👤 {sol['_apoderado']}")
                if sol["_email"]:
                    info_extra.append(f"✉️ {sol['_email']}")
                info_extra.append(f"🕒 {sol[T[lang]['req_col_arrived']]} ({sol[T[lang]['req_col_resp_time']]})")
                st.caption("  |  ".join(info_extra))

            with d_hdr2:
                sc1, sc2 = st.columns([1.5, 1], vertical_alignment="bottom")
                with sc1:
                    nuevo_est = st.selectbox(
                        T[lang]["req_change_status"],
                        REQ_STATES,
                        index=REQ_STATES.index(sol["_estado_key"]),
                        format_func=lambda s: REQ_STATE_LABELS[lang][s],
                        key=f"sel_est_{sol_id}"
                    )
                with sc2:
                    if st.button(T[lang]["req_save_status"], use_container_width=True, key=f"btn_est_{sol_id}"):
                        prev_resp = st.session_state.req_meta[sol_id].get("fecha_respuesta")
                        if nuevo_est in ["Abierta", "En revisión"]:
                            f_resp_nueva = None
                        else:
                            f_resp_nueva = prev_resp or datetime.now()
                        st.session_state.req_meta[sol_id] = {"estado": nuevo_est, "fecha_respuesta": f_resp_nueva}
                        st.toast(T[lang]["req_status_saved"])
                        st.rerun()

            with st.expander(T[lang]["req_raw_data"]):
                st.table(pd.DataFrame({"Campo": raw_row.index.astype(str), "Respuesta": raw_row.values.astype(str)}))

            # Fechas para simulación (permite ajustar si faltaba alguna en el Form)
            f_nac_init = sol["_fnac"]
            f_ing_init = sol["_fing"]
            if f_nac_init is None or f_ing_init is None:
                st.warning(T[lang]["req_missing_dates"])

            dc1, dc2, dc3 = st.columns(3)
            with dc1:
                s_fnac = st.date_input(
                    T[lang]["ev_dob"],
                    value=f_nac_init or (date.today() - timedelta(days=450)),
                    min_value=date(2018, 1, 1),
                    key=f"s_fnac_{sol_id}"
                )
            with dc2:
                s_fing = st.date_input(
                    T[lang]["ev_start"],
                    value=f_ing_init or (date.today() + timedelta(days=15)),
                    key=f"s_fing_{sol_id}"
                )
            with dc3:
                s_fterm_def = sol["_fterm"] if sol["_fterm"] is not None else sumar_5_anos(s_fnac)
                s_fterm = st.date_input(
                    T[lang]["ev_end"],
                    value=max(s_fterm_def, s_fing),
                    key=f"s_fterm_{sol_id}"
                )

            if s_fterm < s_fing:
                st.error(T[lang]["ev_date_err"])
            else:
                recorrido, conflictos, ventanas_disp = evaluar_solicitud_rango(df, s_fnac, s_fing, s_fterm)

                if not conflictos:
                    st.success(
                        f"### {T[lang]['ev_yes_title']}\n" +
                        T[lang]["ev_yes_body"].format(
                            start=fmt_fecha_larga(s_fing, lang),
                            end=fmt_fecha_larga(s_fterm, lang)
                        )
                    )
                    df_rec = pd.DataFrame([
                        {
                            T[lang]["col_course"]: nombre_grupo(r["Grupo"], lang),
                            T[lang]["col_from"]: fmt_fecha_corta(r["Desde"], lang),
                            T[lang]["col_to"]: fmt_fecha_corta(r["Hasta"], lang),
                            T[lang]["col_max_occ"]: f"{r['Max_Con_Postulante']}/{CAPACIDAD_MAX}"
                        }
                        for r in recorrido
                    ])
                    st.dataframe(df_rec, hide_index=True, use_container_width=True)

                    if sol["_estado_key"] != "Aceptada":
                        if st.button(T[lang]["req_enroll_btn"], type="primary", key=f"enroll_sol_{sol_id}"):
                            nuevo_id = int(df["ID"].max()) + 1 if not df.empty else 1
                            nuevo_reg = pd.DataFrame([{
                                "ID": nuevo_id,
                                "Nombre": sol[T[lang]["req_col_child"]],
                                "Fecha_Nacimiento": s_fnac,
                                "Fecha_Ingreso": s_fing,
                                "Fecha_Termino": s_fterm,
                                "Estado": "Activo",
                                "Notas": f"Solicitud #{sol_id} ({sol['_email']})" if sol["_email"] else f"Solicitud #{sol_id}"
                            }])
                            st.session_state.df_demo = pd.concat([df, nuevo_reg], ignore_index=True)
                            st.session_state.req_meta[sol_id] = {"estado": "Aceptada", "fecha_respuesta": datetime.now()}
                            st.rerun()

                    tipo_correo_sol, mejor_vent_sol = "SI", None
                else:
                    st.error(
                        f"### {T[lang]['ev_no_title']}\n" +
                        T[lang]["ev_no_body"].format(
                            start=fmt_fecha_larga(s_fing, lang),
                            end=fmt_fecha_larga(s_fterm, lang)
                        )
                    )
                    df_conf = pd.DataFrame([
                        {
                            T[lang]["col_conflict_course"]: nombre_grupo(c["Grupo"], lang),
                            T[lang]["col_from"]: fmt_fecha_corta(c["Desde"], lang),
                            T[lang]["col_to"]: fmt_fecha_corta(c["Hasta"], lang),
                            T[lang]["col_conflict_days"]: (c["Hasta"] - c["Desde"]).days + 1,
                            T[lang]["col_situation"]: T[lang]["sit_out_age"] if c["Grupo"] not in GROUP_KEYS else f"{T[lang]['sit_full']} ({c['Max_Ocupados']}/{CAPACIDAD_MAX})"
                        }
                        for c in conflictos
                    ])
                    st.dataframe(df_conf, hide_index=True, use_container_width=True)

                    ventanas_utiles = [v for v in ventanas_disp if v["Dias"] >= 15]
                    if ventanas_utiles:
                        mejor_vent_sol = max(ventanas_utiles, key=lambda x: x["Dias"])
                        st.warning(
                            T[lang]["ev_alt_rec"].format(
                                start=fmt_fecha_larga(mejor_vent_sol["Desde"], lang),
                                end=fmt_fecha_larga(mejor_vent_sol["Hasta"], lang),
                                days=mejor_vent_sol["Dias"]
                            )
                        )
                        tipo_correo_sol = "ALTERNATIVA"
                    else:
                        st.info(T[lang]["ev_no_windows"])
                        tipo_correo_sol, mejor_vent_sol = "ESPERA", None

                # Correo sugerido para la solicitud seleccionada
                cm1, cm2 = st.columns([2.5, 1.2], vertical_alignment="center")
                with cm1:
                    st.markdown(f"**{T[lang]['email_header']}**")
                with cm2:
                    mail_ch_sol = st.radio(
                        T[lang]["email_lang_label"],
                        ["Español", "English"],
                        index=0 if lang == "ES" else 1,
                        horizontal=True,
                        key=f"mail_lang_sol_{sol_id}"
                    )
                mail_l_sol = "ES" if mail_ch_sol == "Español" else "EN"
                correo_sol = redactar_correo(
                    tipo_correo_sol, s_fing, s_fterm, mail_l_sol, mejor_vent_sol,
                    nombre_nino=sol[T[lang]["req_col_child"]],
                    nombre_apoderado=sol["_apoderado"]
                )
                st.code(correo_sol, language=None)

# ==============================================================================
# PESTAÑA 2: EVALUAR SOLICITUD MANUAL
# ==============================================================================
with tab_eval:
    st.subheader(T[lang]["ev_title"])
    st.caption(T[lang]["ev_caption"])

    c1, c2, c3, c4 = st.columns([1.2, 1.2, 1.2, 1.2])
    with c1:
        ev_fnac = st.date_input(T[lang]["ev_dob"], value=date.today() - timedelta(days=450), min_value=date(2018, 1, 1), key="ev_fnac")
    with c2:
        ev_fing = st.date_input(T[lang]["ev_start"], value=date.today() + timedelta(days=15), key="ev_fing")
    with c3:
        ev_auto5 = st.checkbox(T[lang]["ev_auto5"], value=False, key="ev_auto5")
        ev_fterm_default = sumar_5_anos(ev_fnac) if ev_auto5 else (date.today() + timedelta(days=270))
        ev_fterm = st.date_input(T[lang]["ev_end"], value=ev_fterm_default, disabled=ev_auto5, key="ev_fterm")
        if ev_auto5:
            ev_fterm = sumar_5_anos(ev_fnac)
    with c4:
        st.write("")
        st.write("")
        edad_ing = calcular_edad_meses(ev_fnac, ev_fing)
        grp_ing = nombre_grupo(grupo_key_por_edad(ev_fnac, ev_fing), lang)
        st.info(f"{T[lang]['ev_age_label']}\n**{edad_ing} {T[lang]['months']}** ({grp_ing})")

    if ev_fterm < ev_fing:
        st.error(T[lang]["ev_date_err"])
    else:
        recorrido, conflictos, ventanas_disp = evaluar_solicitud_rango(df, ev_fnac, ev_fing, ev_fterm)
        st.divider()

        if not conflictos:
            st.success(
                f"### {T[lang]['ev_yes_title']}\n" +
                T[lang]["ev_yes_body"].format(
                    start=fmt_fecha_larga(ev_fing, lang),
                    end=fmt_fecha_larga(ev_fterm, lang)
                )
            )
            st.markdown(T[lang]["ev_path_title"])
            df_rec = pd.DataFrame([
                {
                    T[lang]["col_course"]: nombre_grupo(r["Grupo"], lang),
                    T[lang]["col_from"]: fmt_fecha_corta(r["Desde"], lang),
                    T[lang]["col_to"]: fmt_fecha_corta(r["Hasta"], lang),
                    T[lang]["col_max_occ"]: f"{r['Max_Con_Postulante']}/{CAPACIDAD_MAX}"
                }
                for r in recorrido
            ])
            st.dataframe(df_rec, hide_index=True, use_container_width=True)

            with st.expander(T[lang]["ev_quick_enroll"]):
                with st.form("form_matricula_rapida", clear_on_submit=True):
                    r_nom = st.text_input(T[lang]["ev_full_name"])
                    r_notas = st.text_input(T[lang]["ev_notes_opt"])
                    if st.form_submit_button(T[lang]["ev_confirm_btn"], type="primary"):
                        if not r_nom.strip():
                            st.error(T[lang]["ev_name_req"])
                        else:
                            nuevo_id = int(df["ID"].max()) + 1 if not df.empty else 1
                            nuevo_reg = pd.DataFrame([{
                                "ID": nuevo_id, "Nombre": r_nom.strip(),
                                "Fecha_Nacimiento": ev_fnac, "Fecha_Ingreso": ev_fing,
                                "Fecha_Termino": ev_fterm, "Estado": "Activo", "Notas": r_notas.strip()
                            }])
                            st.session_state.df_demo = pd.concat([df, nuevo_reg], ignore_index=True)
                            st.rerun()
            tipo_correo, mejor_ventana = "SI", None
        else:
            st.error(
                f"### {T[lang]['ev_no_title']}\n" +
                T[lang]["ev_no_body"].format(
                    start=fmt_fecha_larga(ev_fing, lang),
                    end=fmt_fecha_larga(ev_fterm, lang)
                )
            )
            df_conf = pd.DataFrame([
                {
                    T[lang]["col_conflict_course"]: nombre_grupo(c["Grupo"], lang),
                    T[lang]["col_from"]: fmt_fecha_corta(c["Desde"], lang),
                    T[lang]["col_to"]: fmt_fecha_corta(c["Hasta"], lang),
                    T[lang]["col_conflict_days"]: (c["Hasta"] - c["Desde"]).days + 1,
                    T[lang]["col_situation"]: T[lang]["sit_out_age"] if c["Grupo"] not in GROUP_KEYS else f"{T[lang]['sit_full']} ({c['Max_Ocupados']}/{CAPACIDAD_MAX})"
                }
                for c in conflictos
            ])
            st.dataframe(df_conf, hide_index=True, use_container_width=True)

            st.subheader(T[lang]["ev_alt_title"])
            ventanas_utiles = [v for v in ventanas_disp if v["Dias"] >= 15]
            if ventanas_utiles:
                mejor_ventana = max(ventanas_utiles, key=lambda x: x["Dias"])
                st.warning(
                    T[lang]["ev_alt_rec"].format(
                        start=fmt_fecha_larga(mejor_ventana["Desde"], lang),
                        end=fmt_fecha_larga(mejor_ventana["Hasta"], lang),
                        days=mejor_ventana["Dias"]
                    )
                )
                if len(ventanas_utiles) > 1:
                    with st.expander(T[lang]["ev_all_windows"]):
                        df_vent = pd.DataFrame([
                            {
                                T[lang]["col_avail_from"]: fmt_fecha_corta(v["Desde"], lang),
                                T[lang]["col_to"]: fmt_fecha_corta(v["Hasta"], lang),
                                T[lang]["col_duration"]: v["Dias"]
                            }
                            for v in ventanas_utiles
                        ])
                        st.dataframe(df_vent, hide_index=True, use_container_width=True)
                tipo_correo = "ALTERNATIVA"
            else:
                st.info(T[lang]["ev_no_windows"])
                tipo_correo, mejor_ventana = "ESPERA", None

        st.divider()
        cm1, cm2 = st.columns([2.5, 1.2], vertical_alignment="center")
        with cm1:
            st.markdown(f"**{T[lang]['email_header']}**")
        with cm2:
            mail_choice = st.radio(
                T[lang]["email_lang_label"],
                ["Español", "English"],
                index=0 if lang == "ES" else 1,
                horizontal=True,
                key="mail_lang_selector"
            )
        mail_lang = "ES" if mail_choice == "Español" else "EN"
        st.code(redactar_correo(tipo_correo, ev_fing, ev_fterm, mail_lang, mejor_ventana), language=None)

# ==============================================================================
# PESTAÑA 3: LÍNEA DE TIEMPO VISUAL
# ==============================================================================
with tab_timeline:
    c_ctrl1, c_ctrl2, c_ctrl3 = st.columns([1.2, 1.2, 2])
    with c_ctrl1:
        fecha_inicio = st.date_input(T[lang]["tl_start"], value=date(date.today().year, date.today().month, 1))
    with c_ctrl2:
        horizonte = st.slider(T[lang]["tl_horizon"], min_value=6, max_value=24, value=12, step=1)
    with c_ctrl3:
        mostrar_texto = st.radio(
            T[lang]["tl_text_mode"],
            [T[lang]["tl_opt_free"], T[lang]["tl_opt_occ"]],
            horizontal=True
        )

    st.markdown(f"""
    <div class="legend-box">
        <strong>{T[lang]['legend_title']}</strong>
        <div class="legend-item"><span class="legend-dot" style="background:#27AE60;"></span> {T[lang]['leg_full']}</div>
        <div class="legend-item"><span class="legend-dot" style="background:#D4AC0D;"></span> {T[lang]['leg_few']}</div>
        <div class="legend-item"><span class="legend-dot" style="background:#E67E22;"></span> {T[lang]['leg_mid']}</div>
        <div class="legend-item"><span class="legend-dot" style="background:#E74C3C;"></span> {T[lang]['leg_crit']}</div>
    </div>
    """, unsafe_allow_html=True)

    fechas_meses, etiquetas_meses = [], []
    for i in range(horizonte):
        m = (fecha_inicio.month + i - 1) % 12 + 1
        a = fecha_inicio.year + (fecha_inicio.month + i - 1) // 12
        fechas_meses.append(date(a, m, 1))
        etiquetas_meses.append(f"{MESES_CORTO[lang][m]} {str(a)[2:]}")

    z_matrix, text_matrix, hover_matrix, registros_resumen = [], [], [], []
    y_labels = [GROUP_LABELS[lang][gk] for gk in GROUP_KEYS]

    for gkey in GROUP_KEYS:
        g_nom = GROUP_LABELS[lang][gkey]
        fila_z, fila_txt, fila_hover = [], [], []
        for f_eval, etiq in zip(fechas_meses, etiquetas_meses):
            grupos_mes = df.apply(lambda r: evaluar_grupo_key(r, f_eval), axis=1)
            ninos = df[grupos_mes == gkey]
            ocupados = len(ninos)
            libres = CAPACIDAD_MAX - ocupados
            cod, estado_txt, _ = clasificar_ocupacion(ocupados, lang)

            fila_z.append(cod)
            if mostrar_texto == T[lang]["tl_opt_free"]:
                if libres == 0:
                    celda = T[lang]["cell_full"]
                elif libres < 0:
                    celda = f"+{abs(libres)} {T[lang]['cell_excess']}"
                else:
                    suf = T[lang]["cell_free_one"] if libres == 1 else T[lang]["cell_free_many"]
                    celda = f"{libres} {suf}"
            else:
                celda = f"{ocupados}/{CAPACIDAD_MAX}"
            fila_txt.append(celda)

            lista_nombres = "<br>• ".join(ninos["Nombre"].tolist()) if ocupados > 0 else T[lang]["hover_none"]
            fila_hover.append(
                f"<b>{g_nom} — {etiq}</b><br>"
                f"{T[lang]['hover_status']}: {estado_txt}<br>"
                f"{T[lang]['hover_occ']}: {ocupados}/{CAPACIDAD_MAX} | {T[lang]['hover_free']}: {max(libres, 0)}<br><br>"
                f"<b>{T[lang]['hover_students']}:</b><br>• {lista_nombres}"
            )
            registros_resumen.append({
                T[lang]["col_month"]: etiq,
                T[lang]["col_course"]: g_nom,
                T[lang]["col_active_kids"]: ocupados,
                T[lang]["col_free_spots"]: max(libres, 0)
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
        z=z_matrix, x=etiquetas_meses, y=y_labels,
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
        criticos = df_resumen[df_resumen[T[lang]["col_active_kids"]] <= 3]
        if not criticos.empty:
            st.warning(T[lang]["warn_crit"].format(n=len(criticos)))
            with st.expander(T[lang]["exp_crit"]):
                st.dataframe(criticos, hide_index=True, use_container_width=True)
        else:
            st.success(T[lang]["ok_crit"])
    with col_b:
        sobrecupos = df_resumen[df_resumen[T[lang]["col_active_kids"]] > CAPACIDAD_MAX]
        if not sobrecupos.empty:
            st.error(T[lang]["err_over"].format(n=len(sobrecupos)))
            with st.expander(T[lang]["exp_over"]):
                st.dataframe(sobrecupos[[T[lang]["col_month"], T[lang]["col_course"], T[lang]["col_active_kids"]]], hide_index=True, use_container_width=True)
        else:
            st.info(T[lang]["ok_over"])

    with st.expander(T[lang]["early_exp_title"].format(n=len(df_retiros), tot=total_activos_base, pct=tasa_retiro)):
        if df_retiros.empty:
            st.caption(T[lang]["early_none"])
        else:
            tabla_ret = pd.DataFrame([
                {
                    T[lang]["col_name"]: r["Nombre"],
                    T[lang]["col_course"]: nombre_grupo(evaluar_grupo_key(r, hoy), lang),
                    T[lang]["col_early_end"]: fmt_fecha_corta(r["Fecha_Termino"], lang),
                    T[lang]["col_nat_grad"]: fmt_fecha_corta(r["Egreso_Natural"], lang),
                    T[lang]["col_notes"]: r["Notas"]
                }
                for _, r in df_retiros.iterrows()
            ])
            st.dataframe(tabla_ret, hide_index=True, use_container_width=True)

# ==============================================================================
# PESTAÑA 4: DETALLE POR FECHA
# ==============================================================================
with tab_diario:
    col_f, _ = st.columns([1.2, 3])
    with col_f:
        fecha_sim = st.date_input(T[lang]["day_pick"], value=date.today(), key="fecha_diario")

    df_sim = df.copy()
    df_sim["Grupo_Key"] = df_sim.apply(lambda r: evaluar_grupo_key(r, fecha_sim), axis=1)
    df_sim["Edad_Meses"] = df_sim["Fecha_Nacimiento"].apply(lambda d: calcular_edad_meses(d, fecha_sim))

    cols = st.columns(4)
    for i, gkey in enumerate(GROUP_KEYS):
        g_nom = GROUP_LABELS[lang][gkey]
        sub = df_sim[df_sim["Grupo_Key"] == gkey]
        ocupados = len(sub)
        libres = CAPACIDAD_MAX - ocupados
        _, estado_txt, color_hex = clasificar_ocupacion(ocupados, lang)

        with cols[i]:
            sub_txt = T[lang]["day_no_spots"] if libres <= 0 else T[lang]["day_spots_avail"].format(n=libres)
            st.markdown(f"""
            <div class="metric-card" style="border-top: 4px solid {color_hex};">
                <div style="font-weight:700; font-size:1rem; margin-bottom:6px;">{g_nom}</div>
                <div style="font-size:1.8rem; font-weight:800;">{ocupados} / {CAPACIDAD_MAX}</div>
                <div style="margin: 6px 0 8px 0;">
                    <span class="badge" style="background-color:{color_hex};">{estado_txt}</span>
                </div>
                <div style="font-size:0.88rem; opacity:0.85;">{sub_txt}</div>
            </div>
            """, unsafe_allow_html=True)
            st.progress(min(ocupados / CAPACIDAD_MAX, 1.0))

            with st.expander(T[lang]["day_see_kids"].format(n=ocupados)):
                if ocupados > 0:
                    vista = sub[["Nombre", "Edad_Meses", "Notas"]].copy()
                    unit_y = "y" if lang == "EN" else "a"
                    vista["Edad"] = vista["Edad_Meses"].apply(lambda m: f"{m // 12}{unit_y} {m % 12}m")
                    vista = vista.rename(columns={"Nombre": T[lang]["col_name"], "Edad": T[lang]["col_age"], "Notas": T[lang]["col_notes"]})
                    st.dataframe(vista[[T[lang]["col_name"], T[lang]["col_age"], T[lang]["col_notes"]]], hide_index=True, use_container_width=True)
                else:
                    st.caption(T[lang]["day_empty"])

# ==============================================================================
# PESTAÑA 5: GESTIONAR ALUMNOS
# ==============================================================================
with tab_alumnos:
    col_add, col_edit = st.columns([1, 1.2], gap="large")

    with col_add:
        st.subheader(T[lang]["add_title"])
        with st.form("form_nuevo", clear_on_submit=True):
            n_nombre = st.text_input(T[lang]["add_name"])
            c1, c2 = st.columns(2)
            with c1:
                n_fnac = st.date_input(T[lang]["add_dob"], value=date(2025, 6, 1), min_value=date(2018, 1, 1))
            with c2:
                n_fing = st.date_input(T[lang]["add_ing"], value=date.today())
            auto_5 = st.checkbox(T[lang]["add_auto5"], value=True)
            n_fterm_manual = st.date_input(T[lang]["add_end_man"], value=sumar_5_anos(date(2025, 6, 1)))
            n_notas = st.text_area(T[lang]["add_notes"], height=70)

            if st.form_submit_button(T[lang]["add_btn"], type="primary", use_container_width=True):
                if not n_nombre.strip():
                    st.error(T[lang]["ev_name_req"])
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
        st.subheader(T[lang]["edit_title"])
        if not df.empty:
            opciones = df.apply(lambda r: f"{r['ID']} - {r['Nombre']} ({r['Estado']})", axis=1).tolist()
            seleccion = st.selectbox(T[lang]["edit_search"], opciones)
            id_sel = int(seleccion.split(" - ")[0])
            fila = df[df["ID"] == id_sel].iloc[0]

            with st.form("form_editar"):
                e_nombre = st.text_input(T[lang]["col_name"], value=fila["Nombre"])
                ec1, ec2, ec3 = st.columns(3)
                with ec1:
                    e_fnac = st.date_input(T[lang]["edit_dob"], value=fila["Fecha_Nacimiento"], min_value=date(2018, 1, 1))
                with ec2:
                    e_fing = st.date_input(T[lang]["edit_ing"], value=fila["Fecha_Ingreso"])
                with ec3:
                    e_fterm = st.date_input(T[lang]["edit_end"], value=fila["Fecha_Termino"])
                e_estado = st.selectbox(T[lang]["edit_status"], ["Activo", "Inactivo"], index=0 if fila["Estado"] == "Activo" else 1)
                e_notas = st.text_area(T[lang]["col_notes"], value=fila["Notas"], height=70)

                b1, b2 = st.columns(2)
                with b1:
                    guardar_btn = st.form_submit_button(T[lang]["edit_save"], type="primary", use_container_width=True)
                with b2:
                    eliminar_btn = st.form_submit_button(T[lang]["edit_del"], use_container_width=True)

            if guardar_btn:
                st.session_state.df_demo.loc[df["ID"] == id_sel, ["Nombre", "Fecha_Nacimiento", "Fecha_Ingreso", "Fecha_Termino", "Estado", "Notas"]] = [
                    e_nombre.strip(), e_fnac, e_fing, e_fterm, e_estado, e_notas.strip()
                ]
                st.rerun()
            if eliminar_btn:
                st.session_state.df_demo = df[df["ID"] != id_sel].reset_index(drop=True)
                st.rerun()

    st.divider()
    st.subheader(T[lang]["base_title"])
    st.dataframe(df, use_container_width=True, hide_index=True)

# ==============================================================================
# PESTAÑA 6: CARGAR / EXPORTAR BASE
# ==============================================================================
with tab_datos:
    col_up, col_down = st.columns([1.3, 1], gap="large")
    with col_up:
        st.subheader(T[lang]["up_title"])
        archivo_subido = st.file_uploader(T[lang]["up_label"], type=["xlsx", "xls", "csv"])
        modo = st.radio(T[lang]["up_action"], [T[lang]["up_replace"], T[lang]["up_append"]], horizontal=True)
        if archivo_subido is not None:
            try:
                df_nuevo = pd.read_csv(archivo_subido) if archivo_subido.name.endswith(".csv") else pd.read_excel(archivo_subido)
                df_val = normalizar_dataframe(df_nuevo)
                st.success(T[lang]["up_ok"].format(n=len(df_val)))
                st.dataframe(df_val.head(6), use_container_width=True, hide_index=True)
                if st.button(T[lang]["up_apply"], type="primary"):
                    if modo == T[lang]["up_replace"]:
                        st.session_state.df_demo = df_val
                    else:
                        comb = pd.concat([df, df_val], ignore_index=True)
                        comb["ID"] = range(1, len(comb) + 1)
                        st.session_state.df_demo = comb
                    st.rerun()
            except Exception as e:
                st.error(f"{T[lang]['up_err']} {e}")

    with col_down:
        st.subheader(T[lang]["down_title"])
        st.download_button(
            T[lang]["down_xlsx"],
            data=exportar_a_excel_bytes(df),
            file_name="demo_mi_palacio.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
        st.download_button(
            T[lang]["down_csv"],
            data=df.to_csv(index=False).encode("utf-8"),
            file_name="demo_mi_palacio.csv",
            mime="text/csv",
            use_container_width=True
        )