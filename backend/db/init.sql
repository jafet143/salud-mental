CREATE TABLE IF NOT EXISTS departamento (
  departamento_id SERIAL PRIMARY KEY,
  nombre_departamento VARCHAR(120) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS usuario (
  usuario_id SERIAL PRIMARY KEY,
  nombre VARCHAR(120) NOT NULL DEFAULT 'Usuario',
  apellido VARCHAR(120) NOT NULL DEFAULT '',
  correo_electronico VARCHAR(180) UNIQUE,
  email VARCHAR(180),
  rol VARCHAR(40) NOT NULL DEFAULT 'Empleado',
  departamento_id INTEGER REFERENCES departamento(departamento_id)
);

CREATE TABLE IF NOT EXISTS cuestionario (
  cuestionario_id SERIAL PRIMARY KEY,
  tipo VARCHAR(20) NOT NULL,
  descripcion VARCHAR(255),
  nombrediagnostico VARCHAR(120),
  activo BOOLEAN NOT NULL DEFAULT TRUE,
  periocidad_dias INTEGER NOT NULL DEFAULT 14,
  ventana_vigencia_dias INTEGER NOT NULL DEFAULT 14,
  ultima_activacion DATE DEFAULT CURRENT_DATE,
  fecha_inicio DATE DEFAULT CURRENT_DATE,
  fecha_fin DATE DEFAULT (CURRENT_DATE + 13)
);

CREATE TABLE IF NOT EXISTS pregunta (
  pregunta_id SERIAL PRIMARY KEY,
  cuestionario_id INTEGER NOT NULL REFERENCES cuestionario(cuestionario_id) ON DELETE CASCADE,
  texto_pregunta TEXT NOT NULL,
  orden INTEGER NOT NULL,
  UNIQUE (cuestionario_id, orden)
);

CREATE TABLE IF NOT EXISTS nivel_riesgo (
  riesgo_id SERIAL PRIMARY KEY,
  cuestionario_id INTEGER NOT NULL REFERENCES cuestionario(cuestionario_id) ON DELETE CASCADE,
  rango_min INTEGER NOT NULL,
  rango_max INTEGER NOT NULL,
  color VARCHAR(32) NOT NULL,
  accion_sugerida VARCHAR(255),
  UNIQUE (cuestionario_id, rango_min, rango_max)
);

CREATE TABLE IF NOT EXISTS recurso (
  recurso_id SERIAL PRIMARY KEY,
  tipo VARCHAR(40) NOT NULL,
  titulo VARCHAR(200) NOT NULL UNIQUE,
  enlace VARCHAR(500) NOT NULL,
  nivel_riesgo_aplicable VARCHAR(32)
);

CREATE TABLE IF NOT EXISTS riesgo_recurso (
  recurso_id INTEGER NOT NULL REFERENCES recurso(recurso_id) ON DELETE CASCADE,
  riesgo_id INTEGER NOT NULL REFERENCES nivel_riesgo(riesgo_id) ON DELETE CASCADE,
  PRIMARY KEY (recurso_id, riesgo_id)
);

CREATE TABLE IF NOT EXISTS respuesta (
  respuesta_id SERIAL PRIMARY KEY,
  usuario_id INTEGER NOT NULL REFERENCES usuario(usuario_id) ON DELETE CASCADE,
  pregunta_id INTEGER NOT NULL REFERENCES pregunta(pregunta_id) ON DELETE CASCADE,
  valor INTEGER NOT NULL CHECK (valor BETWEEN 0 AND 3),
  fecha_respuesta TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS resultado (
  resultado_id SERIAL PRIMARY KEY,
  usuario_id INTEGER NOT NULL REFERENCES usuario(usuario_id) ON DELETE CASCADE,
  cuestionario_id INTEGER NOT NULL REFERENCES cuestionario(cuestionario_id) ON DELETE CASCADE,
  puntaje INTEGER NOT NULL,
  riesgo_id INTEGER NOT NULL REFERENCES nivel_riesgo(riesgo_id),
  fecha TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS alerta (
  alerta_id SERIAL PRIMARY KEY,
  usuario_id INTEGER NOT NULL REFERENCES usuario(usuario_id) ON DELETE CASCADE,
  cuestionario_id INTEGER NOT NULL REFERENCES cuestionario(cuestionario_id) ON DELETE CASCADE,
  riesgo_id INTEGER NOT NULL REFERENCES nivel_riesgo(riesgo_id),
  estado VARCHAR(20) NOT NULL DEFAULT 'ABIERTA',
  fecha TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ticket (
  ticket_id SERIAL PRIMARY KEY,
  usuario_id INTEGER REFERENCES usuario(usuario_id) ON DELETE SET NULL,
  asunto VARCHAR(200),
  descripcion TEXT,
  estado VARCHAR(30) NOT NULL DEFAULT 'ABIERTO',
  fecha TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS pregunta_cuestionario_orden_idx
  ON pregunta (cuestionario_id, orden);

CREATE UNIQUE INDEX IF NOT EXISTS nivel_riesgo_rango_idx
  ON nivel_riesgo (cuestionario_id, rango_min, rango_max);

CREATE UNIQUE INDEX IF NOT EXISTS recurso_titulo_idx
  ON recurso (titulo);

INSERT INTO departamento (nombre_departamento)
VALUES ('Tecnologia'), ('Recursos Humanos')
ON CONFLICT (nombre_departamento) DO NOTHING;

INSERT INTO usuario (nombre, apellido, correo_electronico, email, rol, departamento_id)
VALUES
  ('Hanson', 'Chacon', 'hanson@example.com', 'hanson@example.com', 'Empleado', 1),
  ('Admin', 'Demo', 'admin@example.com', 'admin@example.com', 'Admin', 2)
ON CONFLICT (correo_electronico) DO NOTHING;

INSERT INTO cuestionario
  (cuestionario_id, tipo, descripcion, nombrediagnostico, activo, periocidad_dias,
   ventana_vigencia_dias, ultima_activacion, fecha_inicio, fecha_fin)
VALUES
  (1, 'PHQ-9', 'Evaluacion de sintomas depresivos', 'Depresion', TRUE, 14, 14, CURRENT_DATE, CURRENT_DATE, CURRENT_DATE + 13),
  (2, 'GAD-7', 'Evaluacion de ansiedad', 'Ansiedad', TRUE, 14, 14, CURRENT_DATE, CURRENT_DATE, CURRENT_DATE + 13),
  (3, 'PSS', 'Evaluacion de estres percibido', 'Estres', TRUE, 14, 14, CURRENT_DATE, CURRENT_DATE, CURRENT_DATE + 13)
ON CONFLICT (cuestionario_id) DO NOTHING;

INSERT INTO pregunta (cuestionario_id, texto_pregunta, orden)
VALUES
  (1, 'Poco interes o placer en hacer cosas.', 1),
  (1, 'Sentirse decaido, deprimido o sin esperanza.', 2),
  (1, 'Problemas para dormir o dormir demasiado.', 3),
  (2, 'Sentirse nervioso, ansioso o al limite.', 1),
  (2, 'No poder dejar de preocuparse.', 2),
  (2, 'Preocuparse demasiado por diferentes cosas.', 3),
  (3, 'Sentir que no puede controlar cosas importantes.', 1),
  (3, 'Sentirse incapaz de manejar sus obligaciones.', 2),
  (3, 'Sentir que las dificultades se acumulan.', 3)
ON CONFLICT (cuestionario_id, orden) DO NOTHING;

INSERT INTO nivel_riesgo (cuestionario_id, rango_min, rango_max, color, accion_sugerida)
VALUES
  (1, 0, 4, 'Verde', 'Mantener habitos saludables y seguimiento preventivo.'),
  (1, 5, 9, 'Amarillo', 'Revisar estado emocional y considerar apoyo.'),
  (1, 10, 27, 'Rojo', 'Buscar apoyo profesional y seguimiento prioritario.'),
  (2, 0, 4, 'Verde', 'Continuar practicas de autocuidado.'),
  (2, 5, 9, 'Amarillo', 'Aplicar tecnicas de respiracion y monitoreo.'),
  (2, 10, 21, 'Rojo', 'Solicitar orientacion profesional.'),
  (3, 0, 5, 'Verde', 'Mantener equilibrio y pausas activas.'),
  (3, 6, 9, 'Amarillo', 'Revisar carga laboral y estrategias de descanso.'),
  (3, 10, 12, 'Rojo', 'Priorizar intervencion y apoyo del equipo correspondiente.')
ON CONFLICT (cuestionario_id, rango_min, rango_max) DO NOTHING;

INSERT INTO recurso (tipo, titulo, enlace, nivel_riesgo_aplicable)
VALUES
  ('Articulo', 'Guia de pausas activas', 'https://example.com/pausas-activas', 'Verde'),
  ('Video', 'Respiracion para ansiedad', 'https://example.com/respiracion', 'Amarillo'),
  ('Articulo', 'Cuando pedir apoyo profesional', 'https://example.com/apoyo-profesional', 'Rojo')
ON CONFLICT (titulo) DO NOTHING;

INSERT INTO riesgo_recurso (recurso_id, riesgo_id)
SELECT rec.recurso_id, nr.riesgo_id
FROM recurso rec
JOIN nivel_riesgo nr ON nr.color = rec.nivel_riesgo_aplicable
ON CONFLICT DO NOTHING;
