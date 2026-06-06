# app/schemas_results.py
from pydantic import BaseModel
from typing import List, Optional

# ---------- PERSONALES (serie por usuario) ----------
class Point(BaseModel):
    fecha: str               # YYYY-MM-DD
    total: int
    riesgo_color: Optional[str] = None  # 'Verde' | 'Amarillo' | 'Rojo'
    completado: bool

class SeriesByForm(BaseModel):
    cuestionario_id: int
    tipo: str
    nombre_diagnostico: Optional[str] = None
    puntos: List[Point]
    ultimo_total: int
    ultimo_color: Optional[str] = None

class UserResultsOut(BaseModel):
    usuario_id: int
    series: List[SeriesByForm]

# ---------- OVERVIEW (RRHH) ----------
class DeptSummary(BaseModel):
    departamento_id: Optional[int] = None
    departamento: str
    personas: int                 # personas únicas por depto
    verde: int
    amarillo: int
    rojo: int
    sin_datos: int

class TrendPoint(BaseModel):
    fecha: str          # 'YYYY-MM-DD'
    promedio: float

class Totales(BaseModel):
    total_personas: int
    con_respuestas: int
    verde: int
    amarillo: int
    rojo: int

# Para exportaciones CSV/XLSX
class ExportRow(BaseModel):
    departamento: Optional[str] = None
    usuario_id: int
    cuestionario_id: int
    tipo: str
    fecha: str
    total: int
    riesgo_color: Optional[str] = None

class OverviewOut(BaseModel):
    filtro_tipo: Optional[str] = None
    departamento_id: Optional[int] = None
    desde: Optional[str] = None   # ISO string
    hasta: Optional[str] = None   # ISO string
    totales: Totales
    por_departamento: List[DeptSummary]
    series_trend: List[TrendPoint]
