from flask import Flask, render_template, request, redirect, session, flash, Response
from werkzeug.utils import secure_filename
import mysql.connector
import os
import re
import unicodedata
import uuid
import csv
import io
import logging
from dotenv import load_dotenv
from municipios import ESTADOS_MUNICIPIOS
from prioritarios import MUNICIPIOS_PRIORITARIOS 
from datetime import datetime
from secciones_prioritarias import SECCIONES_PRIORITARIAS 

# -------------------------------
# CONFIGURACIÓN INICIAL
# -------------------------------
load_dotenv()
DB_HOST = os.getenv("DB_HOST")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME")

logging.basicConfig(level=logging.DEBUG)
app = Flask(__name__)
app.secret_key = os.getenv("SESSION_SECRET", "fallback_secret_key_change_in_production")

UPLOAD_FOLDER = os.path.join(os.getcwd(), 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png','jpg','jpeg','gif'}

# Cargos por comité
cargosPorComite = {
    "CDE": ["PRESIDENTA(E)","SECRETARÍA(O) GENERAL","SECRETARÍA(O) DE ORGANIZACIÓN",
            "SECRETARÍA(O) DE OPERACIÓN POLÍTICA","SECRETARÍA(O) DE ACCIÓN ELECTORAL",
            "SECRETARÍA(O) DE FINANZAS Y ADMINISTRACIÓN","SECRETARÍA(O) JURÍDICA Y DE TRANSPARENCIA",
            "COORDINADORA(OR) DE REGISTRO PARTIDARIO","DELEGADA(O) GENERAL DEL CEN","OTROS"],
    "CM": ["PRESIDENTA(E)","SECRETARÍA(O) GENERAL","SECRETARÍA(O) DE ORGANIZACIÓN",
           "SECRETARÍA(O) DE OPERACIÓN POLÍTICA","SECRETARÍA(O) DE ACCIÓN ELECTORAL",
           "SECRETARÍA(O) DE FINANZAS Y ADMINISTRACIÓN","SECRETARÍA(O) JURÍDICA Y DE TRANSPARENCIA","OTROS"],
    "CS": ["PRESIDENTA(E)","SECRETARÍA(O) DE ORGANIZACIÓN","SECRETARÍA(O) DE ACCIÓN ELECTORAL",
           "SECRETARÍA(O) DE FINANZAS Y ADMINISTRACIÓN","OTROS"]
}
#SECTORES
sectores_lista = [
    ("CNOP", 12),
    ("CTM", 8),
    ("CNC", 3),
    ("PRI.MX", 5),
    ("ONMPRI", 7),
    ("IRH", 4),
    ("MOVIMIENTO TERRITORIAL", 10),
    ("RED JÓVENES X MÉXICO", 9),
    ("FUNDACION COLOSIO", 6),
    ("ORGANIZACIONES ADHERENTES", 2)
]

# -------------------------------
# FUNCIONES AUXILIARES
# -------------------------------
def get_db_connection():
    try:
        return mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )
    except mysql.connector.Error as e:
        logging.error(f"Error conectando a MySQL: {e}")
        return None

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.',1)[1].lower() in ALLOWED_EXTENSIONS

def normalize_filename(text):
    text = unicodedata.normalize('NFKD', text).encode('ascii','ignore').decode('ascii')
    text = re.sub(r'\s+','_',text)
    text = re.sub(r'[^a-zA-Z0-9_]','',text)
    return text.upper()

def sanitize_input(text):
    if not text: return text
    text = re.sub(r'[<>"\';()&+]','',str(text))
    return text.strip()

def borrar_foto(foto_path: None) -> None:
    """
    Borra un archivo de foto si existe.
    
    Args:
        foto_path (Any): puede ser el nombre del archivo o ruta relativa.
    """
    if foto_path:
        # Tomar solo el nombre del archivo por si tiene prefijo de carpeta
        nombre_archivo = os.path.basename(foto_path)
        ruta_completa = os.path.join('static', 'uploads', nombre_archivo)

        if os.path.exists(ruta_completa):
            try:
                os.remove(ruta_completa)
                logging.info(f"Foto eliminada: {ruta_completa}")
            except Exception as e:
                logging.error(f"No se pudo borrar la foto: {e}")

# -------------------------------
# RUTAS
# -------------------------------

@app.route('/')
def home():
    return render_template('login.html')

