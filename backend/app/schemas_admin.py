# schemas_admin.py
from pydantic import BaseModel, Field
from typing import List, Optional

class NivelRiesgoOut(BaseModel):
    riesgo_id: int
    rango_min: int
    rango_max: int
    color: str
    accion_sugerida: Optional[str] = None

    class Config:
        from_attributes = True

class NivelRiesgoIn(BaseModel):
    riesgo_id: Optional[int] = None
    rango_min: int
    rango_max: int
    color: str
    accion_sugerida: Optional[str] = None

class CuestionarioConfigOut(BaseModel):
    cuestionario_id: int
    tipo: str
    habilitado: bool
    periodicidad_dias: int
    niveles: List[NivelRiesgoOut]

class CuestionarioConfigIn(BaseModel):
    cuestionario_id: int
    habilitado: bool
    periodicidad_dias: int = Field(ge=1)
    niveles: List[NivelRiesgoIn]

class RecursoIn(BaseModel):
    tipo: str
    titulo: str
    enlace: str
    riesgo_ids: List[int] = []

class RecursoOut(BaseModel):
    recurso_id: int
    tipo: str
    titulo: str
    enlace: str
    riesgo_ids: List[int]

    class Config:
        from_attributes = True
