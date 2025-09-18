from flask import Flask, render_template, request, redirect, session, flash, url_for, jsonify, send_file, Response
from werkzeug.utils import secure_filename
import mysql.connector
import os
import re
import unicodedata
import uuid
import csv
import io
from dotenv import load_dotenv
from municipios import ESTADOS_MUNICIPIOS # type: ignore



app = Flask(__name__)
app.secret_key = 'secreto123'



# 📂 Carpeta para guardar fotos
UPLOAD_FOLDER = os.path.join(os.getcwd(),'static')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Extensiones permitidas
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# ✅ Función para validar extensiones
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ✅ Función para normalizar nombres de archivo
def normalize_filename(text):
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('ascii')
    text = re.sub(r'\s+', '_', text)
    text = re.sub(r'[^a-zA-Z0-9_]', '', text)
    return text.upper()


# Diccionario local de estados y municipios
cargosPorComite = {
        "CDE": [
            "PRESIDENTA(E)", "SECRETARÍA(O) GENERAL", "SECRETARÍA(O) DE ORGANIZACIÓN",
            "SECRETARÍA(O) DE OPERACIÓN POLÍTICA", "SECRETARÍA(O) DE ACCIÓN ELECTORAL",
            "SECRETARÍA(O) DE FINANZAS Y ADMINISTRACIÓN", "SECRETARÍA(O) JURÍDICA Y DE TRANSPARENCIA",
            "COORDINADORA(OR) DE REGISTRO PARTIDARIO", "DELEGADA(O) GENERAL DEL CEN", "OTROS"
        ],
        "CM": [
            "PRESIDENTA(E)", "SECRETARÍA(O) GENERAL", "SECRETARÍA(O) DE ORGANIZACIÓN",
            "SECRETARÍA(O) DE OPERACIÓN POLÍTICA", "SECRETARÍA(O) DE ACCIÓN ELECTORAL",
            "SECRETARÍA(O) DE FINANZAS Y ADMINISTRACIÓN", "SECRETARÍA(O) JURÍDICA Y DE TRANSPARENCIA", "OTROS"
        ],
        "CS": [
            "PRESIDENTA(E)", "SECRETARÍA(O) DE ORGANIZACIÓN",
            "SECRETARÍA(O) DE ACCIÓN ELECTORAL", "SECRETARÍA(O) DE FINANZAS Y ADMINISTRACIÓN", "OTROS"
        ]
    }

load_dotenv()

# Obtener datos de la base de datos desde variables de entorno
DB_HOST = os.getenv("DB_HOST")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME")

# Conexión a la base de datos
conexion = mysql.connector.connect(
    host=DB_HOST,
    user=DB_USER,
    password=DB_PASSWORD,
    database=DB_NAME
)
@app.route('/')
def home():
    return render_template('login.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        usuario_form = request.form['usuario']
        contrasena_form = request.form['contrasena']

        cursor = conexion.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM usuarios WHERE usuario=%s AND contrasena=%s",
            (usuario_form, contrasena_form)
        )
        resultado = cursor.fetchone()
        cursor.close()

        if resultado:
            # Guardar en sesión lo necesario
            session['usuario'] = resultado['usuario']          # nombre del usuario
            session['usuario_id'] = resultado['id']    # id del usuario
            session['estado_asignado'] = resultado['estado_asignado']  # estado
            return redirect('/formulario')
        else:
            error = 'Usuario o contraseña incorrectos'

    return render_template('login.html', error=error)

