-- Script para configurar la base de datos con mejoras de seguridad e índices

-- Tabla de usuarios con contraseñas hasheadas
CREATE TABLE IF NOT EXISTS usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario VARCHAR(50) UNIQUE NOT NULL,
    contrasena VARCHAR(255) NOT NULL, -- Aumentado para hash bcrypt
    estado_asignado VARCHAR(100) NOT NULL,
    rol ENUM('usuario', 'admin', 'supervisor') DEFAULT 'usuario',
    activo BOOLEAN DEFAULT TRUE,
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ultimo_acceso TIMESTAMP NULL,
    intentos_fallidos INT DEFAULT 0,
    bloqueado_hasta TIMESTAMP NULL,
    INDEX idx_usuario (usuario),
    INDEX idx_estado (estado_asignado),
    INDEX idx_activo (activo)
);

-- Tabla CDE con índices optimizados
CREATE TABLE IF NOT EXISTS cde (
    id INT AUTO_INCREMENT PRIMARY KEY,
    tipo_comite VARCHAR(10) NOT NULL,
    estado VARCHAR(100) NOT NULL,
    cargo VARCHAR(200) NOT NULL,
    nombre VARCHAR(120) NOT NULL,
    apellido_p VARCHAR(120) NOT NULL,
    apellido_m VARCHAR(120) NOT NULL,
    clave VARCHAR(18),
    celular VARCHAR(10) NOT NULL,
    correo VARCHAR(255) NOT NULL,
    calle VARCHAR(120),
    numero_ext VARCHAR(10),
    colonia VARCHAR(120),
    municipio_direccion VARCHAR(120),
    codigo_postal VARCHAR(10),
    facebook VARCHAR(250),
    instagram VARCHAR(250),
    twitter VARCHAR(250),
    tiktok VARCHAR(250),
    sector VARCHAR(100),
    usuario_id INT NOT NULL,
    foto VARCHAR(255),
    fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    INDEX idx_estado (estado),
    INDEX idx_cargo (cargo),
    INDEX idx_usuario_id (usuario_id),
    INDEX idx_fecha_registro (fecha_registro)
);

-- Tabla CM con índices optimizados
CREATE TABLE IF NOT EXISTS cm (
    id INT AUTO_INCREMENT PRIMARY KEY,
    tipo_comite VARCHAR(10) NOT NULL,
    estado VARCHAR(100) NOT NULL,
    municipio VARCHAR(120) NOT NULL,
    cargo VARCHAR(200) NOT NULL,
    nombre VARCHAR(120) NOT NULL,
    apellido_p VARCHAR(120) NOT NULL,
    apellido_m VARCHAR(120) NOT NULL,
    clave VARCHAR(18),
    celular VARCHAR(10) NOT NULL,
    correo VARCHAR(255) NOT NULL,
    calle VARCHAR(120),
    numero_ext VARCHAR(10),
    colonia VARCHAR(120),
    municipio_direccion VARCHAR(120),
    codigo_postal VARCHAR(10),
    facebook VARCHAR(250),
    instagram VARCHAR(250),
    twitter VARCHAR(250),
    tiktok VARCHAR(250),
    sector VARCHAR(100),
    usuario_id INT NOT NULL,
    foto VARCHAR(255),
    fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    INDEX idx_estado_municipio (estado, municipio),
    INDEX idx_cargo (cargo),
    INDEX idx_usuario_id (usuario_id),
    INDEX idx_fecha_registro (fecha_registro)
);

-- Tabla CS con índices optimizados
CREATE TABLE IF NOT EXISTS cs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    tipo_comite VARCHAR(10) NOT NULL,
    estado VARCHAR(100) NOT NULL,
    cargo VARCHAR(200) NOT NULL,
    nombre VARCHAR(120) NOT NULL,
    apellido_p VARCHAR(120) NOT NULL,
    apellido_m VARCHAR(120) NOT NULL,
    clave VARCHAR(18),
    celular VARCHAR(10) NOT NULL,
    correo VARCHAR(255) NOT NULL,
    calle VARCHAR(120),
    numero_ext VARCHAR(10),
    colonia VARCHAR(120),
    municipio_direccion VARCHAR(120),
    codigo_postal VARCHAR(10),
    facebook VARCHAR(250),
    instagram VARCHAR(250),
    twitter VARCHAR(250),
    tiktok VARCHAR(250),
    seccion VARCHAR(4),
    usuario_id INT NOT NULL,
    foto VARCHAR(255),
    fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    INDEX idx_estado (estado),
    INDEX idx_seccion (seccion),
    INDEX idx_cargo (cargo),
    INDEX idx_usuario_id (usuario_id),
    INDEX idx_fecha_registro (fecha_registro)
);

-- Tabla de logs para auditoría
CREATE TABLE IF NOT EXISTS logs_actividad (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT,
    accion VARCHAR(100) NOT NULL,
    tabla_afectada VARCHAR(50),
    registro_id INT,
    detalles TEXT,
    ip_address VARCHAR(45),
    user_agent TEXT,
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL,
    INDEX idx_usuario_fecha (usuario_id, fecha),
    INDEX idx_accion (accion),
    INDEX idx_fecha (fecha)
);

-- Tabla de sesiones para mejor control
CREATE TABLE IF NOT EXISTS sesiones_activas (
    id VARCHAR(255) PRIMARY KEY,
    usuario_id INT NOT NULL,
    ip_address VARCHAR(45),
    user_agent TEXT,
    fecha_inicio TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fecha_actividad TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    activa BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    INDEX idx_usuario_activa (usuario_id, activa),
    INDEX idx_fecha_actividad (fecha_actividad)
);
