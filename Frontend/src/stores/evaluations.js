// src/services/evaluations.js
import { useAuthStore } from '@/stores/auth';

const API_BASE = import.meta.env.VITE_API_BASE || ''; // ej. https://tu-backend.com

function authHeaders() {
  const auth = useAuthStore();
  const token = auth?.token || auth?.keycloakToken || '';
  return token
    ? { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' }
    : { 'Content-Type': 'application/json' };
}

export async function fetchEvaluations() {
  const resp = await fetch(`${API_BASE}/api/evaluations`, {
    headers: authHeaders(),
  });
  if (!resp.ok) throw new Error('No se pudieron obtener los cuestionarios');
  return await resp.json();
}

export async function fetchEvaluationDetail(id) {
  const resp = await fetch(`${API_BASE}/api/evaluations/${id}`, {
    headers: authHeaders(),
  });
  if (!resp.ok) throw new Error('No se pudo obtener el detalle del cuestionario');
  return await resp.json();
}

export async function submitEvaluation(id, payload) {
  const resp = await fetch(`${API_BASE}/api/evaluations/${id}/submit`, {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify(payload),
  });
  if (!resp.ok) {
    const text = await resp.text().catch(() => '');
    throw new Error(text || 'No se pudo enviar el cuestionario');
  }
  return await resp.json();
}
