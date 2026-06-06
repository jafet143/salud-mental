# app/schemas_reco.py
from typing import Optional, List
from datetime import date
from pydantic import BaseModel, Field

class RecursoOut(BaseModel):
    id: int
    tipo: str
    titulo: str
    enlace: str

class RecommendationItem(BaseModel):
    cuestionario_id: int
    nombrediagnostico: str
    tipo: str
    descripcion: Optional[str] = None
    fecha_inicio: Optional[date] = None     # <-- date
    fecha_fin:    Optional[date] = None     # <-- date
    total: int
    completado: bool
    riesgo_id: Optional[int] = None
    riesgo_color: Optional[str] = None
    recursos: List[RecursoOut] = Field(default_factory=list)  # evita lista mutable compartida