@app.route('/formulario', methods=['GET', 'POST'])
def formulario():
    if 'usuario' not in session:
        return redirect('/')

    estado_usuario = session['estado_asignado']
    usuario_actual = session['usuario']
    municipios = ESTADOS_MUNICIPIOS.get(estado_usuario, [])
    sectores = [
        'CNOP','CTM','CNC','PRI.MX','ONMPRI','IRH',
        'MOVIMIENTO TERRITORIAL','RED JÓVENES X MÉXICO',
        'FUNDACION COLOSIO','ORGANIZACIONES ADHERENTES'
    ]

    if request.method == 'POST':
        tipo_comite = request.form.get('tipo_comite') or request.args.get('tipo_comite') or 'CDE'
        municipio = request.form.get('municipio', '') if tipo_comite == 'CM' else None
        sector = request.form.get('sector', '')
        seccion = request.form.get('seccion', '') if tipo_comite == 'CS' else None
        cargo = request.form['cargo']
        otro_cargo = request.form.get('otroCargo', '')
        if cargo == 'OTROS':
            cargo = otro_cargo

        nombre = request.form['nombre']
        apellido_p = request.form['apellido_p']
        apellido_m = request.form['apellido_m']
        clave = request.form['clave']
        celular = request.form['telefono']
        correo = request.form['correo']
        calle = request.form.get('calle', '')
        num_ext = request.form.get('numero_ext', '')
        colonia = request.form.get('colonia', '')
        mun_direccion = request.form.get('municipio_direccion', '')
        cod_p = request.form.get('codigo_postal', '')
        facebook = request.form['facebook']
        instagram = request.form['instagram']
        twitter = request.form['twitter']
        tiktok = request.form['tiktok']
        sector = request.form.get('sector', '')

        # Subida de foto
        file = request.files.get('foto')
        foto_filename = None

        if file and file.filename != '':
            
            if not allowed_file(file.filename):
                flash("Solo se permiten imágenes (png, jpg, jpeg, gif)")
                return redirect(request.url)

            # Obtener extensión del archivo
            ext = file.filename.rsplit('.', 1)[1].lower()

            # Crear nombre seguro y único
            nombre_seguro = normalize_filename(f"{estado_usuario}_{nombre}_{cargo}")
            filename = f"{uuid.uuid4().hex[:8]}_{nombre_seguro}.{ext}"

            # Carpeta de subida
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            print("Guardando archivo en:", filepath)

            # Guardar archivo
            try:
                file.save(filepath)
                foto_filename = filename
            except Exception as e:
                flash(f"Error al guardar la foto: {str(e)}")
                return redirect(request.url)

        # Si el tipo requiere foto y no se subió
        elif tipo_comite not in ['CDE', 'CM', 'CS']:
            flash("Debes subir una foto")
            return redirect(request.url)

        # Obtener usuario_id
        cursor = conexion.cursor()
        cursor.execute("SELECT id FROM usuarios WHERE usuario=%s", (usuario_actual,))
        result = cursor.fetchone()
        if not result:
            flash("Usuario no encontrado en la base de datos")
            return redirect(request.url)
        usuario_id = result[0]

        try:
            if tipo_comite == 'CDE':
                cursor.execute("""
                    INSERT INTO cde (tipo_comite, estado, cargo, nombre, apellido_p, apellido_m, clave, celular, correo, calle, numero_ext, colonia, municipio_direccion, codigo_postal,
                                     facebook, instagram, twitter, tiktok, sector, usuario_id, foto)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (tipo_comite, estado_usuario, cargo, nombre, apellido_p, apellido_m, clave, celular, correo, calle, num_ext, colonia, mun_direccion, cod_p,
                      facebook, instagram, twitter, tiktok, sector, usuario_id, foto_filename))

            elif tipo_comite == 'CM':
                cursor.execute("""
                    INSERT INTO cm (tipo_comite, estado, municipio, cargo, nombre, apellido_p, apellido_m, clave, celular, correo, calle, numero_ext, colonia, municipio_direccion, codigo_postal,
                                    facebook, instagram, twitter, tiktok, sector, usuario_id, foto)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (tipo_comite, estado_usuario, municipio, cargo, nombre, apellido_p, apellido_m, clave, celular, correo, calle, num_ext, colonia, mun_direccion, cod_p,
                       facebook, instagram, twitter, tiktok, sector, usuario_id, foto_filename))

            elif tipo_comite == 'CS':
                cursor.execute("""
                    INSERT INTO cs (tipo_comite, estado, cargo, nombre, apellido_p, apellido_m, clave, correo, calle, numero_ext, colonia, municipio_direccion, codigo_postal, celular,
                                    facebook, instagram, twitter, tiktok, seccion, usuario_id, foto)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
              """, (tipo_comite, estado_usuario, cargo, nombre, apellido_p, apellido_m, clave, celular, correo, calle, num_ext, colonia, mun_direccion, cod_p,
                      facebook, instagram, twitter, tiktok, seccion, usuario_id, foto_filename))

            conexion.commit()
            flash('✅ Registro completado correctamente.')
        except Exception as e:
            conexion.rollback()
            flash(f'❌ Error al guardar: {str(e)}')
        finally:
            cursor.close()

        return redirect(url_for('formulario'))

    # Mostrar registros del usuario
    cursor = conexion.cursor(dictionary=True)
    registros = []
    cursor.execute("SELECT id FROM usuarios WHERE usuario=%s", (usuario_actual,))
    usuario_id = cursor.fetchone()['id']

    for tipo in ['CDE','CM','CS']:
        tabla = tipo.lower()
        cursor.execute(f"SELECT * FROM {tabla} WHERE usuario_id=%s", (usuario_id,))
        registros += cursor.fetchall()
    cursor.close()

    return render_template('formulario.html',
                           sectores=sectores,
                           estado=estado_usuario,
                           municipios=municipios,
                           registros=registros,
                           tipoComite='',
                           cargosPorComite=cargosPorComite)

