import streamlit as st
import json
import os
from datetime import datetime
from PIL import Image
from google import genai
from pydantic import BaseModel
from dotenv import load_dotenv
import gspread
from google.oauth2.service_account import Credentials

load_dotenv()

st.set_page_config(page_title="Asistente JWTG", layout="centered")

class InfoSobre(BaseModel):
    nombre: str
    precio: str
    contenido: str

@st.cache_resource
def conectar_hoja():
    scopes = [
        "https://googleapis.com",
        "https://googleapis.com"
    ]
    try:
        creds_dict = dict(st.secrets["gcp_service_account"])
        creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
    except:
        creds = Credentials.from_service_account_file("credenciales.json", scopes=scopes)
    
    cliente = gspread.authorize(creds)
    return cliente.open("Memoria_JWTG").sheet1

def cargar_sobres():
    try:
        hoja = conectar_hoja()
        registros = hoja.get_all_records()
        registros.reverse()
        return registros
    except Exception as e:
        st.warning(f"Conectando con Google Sheets: {e}")
        return []

def guardar_sobre(nombre, precio, contenido):
    hoja = conectar_hoja()
    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")
    hoja.append_row([fecha, nombre, precio, contenido])

# --- INTERFAZ DE LA WEB ---
st.title("Asistente JWTG + IA")

try:
    api_key = st.secrets["GEMINI_API_KEY"]
except: 
    api_key = os.getenv("GEMINI_API_KEY")

if api_key:
    st.caption("[OK] IA conectada y lista")
else:
    st.error("[Error] Falta configurar GEMINI_API_KEY")

tab_sobres, tab_batalla, tab_fusiones = st.tabs(["Sobres IA", "Batalla", "Fusiones"])

# PESTANA 1: SOBRES CON IA
with tab_sobres:
    st.subheader("Escanear Capturas de Sobre")
    archivos_img = st.file_uploader(
        "Sube una o varias capturas del mismo sobre",
        type=["png", "jpg", "jpeg"],
        accept_multiple_files=True
    )
    
    if archivos_img:
        imagenes = []
        for img in archivos_img:
            im = Image.open(img)
            im.thumbnail((1024, 1024))
            imagenes.append(im)
            
        st.info(f"Listas {len(imagenes)} capturas para analizar.")
        
        cols = st.columns(3)
        for i, im in enumerate(imagenes):
            cols[i % 3].image(im, use_container_width=True)
        
        if st.button("Leer y Guardar con IA", type="primary", use_container_width=True):
            with st.spinner(f"Analizando {len(imagenes)} captura(s)..."):
                try:
                    client = genai.Client(api_key=api_key)
                    prompt = """
                    Analiza estas capturas de un MISMO sobre de Jurassic World: The Game.
                    Combina toda la informacion de las imagenes sin repetir datos y extrae:
                    1. nombre: Nombre exacto del sobre.
                    2. precio: Costo (billetes, dinero, puntos VIP, o 'No visible').
                    3. contenido: Lista completa y resumida de TODOS los dinosaurios, probabilidades y recursos que aparecen entre todas las capturas.
                    """
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=imagenes + [prompt],
                        config={
                            "response_mime_type": "application/json",
                            "response_schema": InfoSobre,
                        },
                    )
                    datos = json.loads(response.text)
                    guardar_sobre(datos["nombre"], datos["precio"], datos["contenido"])
                    st.success(f"Guardado en Google Sheets: {datos['nombre']} ({datos['precio']})")
                except Exception as e:
                    st.error(f"Error al procesar: {e}")

    st.divider()
    st.subheader("Memoria de Sobres")
    busqueda = st.text_input("Buscar sobre, dino o recurso...")
    
    for s in cargar_sobres():
        nom = str(s.get("Nombre", ""))
        cont = str(s.get("Contenido", ""))
        prec = str(s.get("Precio", "N/A"))
        fec = str(s.get("Fecha", ""))
        
        if busqueda.lower() in nom.lower() or busqueda.lower() in cont.lower():
            with st.container(border=True):
                st.markdown(f"**{nom}** -- {prec}")
                st.caption(f"Guardado: {fec}")
                st.write(cont)

# PESTANA 2: BATALLA
with tab_batalla:
    st.subheader("Ventaja de Clase")
    enemigo = st.selectbox("Clase del rival:", ["Carnivoro", "Herbivoro", "Pterosaurio", "Anfibio"])
    ventajas = {
        "Carnivoro": "Usa un ANFIBIO (+50% de dano)",
        "Herbivoro": "Usa un CARNIVORO (+50% de dano)",
        "Pterosaurio": "Usa un HERBIVORO (+50% de dano)",
        "Anfibio": "Usa un PTEROSAURIO (+50% de dano)"
    }
    st.info(ventajas[enemigo])

    st.subheader("Puntos del Rival")
    if "puntos" not in st.session_state:
        st.session_state.puntos = 0
        
    col1, col2, col3 = st.columns(3)
    if col1.button("+1 Turno", use_container_width=True):
        st.session_state.puntos = min(8, st.session_state.puntos + 1)
    if col2.button("-1 Usado", use_container_width=True):
        st.session_state.puntos = max(0, st.session_state.puntos - 1)
    if col3.button("Reset", use_container_width=True):
        st.session_state.puntos = 0
        
    st.metric("Puntos disponibles del rival", st.session_state.puntos)

# PESTANA 3: FUSIONES
with tab_fusiones:
    st.subheader("Calculadora de Hibridos")
    adn_a = st.number_input("ADN por copia - Dino A", min_value=0, step=100, value=1100)
    adn_b = st.number_input("ADN por copia - Dino B", min_value=0, step=100, value=3600)
    horas = st.number_input("Horas incubacion (1 copia)", min_value=0.0, step=0.5, value=12.0)
    listas = st.number_input("Copias ya listas (de 16 totales)", min_value=0, max_value=16, value=2)

    if st.button("Calcular Totales", use_container_width=True):
        faltantes = max(0, 16 - listas)
        adn_total = (adn_a * 7) + (adn_b * 7)
        horas_tot = faltantes * horas
        dias = round(horas_tot / 24, 1)
        st.success(f"""
        - ADN necesario (7 copias c/u): {adn_total:,} ADN
        - Tiempo incubacion ({faltantes} copias): {horas_tot} hrs (~{dias} dias)
        - Fusion: 100% de exito garantizado
        """)

