# app/models.py
from sqlalchemy import Table
from .database import Base, engine

SCHEMA = "public"  # cambia si usas otro esquema

class Cuestionario(Base):
    __table__ = Table("cuestionario", Base.metadata, autoload_with=engine, schema=SCHEMA)

class Pregunta(Base):
    __table__ = Table("pregunta", Base.metadata, autoload_with=engine, schema=SCHEMA)

class NivelRiesgo(Base):
    __table__ = Table("nivel_riesgo", Base.metadata, autoload_with=engine, schema=SCHEMA)

class Recurso(Base):
    __table__ = Table("recurso", Base.metadata, autoload_with=engine, schema=SCHEMA)

class RiesgoRecurso(Base):
    __table__ = Table("riesgo_recurso", Base.metadata, autoload_with=engine, schema=SCHEMA)

class Respuesta(Base):
    __table__ = Table("respuesta", Base.metadata, autoload_with=engine, schema=SCHEMA)

class Usuario(Base):
    __table__ = Table("usuario", Base.metadata, autoload_with=engine, schema=SCHEMA)

class Alerta(Base):
    __table__ = Table("alerta", Base.metadata, autoload_with=engine, schema=SCHEMA)

class Ticket(Base):
    __table__ = Table("ticket", Base.metadata, autoload_with=engine, schema=SCHEMA)

class Departamento(Base):
    __table__ = Table("departamento", Base.metadata, autoload_with=engine, schema=SCHEMA)

# (Hay también "users" legacy; lo dejamos sin mapear si no lo usas)
