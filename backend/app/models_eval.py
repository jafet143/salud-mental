
# models_eval.py
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base

class Usuario(Base):
    __tablename__ = "usuario"
    usuario_id = Column(Integer, primary_key=True)

class Pregunta(Base):
    __tablename__ = "pregunta"
    pregunta_id = Column(Integer, primary_key=True)
    cuestionario_id = Column(Integer, ForeignKey("cuestionario.cuestionario_id"), nullable=False)
    orden = Column(Integer, nullable=False)

class Respuesta(Base):
    __tablename__ = "respuesta"
    respuesta_id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuario.usuario_id"), nullable=False)
    pregunta_id = Column(Integer, ForeignKey("pregunta.pregunta_id"), nullable=False)
    valor = Column(Integer, nullable=False)  # 0..3
    fecha_respuesta = Column(DateTime, server_default=func.now(), nullable=False)

class Resultado(Base):
    """
    Resultado agregado por cuestionario (para evitar recalcular).
    """
    __tablename__ = "resultado"
    resultado_id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuario.usuario_id"), nullable=False)
    cuestionario_id = Column(Integer, ForeignKey("cuestionario.cuestionario_id"), nullable=False)
    puntaje = Column(Integer, nullable=False)
    riesgo_id = Column(Integer, ForeignKey("nivelriesgo.riesgo_id"), nullable=False)
    fecha = Column(DateTime, server_default=func.now(), nullable=False)

class Alerta(Base):
    __tablename__ = "alerta"
    alerta_id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuario.usuario_id"), nullable=False)
    cuestionario_id = Column(Integer, ForeignKey("cuestionario.cuestionario_id"), nullable=False)
    riesgo_id = Column(Integer, ForeignKey("nivelriesgo.riesgo_id"), nullable=False)
    estado = Column(String(20), nullable=False, default="ABIERTA")
    fecha = Column(DateTime, server_default=func.now(), nullable=False)