@app.route('/login', methods=['GET','POST'])
def login():
    error = None
    if request.method=='POST':
        usuario_form = sanitize_input(request.form.get('usuario'))
        contrasena_form = request.form.get('contrasena')
        conexion = get_db_connection()
        if not conexion:
            return render_template('login.html', error="Error de conexión")
        try:
            cursor = conexion.cursor(dictionary=True)
            cursor.execute("SELECT * FROM usuarios WHERE LOWER(usuario)=%s",(usuario_form.lower(),))
            resultado = cursor.fetchone()
            cursor.close()
            if resultado and resultado['contrasena'].strip()==contrasena_form:
                session['usuario'] = resultado['usuario']
                session['usuario_id'] = resultado['id']
                session['estado_asignado'] = resultado['estado_asignado']
                session['es_maestro'] = bool(resultado['es_maestro'])
                flash("✅ Inicio de sesión exitoso","success")
                return redirect('/formulario')
            else:
                error="Usuario o contraseña incorrectos"
        except mysql.connector.Error as e:
            logging.error(f"Error login: {e}")
            error="Error en el sistema"
        finally:
            conexion.close()
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    flash("Has cerrado sesión correctamente","info")
    return redirect('/')

from secciones_prioritarias import SECCIONES_PRIORITARIAS  # <-- tu archivo externo

