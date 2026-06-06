# models_admin.py
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, CheckConstraint
from sqlalchemy.orm import relationship
from .database import Base

class Cuestionario(Base):
    __tablename__ = "cuestionario"
    cuestionario_id = Column(Integer, primary_key=True)
    tipo = Column(String(20), nullable=False)  # 'PHQ-9','GAD-7','PSS'
    descripcion = Column(String(255))
    config = relationship("CuestionarioConfig", uselist=False, back_populates="cuestionario")
    niveles = relationship("NivelRiesgo", back_populates="cuestionario")

class CuestionarioConfig(Base):
    __tablename__ = "cuestionario_config"
    config_id = Column(Integer, primary_key=True)
    cuestionario_id = Column(Integer, ForeignKey("cuestionario.cuestionario_id"), unique=True, nullable=False)
    habilitado = Column(Boolean, nullable=False, default=True)
    periodicidad_dias = Column(Integer, nullable=False, default=14)
    cuestionario = relationship("Cuestionario", back_populates="config")

class NivelRiesgo(Base):
    __tablename__ = "nivelriesgo"
    riesgo_id = Column(Integer, primary_key=True)
    cuestionario_id = Column(Integer, ForeignKey("cuestionario.cuestionario_id"), nullable=False)
    rango_min = Column(Integer, nullable=False)
    rango_max = Column(Integer, nullable=False)
    color = Column(String(16), nullable=False)   # 'Verde','Amarillo','Rojo' u otros
    accion_sugerida = Column(String(255))
    cuestionario = relationship("Cuestionario", back_populates="niveles")

class Recurso(Base):
    __tablename__ = "recurso"
    recurso_id = Column(Integer, primary_key=True)
    tipo = Column(String(20), nullable=False)  # 'Artículo','Video','Podcast'
    titulo = Column(String(200), nullable=False)
    enlace = Column(String(500), nullable=False)
    nivel_riesgo_aplicable = Column(String(32), nullable=True)  # opcional, conservado por compatibilidad

class RecursoNivel(Base):
    __tablename__ = "recurso_nivel"
    recurso_id = Column(Integer, ForeignKey("recurso.recurso_id"), primary_key=True)
    riesgo_id = Column(Integer, ForeignKey("nivelriesgo.riesgo_id"), primary_key=True)
