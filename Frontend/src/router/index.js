// src/router/index.js
import { createRouter, createWebHashHistory } from 'vue-router';
import { keycloak } from '@/keycloak';
import { useAuthStore } from '@/stores/auth'

// Vistas mínimas (cámbialas por las tuyas)
import HomePage from '@/components/HomePage.vue';
import LoginPage from '@/components/LoginPage.vue';
import EvaluationsPage from '@/components/EvaluationsPage.vue';
import RecommendationsPage from '@/components/RecommendationsPage.vue';
import AdminPage from '@/components/AdminPage.vue';
import EvaluationRun from '@/components/EvaluationRunner.vue'
import ResultsUser from '@/components/ResultsUser.vue'   // si lo tienes
import Dashpage from '@/components/DashboardPage.vue'   // si lo tienes
import ForbiddenPage from '@/components/ForbiddenPage.vue'      // nueva vista 403



const routes = [
  { path: '/', redirect: '/home' },
  { path: '/login', name: 'login', component: LoginPage },
  { path: '/home', name: 'home', component: HomePage, meta: { requiresAuth: true } },
  { path: '/evaluations', component: EvaluationsPage, meta: { requiresAuth: true, roles: ['Empleado']} },
  { path: '/evaluations/:id(\\d+)', name: 'evaluation-run', component: EvaluationRun, props: r => ({ id: Number(r.params.id) }), meta: { requiresAuth: true, roles: ['Empleado'] } },
  { path: '/recommendations', component: RecommendationsPage, meta: { requiresAuth: true, roles: ['Empleado'] } },
  { path: '/results', component: ResultsUser, meta: { requiresAuth: true, roles: ['Empleado'] } },
  { path: '/admin', component: AdminPage, meta: { requiresAuth: true, roles: ['Admin'] } },
  { path: '/dash', component: Dashpage, meta: { requiresAuth: true, roles: ['RRHH'] } },
  { path: '/403', name: 'forbidden', component: ForbiddenPage },
  { path: '/:pathMatch(.*)*', redirect: '/home' }
];

const router = createRouter({
  history: createWebHashHistory(),
  routes,
});

// Guard: usa Keycloak
router.beforeEach(async (to, _from, next) => {
  if (!to.meta.requiresAuth) return next();

  // Si Keycloak aún no está autenticado, dispara login
  if (!keycloak?.authenticated) {
    // opcional: vuelve exactamente a la ruta solicitada
    const redirectUri = `${window.location.origin}/#${to.fullPath || '/home'}`;
    keycloak.login({ redirectUri });
    return; // importante: no llames next() después de login()
  }

  // 2) Chequeo de roles (realm o client)
  const auth = useAuthStore()
  const required = to.meta.roles
  if (required && !auth.hasAnyRole(required)) {
    return next({ path: '/403', query: { from: to.fullPath } })
  }

  next()
})


export default router