// src/services/api.js
import axios from 'axios';
import { keycloak } from '@/keycloak';

// === Cliente único ===
export const api = axios.create({
  baseURL: 'http://localhost:8000',           // <-- SIN proxy: backend FastAPI
  headers: { 'Content-Type': 'application/json' },
  timeout: 15000,
});

// Inyecta token (si lo guardas en localStorage con clave 'auth')
api.interceptors.request.use(async (config) => {
  if (keycloak && keycloak.authenticated) {
    try { await keycloak.updateToken(30); } catch { keycloak.login(); }
    config.headers.Authorization = `Bearer ${keycloak.token}`;
  } else {
    const token = localStorage.getItem('auth'); // fallback
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Helper común (equivalente a tu http() anterior, pero usando axios)
async function request(cfg) {
  const res = await api.request(cfg);
  return res.status === 204 ? null : res.data;
}

// ---------- Funciones de negocio (mismo nombre que ya usas) ----------

// Lista de evaluaciones asignadas al usuario (rango/ventana)
export function getAssignedEvaluations({ userId, from, to }) {
  const params = new URLSearchParams({ userId, from, to }).toString();
  return request({ url: `/evaluations?${params}`, method: 'GET' });
}

// Asignación concreta (título, code, etc.)
export function getEvaluationAssignment(assignmentId) {
  return request({ url: `/evaluations/${assignmentId}`, method: 'GET' });
}

// Plantilla/preguntas por código (phq9, gad7, etc.)
export function getFormByCode(code) {
  return request({ url: `/forms/${code}`, method: 'GET' });
}

// Envío de respuestas
export function submitResponses(assignmentId, payload) {
  return request({ url: `/evaluations/${assignmentId}/responses`, method: 'POST', data: payload });
}

export default api;
