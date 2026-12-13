import os
import datetime
import locale
import json
import urllib.request
import urllib.error
import getpass as getpass_module
import socket
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib import colors

from urbe_login import login

try:
    locale.setlocale(locale.LC_TIME, "es_ES.UTF-8")
except locale.Error:
    try:
        locale.setlocale(locale.LC_TIME, "Spanish_Spain.1252") 
    except locale.Error:
        pass


BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _ruta_base(nombre_archivo):
    if os.path.isabs(nombre_archivo):
        return nombre_archivo
    return os.path.join(BASE_DIR, nombre_archivo)


def obtener_carrera(persona):
    """Obtiene el nombre de carrera del perfil cuando la API lo incluye."""
    for clave in ("nombreCarrera", "carrera", "nombreCarreraActual", "programa"):
        valor = persona.get(clave)
        if isinstance(valor, str) and valor.strip():
            return valor.strip()
    carrera = persona.get("carreraActual")
    if isinstance(carrera, dict):
        for clave in ("nombre", "descripcion", "descripcionCarrera"):
            valor = carrera.get(clave)
            if isinstance(valor, str) and valor.strip():
                return valor.strip()
    return "DISEÑO GRÁFICO"

def obtener_datos_con_token(cedula_busqueda, auth_token):
    """Realiza una petición GET a la API protegida usando el token JWT."""
    url = f"https://cloud.urbe.edu/preinscription/api/person/preinscription?identificacion={cedula_busqueda}&tipoIdentificacion=C"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Gecko/20100101 Firefox/152.0",
        "Accept": "application/json",
        "Authorization": auth_token
    }
    
    req = urllib.request.Request(url, headers=headers, method="GET")
    
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("person", {})
    except Exception as e:
        print(f"Error al consultar la API de datos: {e}")
        return None

def descargar_foto_urbe(id_persona, auth_token, ruta_salida="foto.jpg"):
    url = f"https://cloud.urbe.edu/web/v1/core/person/photo/{id_persona}"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Gecko/20100101 Firefox/152.0",
        "Accept": "image/avif,image/webp,image/png,image/jpeg,*/*",
        "Authorization": auth_token
    }
    
    req = urllib.request.Request(url, headers=headers, method="GET")
    
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            contenido = resp.read()
            if contenido.startswith(b"{") or len(contenido) < 500:
                print("El servidor no devolvió una imagen válida.")
                return False
                
            with open(ruta_salida, "wb") as f:
                f.write(contenido)
            print(f"Foto descargada exitosamente como '{ruta_salida}'")
            return True
    except urllib.error.HTTPError as e:
        print(f"No se pudo descargar la foto (HTTP {e.code}: {e.reason}). Se usará el recuadro por defecto.")
        return False
    except Exception as e:
        print(f"Error al descargar la foto: {e}")
        return False