@app.route('/eliminar/<tipo>/<int:id>')
def eliminar(tipo, id):
    if 'usuario' not in session:
        return redirect('/')

    cursor = conexion.cursor()
    if tipo == 'CDE':
        cursor.execute("DELETE FROM cde WHERE id=%s", (id,))
    elif tipo == 'CM':
        cursor.execute("DELETE FROM cm WHERE id=%s", (id,))
    elif tipo == 'CS':
        cursor.execute("DELETE FROM cs WHERE id=%s", (id,))
    conexion.commit()
    cursor.close()

    flash('✅ Registro eliminado correctamente.')
    return redirect('/formulario')


@app.route('/editar/<tipo>/<int:id>', methods=['GET', 'POST'])
def editar(tipo, id):
    if 'usuario' not in session:
        return redirect('/')

    tabla = tipo.lower()
    cursor = conexion.cursor(dictionary=True)

    # Obtener registro actual
    cursor.execute(f"SELECT * FROM {tabla} WHERE id=%s", (id,))
    registro = cursor.fetchone()

    if request.method == 'POST':
        cargo = request.form['cargo']
        otro_cargo = request.form.get('otroCargo', '')
        if cargo == 'OTROS':
            cargo = otro_cargo

        nombre = request.form['nombre']
        apellido_p = request.form['apellido_p']
        apellido_m = request.form['apellido_m']
        clave = request.form['clave']
        celular = request.form['telefono']
        correo = request.form['correo']
        calle = request.form['calle']
        num_ext = request.form['numero_ext']
        colonia = request.form['colonia']
        mun_direccion = request.form['municipio_direccion']
        cod_p = request.form['codigo_postal']
        facebook = request.form['facebook']
        instagram = request.form['instagram']
        twitter = request.form['twitter']
        tiktok = request.form['tiktok']
        sector = request.form.get('sector', '')
        seccion = request.form.get('seccion', '')
        municipio = request.form.get('municipio', '')

        # -----------------------------
        # Subida de foto y reemplazo
        # -----------------------------
        file = request.files.get('foto')
        if file and file.filename != '':
            if not allowed_file(file.filename):
                flash("Solo se permiten imágenes (png, jpg, jpeg, gif)")
                return redirect(request.url)

            # Extensión
            ext = file.filename.rsplit('.', 1)[1].lower()
            # Nombre seguro
            nombre_seguro = normalize_filename(f"{registro['estado']}_{registro['nombre']}_{registro['cargo']}")
            filename = f"{uuid.uuid4().hex[:8]}_{nombre_seguro}.{ext}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)

            # Borrar foto anterior si existe
            if registro.get('foto'):
                try:
                    os.remove(os.path.join(app.config['UPLOAD_FOLDER'], registro['foto']))
                except Exception as e:
                    print(f"No se pudo borrar la foto anterior: {e}")

            # Guardar nueva foto
            try:
                file.save(filepath)
            except Exception as e:
                flash(f"Error al guardar la foto: {str(e)}")
                return redirect(request.url)

            # Actualizar campo foto en la base de datos
            cursor.execute(f"UPDATE {tabla} SET foto=%s WHERE id=%s", (filename, id))

        # -----------------------------
        # Actualización de datos restantes
        # -----------------------------
        if tipo == 'CDE':
            cursor.execute("""
                UPDATE cde SET cargo=%s, nombre=%s, apellido_p=%s, apellido_m=%s, clave=%s, celular=%s, correo=%s, calle=%s, numero_ext=%s, colonia=%s, municipio_direccion=%s, codigo_postal=%s,
                facebook=%s, instagram=%s, twitter=%s, tiktok=%s, sector=%s
                WHERE id=%s
            """, (cargo, nombre, apellido_p, apellido_m, clave, celular, correo, calle, num_ext, colonia,mun_direccion,cod_p, facebook, instagram, twitter, tiktok, sector, id))
        elif tipo == 'CM':
            cursor.execute("""
                UPDATE cm SET cargo=%s, nombre=%s, apellido_p=%s, apellido_m=%sm, clave=%s, celular=%s, correo=%s, calle=%s, numero_ext=%s, colonia=%s, municipio_direccion=%s, codigo_postal=%s,
                facebook=%s, instagram=%s, twitter=%s, tiktok=%s, sector=%s, municipio=%s
                WHERE id=%s
            """, (cargo, nombre, apellido_p, apellido_m, clave, celular, correo, calle, num_ext, colonia,mun_direccion,cod_p, facebook, instagram, twitter, tiktok, sector, municipio, id))
        elif tipo == 'CS':
            cursor.execute("""
                UPDATE cs SET cargo=%s, nombre=%s, apellido_p=%s, apellido_m=%s, clave=%s, celular=%s, correo=%s, calle=%s, numero_ext=%s, colonia=%s, municipio_direccion=%s, codigo_postal=%s,
                facebook=%s, instagram=%s, twitter=%s, tiktok=%s, seccion=%s
                WHERE id=%s
            """, (cargo, nombre, apellido_p, apellido_m, clave, celular, correo, calle, num_ext, colonia,mun_direccion,cod_p, facebook, instagram, twitter, tiktok, seccion, id))

        conexion.commit()
        cursor.close()
        flash('✅ Registro actualizado correctamente.')
        return redirect('/formulario')

    tipo_comite = tipo.upper()
    estado_usuario = registro['estado']
    municipios = ESTADOS_MUNICIPIOS.get(estado_usuario, [])
    sectores = ['CNOP','CTM','CNC','PRI.MX','ONMPRI','IRH','MOVIMIENTO TERRITORIAL',
                'RED JÓVENES X MÉXICO','FUNDACION COLOSIO','ORGANIZACIONES ADHERENTES']

    return render_template("formulario.html",
                            registro_editar=registro,
                            sectores=sectores,
                            municipios=municipios,
                            estado=estado_usuario,
                            tipoComite=tipo_comite if registro else None,
                            cargosPorComite=cargosPorComite
                           )


