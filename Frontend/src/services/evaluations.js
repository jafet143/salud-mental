// src/services/evaluations.js
import api from '@/services/api';

const MOCK_ON = process.env.VUE_APP_USE_MOCK === '1';

const MOCK = [
  {
    id: 'phq9-2025-01',
    title: 'PHQ-9',
    description: 'Cuestionario para evaluar el nivel de depresión.',
    windowStart: '2025-08-01',
    windowEnd: '2025-08-31',
    status: 'pending'
  },
  {
    id: 'gad7-2025-01',
    title: 'GAD-7',
    description: 'Cuestionario para evaluar el nivel de ansiedad.',
    windowStart: '2025-08-01',
    windowEnd: '2025-08-31',
    status: 'completed'
  }
];

export async function getEvaluations(params) {
  if (MOCK_ON) {
    await new Promise(r => setTimeout(r, 500));
    return MOCK;
  }
  const { data } = await api.get('/evaluations', { params });
  return data;
}