@app.route('/formulario', methods=['GET','POST'])
def formulario():
    if 'usuario' not in session:
        return redirect('/')

    estado_usuario = session['estado_asignado']
    municipios = ESTADOS_MUNICIPIOS.get(estado_usuario, [])
    sectores = [
        'CNOP','CTM','CNC','PRI.MX','ONMPRI','IRH','MOVIMIENTO TERRITORIAL',
        'RED JÓVENES X MÉXICO','FUNDACION COLOSIO','ORGANIZACIONES ADHERENTES'
    ]
    registros = []

    conexion = get_db_connection()
    if not conexion:
        flash("Error de conexión","error")
        return redirect('/')

    # POST -> guardar
    if request.method == 'POST':
        tipo = request.form.get('tipo_comite')
        cargo = sanitize_input(request.form.get('cargo'))
        otro_cargo = sanitize_input(request.form.get('otroCargo',''))
        if cargo == 'OTROS' and otro_cargo:
            cargo = otro_cargo

        nombre = sanitize_input(request.form.get('nombre'))
        apellido_p = sanitize_input(request.form.get('apellido_p',''))
        apellido_m = sanitize_input(request.form.get('apellido_m',''))
        clave = sanitize_input(request.form.get('clave',''))
        seccion_ine = sanitize_input(request.form.get('seccion_ine',''))
        celular = sanitize_input(request.form.get('celular','')) 
        afiliado = sanitize_input(request.form.get('afiliado',''))
        genero = sanitize_input(request.form.get('genero',''))
        correo = sanitize_input(request.form.get('correo',''))
        calle = sanitize_input(request.form.get('calle',''))
        num_ext = sanitize_input(request.form.get('numero_ext',''))
        colonia = sanitize_input(request.form.get('colonia',''))
        mun_direccion = sanitize_input(request.form.get('municipio_direccion',''))
        cod_p = sanitize_input(request.form.get('codigo_postal',''))
        facebook = sanitize_input(request.form.get('facebook',''))
        instagram = sanitize_input(request.form.get('instagram',''))
        twitter = sanitize_input(request.form.get('twitter',''))
        tiktok = sanitize_input(request.form.get('tiktok',''))
        sector = sanitize_input(request.form.get('sector',''))
        seccion = sanitize_input(request.form.get('seccion',''))
        municipio = sanitize_input(request.form.get('municipio',''))

        # FOTO
        file = request.files.get('foto')
        foto_filename = None
        if file and file.filename != '':
            if allowed_file(file.filename):
                ext = file.filename.rsplit('.', 1)[1].lower()
                nombre_seguro = normalize_filename(f"{estado_usuario}_{nombre}_{cargo}")
                nombre_final = f"{uuid.uuid4().hex[:8]}_{nombre_seguro}.{ext}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], nombre_final)
                file.save(filepath)
                foto_filename = nombre_final
            else:
                flash("Solo se permiten imágenes", "error")
                return redirect(request.url)

        try:
            cursor = conexion.cursor()
            if tipo == 'CDE':
                cursor.execute("""
                    INSERT INTO cde (
                        tipo_comite, estado, cargo, nombre, apellido_p, apellido_m, clave, seccion_ine,
                        celular, afiliado, genero, correo, calle, numero_ext, colonia,
                        municipio_direccion, codigo_postal, facebook, instagram, twitter, tiktok,
                        sector, usuario_id, foto, fecha_registro
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW())
                """, (
                    tipo, estado_usuario, cargo, nombre, apellido_p, apellido_m, clave, seccion_ine,
                    celular, afiliado, genero, correo, calle, num_ext, colonia,
                    mun_direccion, cod_p, facebook, instagram, twitter, tiktok, sector,
                    session['usuario_id'], foto_filename
                ))
                ...
            elif tipo == 'CM':
                cursor.execute("""
                    INSERT INTO cm (
                        tipo_comite, estado, municipio, cargo, nombre, apellido_p, apellido_m, clave, seccion_ine,
                        celular, afiliado, genero, correo, calle, numero_ext, colonia,
                        municipio_direccion, codigo_postal, facebook, instagram, twitter, tiktok,
                        sector, usuario_id, foto, fecha_registro
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW())
                """, (
                    tipo, estado_usuario, municipio, cargo, nombre, apellido_p, apellido_m, clave, seccion_ine,
                    celular, afiliado, genero, correo, calle, num_ext, colonia,
                    mun_direccion, cod_p, facebook, instagram, twitter, tiktok, sector,
                    session['usuario_id'], foto_filename
                ))
            elif tipo == 'CS':
                # Verificar si la sección es prioritaria usando el diccionario externo
                es_prioritaria = 1 if seccion in SECCIONES_PRIORITARIAS.get(estado_usuario, []) else 0

                cursor.execute("""
                    INSERT INTO cs (
                        tipo_comite, estado, cargo, nombre, apellido_p, apellido_m, clave, seccion_ine,
                        celular, afiliado, genero, correo, calle, numero_ext, colonia,
                        municipio_direccion, codigo_postal, facebook, instagram, twitter, tiktok,
                        seccion, prioritaria, usuario_id, foto, fecha_registro
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW())
                """, (
                    tipo, estado_usuario, cargo, nombre, apellido_p, apellido_m, clave, seccion_ine,
                    celular, afiliado, genero, correo, calle, num_ext, colonia,
                    mun_direccion, cod_p, facebook, instagram, twitter, tiktok,
                    seccion, es_prioritaria, session['usuario_id'], foto_filename
                ))

            conexion.commit()
            flash("✅ Registro guardado correctamente","success")
        except mysql.connector.Error as e:
            logging.error(f"Error al guardar registro: {e}")
            flash("❌ Error al guardar registro","error")
        finally:
            cursor.close()

    # GET -> mostrar registros
    try:
        cursor = conexion.cursor(dictionary=True)
        for tipo in ['CDE','CM','CS']:
            tabla = tipo.lower()
            cursor.execute(
                f"SELECT '{tipo}' AS tipo_comite, {tabla}.* FROM {tabla} WHERE usuario_id=%s ORDER BY id DESC",
                (session['usuario_id'],)
            )
            registros += cursor.fetchall()
    except mysql.connector.Error as e:
        logging.error(f"Error al obtener registros: {e}")
    finally:
        conexion.close()

    return render_template(
        'formulario.html',
        sectores=sectores,
        estado=estado_usuario,
        municipios=municipios,
        registros=registros,
        tipoComite='',
        cargosPorComite=cargosPorComite
    )
# -------------------------------
# ELIMINAR
# -------------------------------
@app.route('/eliminar/<tipo>/<int:id>', methods=['GET'])
def eliminar(tipo, id):
                if 'usuario' not in session:
                        return redirect('/')

                conexion = get_db_connection()
                if not conexion:
                        flash("Error de conexión", "error")
                        return redirect('/formulario')

                tabla = tipo.lower()

                try:
                        cursor = conexion.cursor(dictionary=True)

                        # Obtener nombre de la foto del registro
                        cursor.execute(f"SELECT foto FROM {tabla} WHERE id=%s AND usuario_id=%s", (id, session['usuario_id']))
                        registro = cursor.fetchone()

                        if not registro:
                                flash("Registro no encontrado", "error")
                                return redirect('/formulario')

                        # Eliminar foto física si existe
                        borrar_foto(registro['foto'])

                        # Eliminar registro de la base de datos
                        cursor.execute(f"DELETE FROM {tabla} WHERE id=%s AND usuario_id=%s", (id, session['usuario_id']))
                        conexion.commit()
                        flash("✅ Registro eliminado correctamente", "success")

                except mysql.connector.Error as e:
                        logging.error(f"Error eliminar: {e}")
                        flash("❌ Error al eliminar", "error")

                finally:
                        cursor.close()
                        conexion.close()

                return redirect('/formulario')

