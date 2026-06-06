from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from datetime import datetime, date

class EvaluationCard(BaseModel):
    model_config = ConfigDict(extra='ignore')
    cuestionario_id: int
    tipo: str
    descripcion: Optional[str] = None
    fecha_inicio: Optional[date] = None
    fecha_fin: Optional[date] = None
    disponible: bool          # activo y hoy ∈ [inicio, fin]
    completado: bool          # usuario ya respondió todas las preguntas en la ventana

class OptionOut(BaseModel):
    valor: int
    etiqueta: str

class QuestionOut(BaseModel):
    pregunta_id: int
    texto: str
    orden: int
    opciones: List[OptionOut] = []

class EvaluationDetail(BaseModel):
    cuestionario_id: int
    tipo: str
    descripcion: Optional[str]
    preguntas: List[QuestionOut] = []

class AnswerItem(BaseModel):
    pregunta_id: int
    valor: int  # 0..3 (la BD tiene CHECK 0–3)

class SubmitAnswersIn(BaseModel):
    respuestas: List[AnswerItem] = Field(..., min_items=1)

class SubmitAnswersOut(BaseModel):
    ok: bool
    cuestionario_id: int
    total: int
    riesgo_id: Optional[int]
    riesgo_color: Optional[str]
    completado: bool

# … imports …

class EvaluationDetail(BaseModel):
    cuestionario_id: int
    tipo: str
    descripcion: str | None = None
    fecha_inicio: str | None = None
    fecha_fin: str | None = None
    disponible: bool
    completado: bool
    preguntas: list[QuestionOut]
