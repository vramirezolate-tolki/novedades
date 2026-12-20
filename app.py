import streamlit as st
import requests
from datetime import datetime
import pytz
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import urllib.parse

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(
    page_title="Novedades Operativas",
    page_icon="🚆",
    layout="centered"
)

# Estilos para botones grandes en celular
st.markdown("""
    <style>
    .stButton>button {
        width: 100%;
        height: 3.2em;
        font-weight: bold;
        font-size: 16px;
    }
    .wsp-btn {
        display: block;
        width: 100%;
        background-color: #25D366;
        color: white !important;
        text-align: center;
        padding: 14px;
        border-radius: 8px;
        text-decoration: none;
        font-weight: bold;
        font-size: 17px;
        margin-top: 10px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.2);
    }
    </style>
""", unsafe_allow_html=True)

# --- LISTAS DE CORREOS POR CATEGORÍA ---
# Edita aquí los correos reales de cada lista
LISTAS_CORREOS = {
    "Locomotora": [
        "mantencion.loco@empresa.cl",
        "jefe.operaciones@empresa.cl",
        "cgo@empresa.cl"
    ],
    "Carro": [
        "mantencion.carros@empresa.cl",
        "jefe.operaciones@empresa.cl"
    ],
    "Vía / Infraestructura": [
        "via.obras@empresa.cl",
        "trafico@empresa.cl",
        "jefe.operaciones@empresa.cl"
    ],
    "Operación Patio / Puerto": [
        "jefe.operaciones@empresa.cl",
        "cgo@empresa.cl"
    ]
}

# --- FUNCIÓN ENVÍO DE CORREO ---
def enviar_correo(destinatarios, asunto, cuerpo_html):
    remitente = st.secrets["email"]["usuario"]
    password = st.secrets["email"]["password"]
    smtp_server = st.secrets["email"]["smtp_server"]
    smtp_port = int(st.secrets["email"]["smtp_port"])

    msg = MIMEMultipart("alternative")
    msg["Subject"] = asunto
    msg["From"] = f"Reporte Novedades Ferroviarias <{remitente}>"
    msg["To"] = ", ".join(destinatarios)
    msg.attach(MIMEText(cuerpo_html, "html"))

    with smtplib.SMTP(smtp_server, smtp_port) as server:
        server.starttls()
        server.login(remitente, password)
        server.sendmail(remitente, destinatarios, msg.as_string())

# --- INTERFAZ PRINCIPAL ---
st.title("🚆 Reporte de Novedades")
st.caption("Registro oficial en bitácora y notificación automática")

with st.form("form_novedad", clear_on_submit=False):
    col1, col2 = st.columns(2)
    with col1:
        reporta = st.text_input("Reportado por *", placeholder="Ej: V. Ramírez")
    with col2:
        severidad = st.selectbox("Severidad *", [
            "🟡 Operativa (Con restricción)",
            "🔴 Crítica (Detención)",
            "🟢 Menor / Informativa"
        ])

    categoria = st.selectbox("Categoría *", list(LISTAS_CORREOS.keys()))

    col3, col4 = st.columns(2)
    with col3:
        ubicacion = st.selectbox("Ubicación / Patio *", [
            "Puerto Lirquén", "Puerto Coronel", "SVTI",
            "Patio Talcahuano", "Corredor Sur", "Otro"
        ])
    with col4:
        equipo = st.text_input("N° Equipo / Vía *", placeholder="Ej: Loco D-23XX / Carro / Vía 2")

    descripcion = st.text_area(
        "Detalle de la novedad *",
        placeholder="Describa brevemente la falla, síntoma y estado actual...",
        height=110
    )

    enviado = st.form_submit_button("🚨 REGISTRAR Y NOTIFICAR")