# -------------------------------
# EDITAR
# -------------------------------
@app.route('/editar/<tipo>/<int:id>', methods=['GET','POST'])
def editar(tipo, id):
        if 'usuario' not in session:
                return redirect('/')
        sectores = ['CNOP','CTM','CNC','PRI.MX','ONMPRI','IRH','MOVIMIENTO TERRITORIAL',
                'RED JÓVENES X MÉXICO','FUNDACION COLOSIO','ORGANIZACIONES ADHERENTES']
        registro = None
        conexion = get_db_connection()
        if not conexion:
                flash("Error de conexión", "error")
                return redirect('/formulario')

        tabla = tipo.lower()

        try:
                cursor = conexion.cursor(dictionary=True)
                cursor.execute(f"SELECT * FROM {tabla} WHERE id=%s AND usuario_id=%s", (id, session['usuario_id']))
                registro = cursor.fetchone()

                if not registro:
                        flash("Registro no encontrado", "error")
                        return redirect('/formulario')

                if request.method == 'POST':
                        # Datos básicos
                    
                        nombre = sanitize_input(request.form.get('nombre'))
                        apellido_p = sanitize_input(request.form.get('apellido_p',''))
                        apellido_m = sanitize_input(request.form.get('apellido_m',''))
                        clave = sanitize_input(request.form.get('clave'))
                        seccion_ine = sanitize_input(request.form.get('seccion_ine',''))
                        celular = sanitize_input(request.form.get('telefono'))
                        afiliado = sanitize_input(request.form.get('afiliado'))
                        genero = sanitize_input(request.form.get('genero',''))
                        correo = sanitize_input(request.form.get('correo'))
                        calle = sanitize_input(request.form.get('calle', ''))
                        num_ext = sanitize_input(request.form.get('numero_ext', ''))
                        colonia = sanitize_input(request.form.get('colonia', ''))
                        mun_direccion = sanitize_input(request.form.get('municipio_direccion', ''))
                        cod_p = sanitize_input(request.form.get('codigo_postal', ''))
                        facebook = sanitize_input(request.form.get('facebook', ''))
                        instagram = sanitize_input(request.form.get('instagram', ''))
                        twitter = sanitize_input(request.form.get('twitter', ''))
                        tiktok = sanitize_input(request.form.get('tiktok', ''))
                        sector = sanitize_input(request.form.get('sector', ''))
                        seccion = sanitize_input(request.form.get('seccion', ''))
                        municipio = sanitize_input(request.form.get('municipio', ''))

                        # Manejo de cargo
                        form_cargo = sanitize_input(request.form.get('cargo', ''))
                        otro_cargo = sanitize_input(request.form.get('otroCargo', ''))
                        if form_cargo == 'OTROS' and otro_cargo:
                                cargo = otro_cargo
                        elif form_cargo:
                                cargo = form_cargo
                        elif otro_cargo:
                                cargo = otro_cargo
                        else:
                                cargo = registro.get('cargo', '')

                        # Manejo de foto
                        file = request.files.get('foto')
                        foto_filename = registro.get('foto')  # por defecto, mantener la actual

                        if file and file.filename != '' and allowed_file(file.filename):
                            # Borrar foto antigua si existe
                            if registro.get('foto'):
                                borrar_foto(registro.get('foto'))

                            # Guardar nueva foto
                            ext = file.filename.rsplit('.', 1)[1].lower()
                            nombre_seguro = normalize_filename(f"{registro['estado']}_{nombre}_{cargo}")
                            nueva_foto = f"{uuid.uuid4().hex[:8]}_{nombre_seguro}.{ext}"
                            ruta_fisica = os.path.join(app.config['UPLOAD_FOLDER'], nueva_foto)
                            file.save(ruta_fisica)

                            # Guardar solo el nombre del archivo en BD
                            foto_filename = nueva_foto


                        # Actualizar según tipo
                        if tipo == 'CDE':
                                cursor.execute("""UPDATE cde SET cargo=%s,nombre=%s,apellido_p=%s,apellido_m=%s,clave=%s,seccion_ine=%s,
                                                  celular=%s,afiliado=%s,genero=%s,correo=%s,calle=%s,numero_ext=%s,colonia=%s,municipio_direccion=%s,
                                                  codigo_postal=%s,facebook=%s,instagram=%s,twitter=%s,tiktok=%s,sector=%s,foto=%s
                                                  WHERE id=%s AND usuario_id=%s""",
                                               (cargo, nombre, apellido_p, apellido_m, clave, seccion_ine, celular, afiliado, genero, correo, calle, num_ext, colonia,
                                                mun_direccion, cod_p, facebook, instagram, twitter, tiktok, sector, foto_filename,
                                                id, session['usuario_id']))
                        elif tipo == 'CM':
                                cursor.execute("""UPDATE cm SET municipio=%s,cargo=%s,nombre=%s,apellido_p=%s,apellido_m=%s,clave=%s,seccion_ine=%s,
                                                  celular=%s,afiliado=%s,genero=%s,correo=%s,calle=%s,numero_ext=%s,colonia=%s,municipio_direccion=%s,
                                                  codigo_postal=%s,facebook=%s,instagram=%s,twitter=%s,tiktok=%s,sector=%s,foto=%s
                                                  WHERE id=%s AND usuario_id=%s""",
                                               (municipio, cargo, nombre, apellido_p, apellido_m, clave, seccion_ine, celular, afiliado, genero, correo, calle, num_ext, colonia,
                                                mun_direccion, cod_p, facebook, instagram, twitter, tiktok, sector, foto_filename,
                                                id, session['usuario_id']))
                        elif tipo == 'CS':
                                cursor.execute("""UPDATE cs SET cargo=%s,nombre=%s,apellido_p=%s,apellido_m=%s,clave=%s,seccion_ine=%s,
                                                  celular=%s,afiliado=%s,genero=%s,correo=%s,calle=%s,numero_ext=%s,colonia=%s,municipio_direccion=%s,
                                                  codigo_postal=%s,facebook=%s,instagram=%s,twitter=%s,tiktok=%s,seccion=%s,foto=%s
                                                  WHERE id=%s AND usuario_id=%s""",
                                               (cargo, nombre, apellido_p, apellido_m, clave, seccion_ine, celular, afiliado, genero, correo, calle, num_ext, colonia,
                                                mun_direccion, cod_p, facebook, instagram, twitter, tiktok, seccion, foto_filename,
                                                id, session['usuario_id']))

                        conexion.commit()
                        flash("✅ Registro actualizado", "success")
                        return redirect('/formulario')

        except Exception as e:
                print("Error en edición:", e)
                flash("Error al actualizar", "error")
        finally:
                cursor.close()
                conexion.close()

        return render_template('editar.html', registro=registro, tipo=tipo, cargosPorComite=cargosPorComite, sectores=sectores)

