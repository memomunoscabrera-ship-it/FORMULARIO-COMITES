from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, SelectField, TextAreaField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, Length, Regexp, Optional
from config import Config

class LoginForm(FlaskForm):
    usuario = StringField('Usuario', validators=[DataRequired(), Length(min=3, max=50)])
    contrasena = PasswordField('Contraseña', validators=[DataRequired()])
    submit = SubmitField('Iniciar Sesión')

class ComiteForm(FlaskForm):
    tipo_comite = SelectField('Tipo de Comité', 
                             choices=[('', 'Selecciona una opción'),
                                    ('CDE', 'CDE (Comité Directivo Estatal)'),
                                    ('CM', 'CM (Comité Municipal)'),
                                    ('CS', 'CS (Comité Seccional)')],
                             validators=[DataRequired()])
    
    municipio = SelectField('Municipio', choices=[('', 'Selecciona un municipio')], validators=[Optional()])
    sector = SelectField('Sector', 
                        choices=[('', 'Sin dato'),
                               ('CNOP', 'CNOP'),
                               ('CTM', 'CTM'),
                               ('CNC', 'CNC'),
                               ('PRI.MX', 'PRI.MX'),
                               ('ONMPRI', 'ONMPRI'),
                               ('IRH', 'IRH'),
                               ('MOVIMIENTO TERRITORIAL', 'MOVIMIENTO TERRITORIAL'),
                               ('RED JÓVENES X MÉXICO', 'RED JÓVENES X MÉXICO'),
                               ('FUNDACION COLOSIO', 'FUNDACION COLOSIO'),
                               ('ORGANIZACIONES ADHERENTES', 'ORGANIZACIONES ADHERENTES')],
                        validators=[Optional()])
    
    seccion = StringField('Número de Sección', 
                         validators=[Optional(), Length(max=4), Regexp(r'^[0-9]*$', message="Solo números")])
    
    cargo = SelectField('Cargo', choices=[('', 'Selecciona un cargo')], validators=[DataRequired()])
    otro_cargo = StringField('Especifica el cargo', validators=[Optional(), Length(max=100)])
    
    nombre = StringField('Nombre', 
                        validators=[DataRequired(), Length(max=120), 
                                  Regexp(r'^[A-Za-zÁÉÍÓÚÑáéíóúñ ]+$', message="Solo letras y espacios")])
    
    apellido_p = StringField('Apellido Paterno', 
                           validators=[DataRequired(), Length(max=120),
                                     Regexp(r'^[A-Za-zÁÉÍÓÚÑáéíóúñ ]+$', message="Solo letras y espacios")])
    
    apellido_m = StringField('Apellido Materno', 
                           validators=[DataRequired(), Length(max=120),
                                     Regexp(r'^[A-Za-zÁÉÍÓÚÑáéíóúñ ]+$', message="Solo letras y espacios")])
    
    clave = StringField('Clave de Elector', 
                       validators=[Optional(), Length(min=18, max=18),
                                 Regexp(r'^[A-Z0-9]+$', message="Solo letras mayúsculas y números")])
    
    celular = StringField('Teléfono Celular', 
                         validators=[DataRequired(), Length(min=10, max=10),
                                   Regexp(r'^[0-9]+$', message="Solo 10 dígitos")])
    
    correo = StringField('Correo Electrónico', validators=[DataRequired(), Email()])
    
    # Dirección
    calle = StringField('Calle', validators=[Optional(), Length(max=120)])
    numero_ext = StringField('Número Exterior', validators=[Optional(), Length(max=10)])
    colonia = StringField('Colonia', validators=[Optional(), Length(max=120)])
    municipio_direccion = StringField('Municipio (Dirección)', validators=[Optional(), Length(max=120)])
    codigo_postal = StringField('Código Postal', 
                               validators=[Optional(), Length(min=5, max=5),
                                         Regexp(r'^[0-9]+$', message="Solo 5 dígitos")])
    
    # Redes sociales
    facebook = StringField('Facebook', validators=[Optional(), Length(max=250)])
    instagram = StringField('Instagram', validators=[Optional(), Length(max=250)])
    twitter = StringField('X (Twitter)', validators=[Optional(), Length(max=250)])
    tiktok = StringField('TikTok', validators=[Optional(), Length(max=250)])
    
    foto = FileField('Fotografía', 
                    validators=[Optional(), 
                              FileAllowed(Config.ALLOWED_EXTENSIONS, 
                                        'Solo se permiten imágenes PNG, JPG, JPEG, GIF')])
    
    submit = SubmitField('Enviar Registro')

class SearchForm(FlaskForm):
    estado = StringField('Estado', validators=[Optional()])
    nombre = StringField('Nombre/Apellidos', validators=[Optional()])
    cargo = StringField('Cargo', validators=[Optional()])
    municipio = StringField('Municipio', validators=[Optional()])
    submit = SubmitField('Buscar')