def crear_carnet(nombre, cedula, carrera, auxiliar, fecha, ruta_foto="foto.jpg", archivo_salida="carnet.pdf"):
    ruta_foto = _ruta_base(ruta_foto)
    archivo_salida = _ruta_base(archivo_salida)
    ancho = 100 * mm
    alto = 55 * mm
    
    c = canvas.Canvas(archivo_salida, pagesize=(ancho, alto))
    
    # --- 1. LOGO Y ENCABEZADO SUPERIOR IZQUIERDO ---
    logo_x = 6 * mm
    logo_y = alto - 15 * mm
    logo_ancho = 11 * mm
    logo_alto = 11 * mm
    ruta_logo = _ruta_base("logo.jpeg")

    if os.path.exists(ruta_logo):
        c.drawImage(ruta_logo, logo_x, logo_y, width=logo_ancho, height=logo_alto, preserveAspectRatio=True, mask='auto')
    else:
        c.setStrokeColor(colors.HexColor("#CBD5E0"))
        c.setLineWidth(0.5)
        c.rect(logo_x, logo_y, logo_ancho, logo_alto, fill=0, stroke=1)
        c.setFont("Helvetica", 5)
        c.setFillColor(colors.gray)
        c.drawCentredString(logo_x + (logo_ancho / 2), logo_y + (logo_alto / 2), "LOGO")

    c.setFillColor(colors.HexColor("#1A202C"))
    c.setFont("Times-Bold", 11)
    c.drawString(18.5 * mm, alto - 9 * mm, "UNIVERSIDAD")
        
    c.setFont("Times-Roman", 7)
    c.drawString(18.5 * mm, alto - 13 * mm, "Privada dr. Rafael Belloso")
        
    c.setFont("Helvetica", 4.5)
    c.drawString(35 * mm, alto - 15.8 * mm, "J07034507-1")

    # --- 2. FONDO REDONDEADO Y BLOQUE DE AUTORIZACIÓN ---
    cuadro_ancho = 35 * mm
    cuadro_alto = 28 * mm
    cuadro_x = 7 * mm
    cuadro_y = 6 * mm
    centro_cuadro_x = cuadro_x + (cuadro_ancho / 2)

    c.setStrokeColor(colors.HexColor("#E2E8F0"))
    c.setFillColor(colors.HexColor("#E2E8F0"))
    c.setLineWidth(0.5)
    c.roundRect(cuadro_x, cuadro_y, cuadro_ancho, cuadro_alto, radius=2.5 * mm, stroke=1, fill=1)

    c.setFillColor(colors.HexColor("#1A202C"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawCentredString(centro_cuadro_x, cuadro_y + 24 * mm, "AUTORIZACIÓN")
    
    c.setFont("Helvetica-Bold", 6)
    c.drawCentredString(centro_cuadro_x, cuadro_y + 21 * mm, "PARA ENTRAR A CLASES Nº: 2/2")
    
    c.setFont("Helvetica-Bold", 7)
    c.drawCentredString(centro_cuadro_x, cuadro_y + 16.5 * mm, f"DÍA: {fecha.upper()}")
    
    c.setFont("Helvetica-Bold", 6.5)
    c.drawCentredString(centro_cuadro_x, cuadro_y + 4 * mm, "AUTORIZADO POR:")
    c.setFont("Helvetica-Bold", 6.5)
    c.drawCentredString(centro_cuadro_x, cuadro_y + 1.5 * mm, auxiliar.upper())

    # --- 3. FOTO DEL ESTUDIANTE ---
    foto_ancho = 27 * mm
    foto_alto = 31 * mm
    foto_x = ancho - foto_ancho - 8 * mm
    foto_y = alto - foto_alto - 5 * mm
    
    if os.path.exists(ruta_foto):
        c.drawImage(ruta_foto, foto_x, foto_y, width=foto_ancho, height=foto_alto, preserveAspectRatio=True, mask='auto')
    else:
        c.setStrokeColor(colors.HexColor("#CBD5E0"))
        c.setLineWidth(0.5)
        c.rect(foto_x, foto_y, foto_ancho, foto_alto, fill=0, stroke=1)
        c.setFont("Helvetica", 6)
        c.setFillColor(colors.gray)
        c.drawCentredString(foto_x + (foto_ancho / 2), foto_y + (foto_alto / 2), "FOTO")

    # --- 4. DATOS DEL ESTUDIANTE ---
    borde_derecho = ancho - 8 * mm
    c.setFillColor(colors.HexColor("#1A202C"))
    
    c.setFont("Helvetica-Bold", 8)
    c.drawRightString(borde_derecho, 14.5 * mm, nombre.upper())
    
    c.setFont("Helvetica-Bold", 8)
    c.drawRightString(borde_derecho, 10.5 * mm, f"C.I.: {cedula}")
    
    c.setFont("Helvetica-Bold", 8.5)
    c.setFillColor(colors.HexColor("#2D3748"))
    c.drawRightString(borde_derecho, 6.5 * mm, carrera.upper())

    c.save()
    print(f"Carnet generado exitosamente: {os.path.abspath(archivo_salida)}")

def main():
    print("=== Generador Automático de Carnet URBE ===")
    usuario = input("Usuario / Cédula: ").strip()
    clave = getpass_module.getpass("Clave: ")
    exito, mensaje, ruta = generar_pase(
        usuario,
        clave,
        archivo_salida="carnet.pdf",
        ruta_foto="foto.jpg",
    )
    print(mensaje)


def generar_pase(usuario, clave, archivo_salida="carnet.pdf", ruta_foto="foto.jpg"):
    """Inicia sesión, consulta los datos y genera el carnet."""
    usuario = usuario.strip()
    if not usuario or not clave:
        return False, "Ingresa la cédula y la clave.", None

    try:
        status, auth_header, _body = login(usuario, clave)
    except urllib.error.URLError as error:
        if isinstance(error.reason, socket.gaierror):
            return (
                False,
                "No se pudo resolver api.urbe.edu (DNS). "
                "Revisa tu conexion/VPN y ejecuta ipconfig /flushdns en Windows.",
                None,
            )
        return False, f"No se pudo conectar con URBE: {error.reason}", None
    except Exception as error:
        return False, f"Error de conexión con URBE: {error}", None
    if status != 200 or not auth_header:
        return False, f"Error en el login (HTTP {status}). Verifica tus credenciales.", None

    persona = obtener_datos_con_token(usuario, auth_header)
    if not persona:
        return False, "No se pudieron obtener los datos de la persona.", None

    id_persona = persona.get("idPersona")
    if id_persona:
        descargar_foto_urbe(
            id_persona,
            auth_header,
            ruta_salida=_ruta_base(ruta_foto),
        )

    p_nombre = persona.get("primerNombre", "")
    s_nombre = persona.get("segundoNombre", "")
    s_nombre = s_nombre[0] if s_nombre else ""
    p_apellido = persona.get("primerApellido", "")
    s_apellido = persona.get("segundoApellido", "")
    s_apellido = s_apellido[0] if s_apellido else ""

    nombre_completo = " ".join(filter(None, [p_nombre, s_nombre, p_apellido, s_apellido]))
    cedula = str(persona.get("identificacion", usuario))
    carrera = obtener_carrera(persona)
    fecha_actual = datetime.datetime.now().strftime("%A %d/%m/%Y")

    try:
        crear_carnet(
            nombre=nombre_completo,
            cedula=cedula,
            carrera=carrera,
            auxiliar="NILXO F. PERAZA M.",
            fecha=fecha_actual,
            ruta_foto=ruta_foto,
            archivo_salida=archivo_salida,
        )
    except Exception as error:
        return False, f"No se pudo generar el carnet: {error}", None
    ruta_salida = _ruta_base(archivo_salida)
    return True, f"Carnet generado correctamente:\n{ruta_salida}", ruta_salida

if __name__ == "__main__":
    main()