# -------------------------------
# ESTADÍSTICAS
# -------------------------------
@app.route('/estadisticas')
def estadisticas():
    if 'usuario' not in session:
        return redirect('/')

    es_maestro = session.get('es_maestro', False)
    estado_usuario = session.get('estado_asignado')

    conexion = get_db_connection()

    # Inicializar variables
    total_cde = total_cm = total_cs = 0
    top_municipios = top_estados = []
    ultimos_registros = []
    conteo_contactos = {c: {'con': 0, 'sin': 0} for c in ['correo','facebook','instagram','twitter','tiktok','celular']}
    afiliados = {'si': 0, 'no': 0}
    comites_sector = {'cde': {'con_sector':0,'sin_sector':0}, 'cm':{'con_sector':0,'sin_sector':0}}
    conteo_sectores = []
    registros_municipios_prioritarios = {}
    registros_secciones_prioritarias = []

    try:
        cursor = conexion.cursor(dictionary=True)

        filtro_estado = f"WHERE estado='{estado_usuario}'" if estado_usuario and not es_maestro else ""

        # Totales combinados
        cursor.execute(f"SELECT COUNT(*) AS total FROM cde {filtro_estado}")
        total_cde = cursor.fetchone()['total']
        cursor.execute(f"SELECT COUNT(*) AS total FROM cm {filtro_estado}")
        total_cm = cursor.fetchone()['total']
        cursor.execute(f"SELECT COUNT(*) AS total FROM cs {filtro_estado}")
        total_cs = cursor.fetchone()['total']

        # Contactos y afiliados en CM
        sql_cm = f"""
            SELECT 
                SUM(CASE WHEN correo IS NOT NULL AND correo!='' THEN 1 ELSE 0 END) AS correo_con,
                SUM(CASE WHEN correo IS NULL OR correo='' THEN 1 ELSE 0 END) AS correo_sin,
                SUM(CASE WHEN facebook IS NOT NULL AND facebook!='' THEN 1 ELSE 0 END) AS facebook_con,
                SUM(CASE WHEN facebook IS NULL OR facebook='' THEN 1 ELSE 0 END) AS facebook_sin,
                SUM(CASE WHEN instagram IS NOT NULL AND instagram!='' THEN 1 ELSE 0 END) AS instagram_con,
                SUM(CASE WHEN instagram IS NULL OR instagram='' THEN 1 ELSE 0 END) AS instagram_sin,
                SUM(CASE WHEN twitter IS NOT NULL AND twitter!='' THEN 1 ELSE 0 END) AS twitter_con,
                SUM(CASE WHEN twitter IS NULL OR twitter='' THEN 1 ELSE 0 END) AS twitter_sin,
                SUM(CASE WHEN tiktok IS NOT NULL AND tiktok!='' THEN 1 ELSE 0 END) AS tiktok_con,
                SUM(CASE WHEN tiktok IS NULL OR tiktok='' THEN 1 ELSE 0 END) AS tiktok_sin,
                SUM(CASE WHEN celular IS NOT NULL AND celular!='' THEN 1 ELSE 0 END) AS celular_con,
                SUM(CASE WHEN celular IS NULL OR celular='' THEN 1 ELSE 0 END) AS celular_sin,
                SUM(CASE WHEN afiliado='Sí' THEN 1 ELSE 0 END) AS afiliado_si,
                SUM(CASE WHEN afiliado='No' THEN 1 ELSE 0 END) AS afiliado_no,
                SUM(CASE WHEN sector IS NOT NULL AND sector!='' THEN 1 ELSE 0 END) AS con_sector,
                SUM(CASE WHEN sector IS NULL OR sector='' THEN 1 ELSE 0 END) AS sin_sector
            FROM cm {filtro_estado}
        """
        cursor.execute(sql_cm)
        res_cm = cursor.fetchone()
        for campo in ['correo','facebook','instagram','twitter','tiktok','celular']:
            conteo_contactos[campo]['con'] = res_cm[f"{campo}_con"]
            conteo_contactos[campo]['sin'] = res_cm[f"{campo}_sin"]
        afiliados['si'] = res_cm['afiliado_si']
        afiliados['no'] = res_cm['afiliado_no']
        comites_sector['cm']['con_sector'] = res_cm['con_sector']
        comites_sector['cm']['sin_sector'] = res_cm['sin_sector']

        # CDE con/sin sector
        sql_cde_sector = f"""
            SELECT
                SUM(CASE WHEN sector IS NOT NULL AND sector!='' THEN 1 ELSE 0 END) AS con_sector,
                SUM(CASE WHEN sector IS NULL OR sector='' THEN 1 ELSE 0 END) AS sin_sector
            FROM cde {filtro_estado}
        """
        cursor.execute(sql_cde_sector)
        res_cde = cursor.fetchone()
        comites_sector['cde']['con_sector'] = res_cde['con_sector']
        comites_sector['cde']['sin_sector'] = res_cde['sin_sector']

        # Conteo sectores
        sql = f"SELECT sector, COUNT(*) as total FROM cm {filtro_estado} AND sector IS NOT NULL AND sector != '' GROUP BY sector ORDER BY total DESC"
        cursor.execute(sql)
        conteo_sectores = cursor.fetchall() or []

        # Top Municipios
        sql = f"SELECT municipio, COUNT(*) as total FROM cm {filtro_estado} GROUP BY municipio ORDER BY total DESC LIMIT 10"
        cursor.execute(sql)
        top_municipios = cursor.fetchall() or []

        # Top Estados (solo maestro)
        if es_maestro:
            cursor.execute("SELECT estado, COUNT(*) as total FROM cm GROUP BY estado ORDER BY total DESC LIMIT 10")
            top_estados = cursor.fetchall() or []

        # Municipios prioritarios (CM)
        if estado_usuario in MUNICIPIOS_PRIORITARIOS:
            for municipio in MUNICIPIOS_PRIORITARIOS[estado_usuario]:
                cursor.execute(
                    "SELECT COUNT(*) AS total FROM cm WHERE UPPER(estado) = UPPER(%s) AND UPPER(municipio) = UPPER(%s)",
                    (estado_usuario, municipio)
                )
                registros_municipios_prioritarios[municipio] = cursor.fetchone()['total'] or 0

        # Secciones prioritarias (CS) usando diccionario externo
        cursor.execute(f"SELECT seccion FROM cs {filtro_estado}")
        todos_cs = cursor.fetchall() or []

        if estado_usuario in SECCIONES_PRIORITARIAS:
            secciones_definidas = SECCIONES_PRIORITARIAS[estado_usuario]
            secciones_con_registros = set(row['seccion'] for row in todos_cs if row['seccion'] in secciones_definidas)

            secciones_prioritarias_stats = {
                'total': len(secciones_definidas),
                'registradas': len(secciones_con_registros)
            }
        else:
            secciones_prioritarias_stats = {'total': 0, 'registradas': 0}

        # Últimos 5 registros combinados
        filtro_cde = f"WHERE estado='{estado_usuario}'" if filtro_estado else ""
        filtro_cm = f"WHERE estado='{estado_usuario}'" if filtro_estado else ""
        filtro_cs = f"WHERE estado='{estado_usuario}'" if filtro_estado else ""
        union_sql = f"""
            SELECT nombre, apellido_p, estado, cargo, 'CDE' AS tipo, fecha_registro FROM cde {filtro_cde}
            UNION ALL
            SELECT nombre, apellido_p, estado, cargo, 'CM' AS tipo, fecha_registro FROM cm {filtro_cm}
            UNION ALL
            SELECT nombre, apellido_p, estado, cargo, 'CS' AS tipo, fecha_registro FROM cs {filtro_cs}
            ORDER BY fecha_registro DESC
            LIMIT 5
        """
        cursor.execute(union_sql)
        ultimos_registros = cursor.fetchall()

        for r in ultimos_registros:
            fecha = r['fecha_registro']
            if fecha and isinstance(fecha, str):
                try:
                    fecha = datetime.strptime(fecha, '%Y-%m-%d %H:%M:%S')
                except:
                    fecha = None
            r['fecha_registro'] = fecha

    except Exception as e:
        logging.error("Error estadísticas:", e)
    finally:
        conexion.close()

    return render_template(
        'estadisticas.html',
        total_cde=total_cde,
        total_cm=total_cm,
        total_cs=total_cs,
        top_municipios=top_municipios,
        top_estados=top_estados,
        ultimos_registros=ultimos_registros,
        es_maestro=es_maestro,
        estado_usuario=estado_usuario,
        conteo_contactos=conteo_contactos,
        afiliados=afiliados,
        comites_sector=comites_sector,
        conteo_sectores=conteo_sectores,
        registros_municipios_prioritarios=registros_municipios_prioritarios,
        registros_secciones_prioritarias=registros_secciones_prioritarias,
        secciones_prioritarias_stats=secciones_prioritarias_stats
    )

# -------------------------------
# EXPORTAR CSV
# -------------------------------
@app.route('/exportar/<tipo>')
def exportar(tipo):
    if 'usuario' not in session: return redirect('/')
    conexion = get_db_connection()
    if not conexion:
        flash("Error de conexión","error")
        return redirect('/formulario')
    try:
        cursor = conexion.cursor(dictionary=True)
        tabla = tipo.lower()
        if session.get('es_maestro',False):
            cursor.execute(f"SELECT * FROM {tabla}")
        else:
            cursor.execute(f"SELECT * FROM {tabla} WHERE estado=%s",(session['estado_asignado'],))
        registros = cursor.fetchall()
        output = io.StringIO()
        if registros:
            writer = csv.DictWriter(output, fieldnames=registros[0].keys())
            writer.writeheader()
            writer.writerows(registros)
        return Response(output.getvalue(), mimetype='text/csv',
                        headers={'Content-Disposition':f'attachment; filename={tipo}_export.csv'})
    except mysql.connector.Error as e:
        logging.error(f"Error exportar: {e}")
        flash("Error al exportar","error")
        return redirect('/formulario')
    finally:
        conexion.close()

# -------------------------------
# RUN
# -------------------------------
if __name__=='__main__':
    app.run(debug=True)