@app.route('/descargar/<formato>')
def descargar(formato):
    usuario = session.get('usuario')
    usuario_id = session.get('usuario_id')  # O usa session.get('usuario_id') según tu login

    if not usuario or not usuario_id:
        return "⚠ No estás autenticado correctamente. Por favor inicia sesión."

    usuario_id = int(usuario_id)
    cursor = conexion.cursor(dictionary=True)
    registros_totales = []

    for tabla in ['cde', 'cm', 'cs']:
        cursor.execute(f"SELECT * FROM {tabla} WHERE usuario_id=%s", (usuario_id,))
        filas = cursor.fetchall()
        for fila in filas:
            fila['tipo_tabla'] = tabla
            registros_totales.append(fila)

    cursor.close()

    if not registros_totales:
        return "⚠ No se encontraron registros para tu usuario."

    # -----------------------------
    # Generar archivo según formato
    # -----------------------------
    if formato.lower() == "csv":
        salida = io.StringIO()
        campos = registros_totales[0].keys()
        writer = csv.DictWriter(salida, fieldnames=campos)
        writer.writeheader()
        writer.writerows(registros_totales)
        salida.seek(0)
        contenido = salida.getvalue()
        salida.close()
        return Response(
            contenido,
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment;filename=registros_usuario_{usuario_id}.csv"}
        )

    elif formato.lower() == "txt":
        salida = io.StringIO()
        for r in registros_totales:
            salida.write(str(r) + "\n")
        salida.seek(0)
        contenido = salida.getvalue()
        salida.close()
        return Response(
            contenido,
            mimetype="text/plain",
            headers={"Content-Disposition": f"attachment;filename=registros_usuario_{usuario_id}.txt"}
        )

    elif formato.lower() == "sql":
        salida = io.StringIO()
        for r in registros_totales:
            columnas = ", ".join(r.keys())
            valores = ", ".join([f"'{str(v)}'" if v is not None else "NULL" for v in r.values()])
            salida.write(f"INSERT INTO {r['tipo_tabla']} ({columnas}) VALUES ({valores});\n")
        salida.seek(0)
        contenido = salida.getvalue()
        salida.close()
        return Response(
            contenido,
            mimetype="application/sql",
            headers={"Content-Disposition": f"attachment;filename=registros_usuario_{usuario_id}.sql"}
        )

    else:
        return "⚠ Formato no soportado. Usa txt, csv o sql."
    

@app.route('/logout')
def logout():
    session.pop('usuario', None)
    session.pop('estado_asignado', None)
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True)