# --- PROCESAMIENTO AL ENVIAR ---
if enviado:
    if not reporta.strip() or not equipo.strip() or not descripcion.strip():
        st.warning("⚠️ Por favor completa todos los campos obligatorios (*).")
    else:
        with st.spinner("Registrando en bitácora y enviando correos..."):
            # 1. Generar Folio y Hora Chile
            tz_chile = pytz.timezone("America/Santiago")
            ahora = datetime.now(tz_chile)
            fecha_str = ahora.strftime("%d/%m/%Y %H:%M")
            folio = f"NOV-{ahora.strftime('%Y%m%d-%H%M%S')}"

            lista_correos = LISTAS_CORREOS[categoria]

            # 2. Guardar en Google Sheets via Apps Script
            payload = {
                "folio": folio,
                "fecha": fecha_str,
                "reporta": reporta.strip(),
                "categoria": categoria,
                "ubicacion": ubicacion,
                "equipo": equipo.strip(),
                "severidad": severidad,
                "descripcion": descripcion.strip(),
                "notificados": ", ".join(lista_correos)
            }

            sheet_ok = False
            try:
                url_script = st.secrets["apps_script"]["url"]
                resp = requests.post(url_script, json=payload, timeout=15)
                if resp.status_code == 200:
                    sheet_ok = True
                else:
                    st.error(f"Error al guardar en planilla (HTTP {resp.status_code}): {resp.text}")
            except Exception as e:
                st.error(f"No se pudo conectar con Google Sheets: {e}")

            # 3. Armar y enviar correo HTML
            asunto = f"[{folio}] {severidad[:2]} {categoria.upper()} - {equipo.strip()} ({ubicacion})"
            cuerpo_html = f"""
            <div style="font-family: Arial, sans-serif; max-width: 600px; border: 1px solid #ddd; border-radius: 8px; overflow: hidden;">
                <div style="background-color: #1B365D; color: white; padding: 15px;">
                    <h2 style="margin: 0;">REPORTE DE NOVEDAD OPERATIVA</h2>
                    <p style="margin: 5px 0 0 0; font-size: 14px;">Folio Oficial: <strong>{folio}</strong> | Fecha: {fecha_str} hrs</p>
                </div>
                <div style="padding: 20px; background-color: #f9f9f9;">
                    <table style="width: 100%; border-collapse: collapse;">
                        <tr><td style="padding: 8px; font-weight: bold; width: 35%;">Categoría:</td><td style="padding: 8px;">{categoria}</td></tr>
                        <tr><td style="padding: 8px; font-weight: bold;">Severidad:</td><td style="padding: 8px;">{severidad}</td></tr>
                        <tr><td style="padding: 8px; font-weight: bold;">Ubicación:</td><td style="padding: 8px;">{ubicacion}</td></tr>
                        <tr><td style="padding: 8px; font-weight: bold;">Equipo / Vía:</td><td style="padding: 8px;">{equipo.strip()}</td></tr>
                        <tr><td style="padding: 8px; font-weight: bold;">Reportado por:</td><td style="padding: 8px;">{reporta.strip()}</td></tr>
                    </table>
                    <div style="margin-top: 15px; padding: 12px; background-color: white; border-left: 4px solid #D9534F;">
                        <strong>Detalle del evento:</strong><br>
                        {descripcion.strip()}
                    </div>
                </div>
                <div style="background-color: #eee; padding: 10px; font-size: 11px; color: #555; text-align: center;">
                    Registro almacenado automáticamente en Bitácora Central de Operaciones.
                </div>
            </div>
            """

            correo_ok = False
            try:
                enviar_correo(lista_correos, asunto, cuerpo_html)
                correo_ok = True
            except Exception as e:
                st.error(f"Se procesó el folio {folio}, pero falló el envío de correo: {e}")

            # 4. Generar mensaje de WhatsApp
            texto_wsp = (
                f"🚨 *REPORTE DE NOVEDAD {folio}*\n"
                f"• *Categoría:* {categoria}\n"
                f"• *Severidad:* {severidad}\n"
                f"• *Fecha/Hora:* {fecha_str} hrs\n"
                f"• *Lugar:* {ubicacion}\n"
                f"• *Equipo/Vía:* {equipo.strip()}\n"
                f"• *Detalle:* {descripcion.strip()}\n"
                f"• *Reporta:* {reporta.strip()}\n\n"
                f"✅ _Registrado en Bitácora. Correo formal enviado a lista de {categoria}._"
            )
            url_wsp = f"https://api.whatsapp.com/send?text={urllib.parse.quote(texto_wsp)}"

            # 5. Confirmación en pantalla
            if sheet_ok:
                st.success(f"✅ Folio **{folio}** guardado en bitácora.")
            if correo_ok:
                st.info(f"📧 Correo enviado a: {', '.join(lista_correos)}")

            st.markdown(
                f'<a href="{url_wsp}" target="_blank" class="wsp-btn">📲 ENVIAR POR WHATSAPP AHORA</a>',
                unsafe_allow_html=True
            )

            with st.expander("Ver texto generado (para copiar manual)"):
                st.code(texto_wsp, language="markdown")