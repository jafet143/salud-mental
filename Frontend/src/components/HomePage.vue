<template>
  <div class="home-page">
    <div class="page">
      <nav class="navbar" role="navigation" aria-label="Principal">
        <div class="navbar-inner">
          <router-link to="/" class="brand" @click="closeMenu">
            <img :src="logo" alt="MENTE LABORAL" class="navbar-logo" />
          </router-link>

          <!-- Botón hamburguesa -->
          <button class="nav-toggle" type="button" :aria-expanded="menuOpen.toString()" aria-controls="nav-links"
            @click="toggleMenu">
            <span class="sr-only">Abrir menú</span>
            <span class="hamburger" :class="{ open: menuOpen }" aria-hidden="true"></span>
          </button>

          <ul class="nav-links" :class="{ open: menuOpen }" id="nav-links">
            <li v-if="isEmpleado"><router-link to="/evaluations" @click="closeMenu">Evaluaciones</router-link></li>
            <li v-if="isEmpleado"><router-link to="/recommendations" @click="closeMenu">Recomendaciones</router-link></li>
            <li v-if="isEmpleado"><router-link to="/results" @click="closeMenu">Resultados</router-link></li>

            <!-- RRHH -->
            <li v-if="isRRHH"><router-link to="/dash" @click="closeMenu">Dashboards</router-link></li>

            <!-- Admin -->
            <li v-if="isAdmin"><router-link to="/admin" @click="closeMenu">Administrador</router-link></li>

          </ul>
        </div>

        <!-- Usuario (solo escritorio) -->
        <div class="user-section only-desktop">
          <span class="user-name">{{ userName }}</span>
          <div class="user-avatar">{{ userInitials }}</div>
          <button class="btn-logout" @click="logout" title="Cerrar sesión" aria-label="Cerrar sesión">
            <img :src="logoutIcon" alt="" class="logout-icon" />
          </button>
        </div>

      </nav>

      <div class="content">
        <h2 class="greeting">Bienvenido, {{ userName }}</h2>

        <div class="main-cards">
          <div class="card card-eval">
            <img :src="evalIcon" alt="Autoevaluación" class="icon" />
            <h3>Autoevaluación Emocional</h3>
            <p>Responde periódicamente los cuestionarios para evaluar tu bienestar emocional</p>
            <button class="btn-primary" @click="goTo(evaluationUrl)">Realizar evaluación</button>
          </div>

          <!-- Card “Resultados recientes” -->
          <div class="card card-results">
            <h3>Resultados recientes</h3>

            <MoodFace :mood="topMood" :quiz="topQuiz" :size="120" :label="`Resultado ${topLabel}`" />
            <p class="hint">{{ nombreDiagnosticoAmigable(topQuiz, topMood) }}</p>

            <a href="#" class="link-secondary" @click.prevent="goTo('/results')">
              Ver historial de resultados
            </a>
          </div>

          <div class="card card-rec">
            <img :src="recIcon" alt="Recomendaciones" class="icon" />
            <h3>Recomendaciones</h3>
            <p>Consulta recursos y ejercicios recomendados para ayudarte a mejorar tu bienestar</p>
            <button class="btn-primary" @click="goTo(recommendationsUrl)">Ver recomendaciones</button>
          </div>
        </div>

        <h3 class="section-title">Acceso rápido</h3>
        <div class="quick-cards">
          <div class="quick-card" @click="goTo(contactUrl)">
            <img :src="contactIcon" alt="Contactar" class="quick-icon" />
            <span>Contactar a un profesional</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { keycloak } from '@/keycloak';
import { useAuthStore } from '@/stores/auth';
import { api } from '@/services/api';
import MoodFace from '@/components/MoodFace.vue'

export default {
  name: 'HomePage',

  setup() {
    const auth = useAuthStore();
    return { auth };
  },
  components: { MoodFace },
  data() {
    return {
      logo: require('@/assets/MENTE LABORAL 2.png'),
      logoutIcon: require('@/assets/logout.png'),
      evalIcon: require('@/assets/evaluacion.png'),
      recIcon: require('@/assets/recomendaciones.png'),
      contactIcon: require('@/assets/contactar.png'),
      supportIcon: require('@/assets/apoyo.png'),
      evaluationUrl: '/evaluations',
      resultsUrl: '/results',
      recommendationsUrl: '/recommendations',
      contactUrl: '/contact',
      menuOpen: false,
      topMood: 'neutral',  // 'green' | 'yellow' | 'red'
      topQuiz: 'GEN',      // 'PHQ-9' | 'GAD-7' | 'PSS' | 'BURNOUT'
      topLabel: 'Sin resultados',
    };
  },
  async created() {
    try {
      const { data } = await api.get('/recommendations')
      // Descubre el peor (rojo>amarillo>verde) y usa su cuestionario
      const order = { 'Rojo': 3, 'Amarillo': 2, 'Verde': 1 }
      const best = (data || []).reduce((acc, it) => {
        const rank = order[(it.riesgo_color || '').trim()] || 0
        return rank > (acc.rank || 0) ? { rank, it } : acc
      }, { rank: 0, it: null })

      if (best.it) {
        const color = (best.it.riesgo_color || '').toLowerCase()
        this.topMood = color === 'rojo' ? 'red' : color === 'amarillo' ? 'yellow' : color === 'verde' ? 'green' : 'neutral'
        this.topQuiz = best.it.tipo || 'GEN'
        // etiqueta visible opcional:
        this.topLabel =
          this.topMood === 'red' ? 'Alto' :
            this.topMood === 'yellow' ? 'Moderado' :
              this.topMood === 'green' ? 'Bajo' : '—'
      }
    } catch (e) {
      // ignora/usa defaults
    }
  },
  computed: {
    userName() { return this.auth.displayName },
    userInitials() { return this.auth.initials || '' },

    // helper: busca en realm y (si existiera) en client roles
    hasRole() {
      return (role) => {
        // si tu store ya expone hasRole / hasAnyRole, úsalo:
        if (this.auth?.hasRole?.(role)) return true;
        if (this.auth?.hasClientRole?.(role)) return true;

        // fallback directo desde el token de Keycloak (por si acaso)
        const tp = (keycloak && keycloak.tokenParsed) || {};
        const realm = tp?.realm_access?.roles || [];
        const clientAll = Object.values(tp?.resource_access || {}).flatMap(r => r?.roles || []);
        return [...realm, ...clientAll].includes(role);
      };
    },

    isEmpleado() { return this.hasRole('Empleado') },
    isRRHH() { return this.hasRole('RRHH') },
    isAdmin() { return this.hasRole('Admin') },
  },

  methods: {
    goTo(url) {
      if (this.$router) this.$router.push(url);
      else window.location.href = url;
    }, toggleMenu() { this.menuOpen = !this.menuOpen; },
    closeMenu() { this.menuOpen = false; },
    downloadSupport() {
      const link = document.createElement('a');
      link.href = '/docs/support.pdf';
      link.download = 'recursos_apoyo.pdf';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    },
    logout() {
      localStorage.removeItem('auth');
      localStorage.removeItem('userName');
      keycloak.logout({ redirectUri: window.location.origin });
    },
    nombreDiagnosticoAmigable(q, mood) {
      const map = {
        'PHQ-9': { red: 'Ánimo muy bajo', yellow: 'Ánimo bajo', green: 'Ánimo estable' },
        'GAD-7': { red: 'Ansiedad elevada', yellow: 'Ansiedad moderada', green: 'Ansiedad baja' },
        'PSS': { red: 'Estrés alto', yellow: 'Estrés moderado', green: 'Estrés manejable' },
        'BURNOUT': { red: 'Agotamiento alto', yellow: 'Cansancio moderado', green: 'Energía adecuada' },
      }
      return (map[q]?.[mood] || '').trim()
    }
  },
  watch: {
    $route() { this.menuOpen = false; } // cierra al navegar
  }
};
</script>


<style scoped>
.home-page {
  background-color: #E8FAFF;
  min-height: 100vh;
  padding: 1rem;
  font-family: 'Poppins', sans-serif, system-ui;
}

.page {
  max-width: 1200px;
  margin: 0 auto;
}

/* NAVBAR */
.navbar {
  position: relative;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, .05);
  padding: .75rem 1rem;
  margin: 0 auto 1rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.navbar-inner {
  display: flex;
  align-items: center;
  gap: 1rem;
  min-width: 0;
}

.navbar-logo {
  height: 35px;
}

.nav-links {
  display: flex;
  gap: 1rem;
  list-style: none;
  padding: 0;
  margin: 0;
}

.nav-links a {
  color: #023047;
  text-decoration: none;
  font-weight: 600;
}

.nav-links a.router-link-active {
  text-decoration: underline;
  text-underline-offset: 4px;
}

.user-section {
  display: flex;
  align-items: center;
  gap: .6rem;
}

.user-name {
  color: #023047;
  font-weight: 600;
  white-space: nowrap;
}

.user-avatar {
  width: 36px;
  height: 36px;
  background: #0077b6;
  color: #fff;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
}

.btn-logout {
  background: transparent;
  border: none;
  cursor: pointer;
  padding: 0;
}

.logout-icon {
  width: 26px;
  height: 26px;
}

/* --- boton hamburguesa --- */
.nav-toggle {
  display: none;
  /* visible en móvil */
  background: transparent;
  border: none;
  cursor: pointer;
  width: 44px;
  height: 44px;
  border-radius: 10px;
  align-items: center;
  justify-content: center;
}

.nav-toggle:focus-visible {
  outline: 2px solid #0077b6;
  outline-offset: 2px;
}

/* 3 líneas con pseudo-elementos */
.hamburger {
  position: relative;
  display: block;
  width: 22px;
  height: 2px;
  background: #023047;
  border-radius: 2px;
  transition: background .2s ease;
}

.hamburger::before,
.hamburger::after {
  content: "";
  position: absolute;
  left: 0;
  width: 22px;
  height: 2px;
  background: #023047;
  border-radius: 2px;
  transition: transform .2s ease, top .2s ease, opacity .2s ease;
}

.hamburger::before {
  top: -6px;
}

.hamburger::after {
  top: 6px;
}

/* animación a X */
.hamburger.open {
  background: transparent;
}

.hamburger.open::before {
  top: 0;
  transform: rotate(45deg);
}

.hamburger.open::after {
  top: 0;
  transform: rotate(-45deg);
}

.only-desktop {
  display: flex;
}

/* --- responsive / panel móvil --- */
@media (max-width: 900px) {
  .nav-toggle {
    display: flex;
  }

  /* panel desplegable */
  .nav-links {
    position: absolute;
    left: 0;
    right: 0;
    top: calc(100% + .5rem);
    width: min(960px, 94vw);
    margin: 0 auto;
    flex-direction: column;
    gap: .9rem;
    background: #fff;
    border-radius: 12px;
    box-shadow: 0 20px 60px rgba(0, 0, 0, .12);
    padding: 1rem;
    max-height: 0;
    overflow: hidden;
    opacity: 0;
    pointer-events: none;
    transition: max-height .25s ease, opacity .2s ease;
    z-index: 9999;
  }

  .nav-links.open {
    max-height: 500px;
    opacity: 1;
    pointer-events: auto;
  }

}

/* accesibilidad */
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

/* GRID PRINCIPAL */
.content {
  max-width: 1200px;
  margin: 0 auto;
  display: grid;
  grid-template-columns: 1fr 0.8fr 1fr;
  grid-template-rows: auto auto auto auto;
  gap: 1.5rem;
}

.main-cards {
  display: contents;
}

.greeting {
  grid-column: 1 / -1;
}

.card-eval {
  grid-column: 1;
  grid-row: 2 / 5;
}

.card-results {
  grid-column: 2;
  grid-row: 2;
  font-size: 1.4rem;
}

.card-results .hint {
  font-size: .95rem;
}

.card-rec {
  grid-column: 3;
  grid-row: 2 / 5;
}

.section-title {
  grid-column: 2;
  grid-row: 3;
  align-self: end;
}

.quick-cards {
  grid-column: 2;
  grid-row: 4;
}

/* TARJETAS */
.card {
  background: #fff;
  border-radius: 16px;
  padding: 1.5rem;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.06);
  display: flex;
  flex-direction: column;
  align-items: center;
}

.card-eval {
  background: #F5FCFF;
}

.card-rec {
  background: #FFF9E6;
}

.card h3,
.card h4 {
  margin: 1rem 0 0.5rem;
  color: #023047;
  text-align: center;
}

.card p {
  color: #556874;
  text-align: center;
  margin-bottom: 1.5rem;
  flex-grow: 1;
}

.icon {
  width: 85px;
  height: 85px;
}

/* BOTONES Y DETALLES */
.btn-primary {
  background: #0077b6;
  color: #fff;
  border: none;
  padding: 0.75rem 1.5rem;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s;
}

.btn-primary:hover {
  background: #005f73;
}

.result-circle {
  width: 48px;
  height: 48px;
  border-radius: 50%;
}

.result-circle.moderate {
  background: #FFD166;
}

.link-secondary {
  color: #023047;
  font-size: 0.9rem;
  text-decoration: none;
  margin-top: auto;
}

.link-secondary:hover {
  text-decoration: underline;
}

/* ACCESO RÁPIDO */
.section-title {
  font-size: 1.5rem;
  color: #023047;
  margin: 0;
}

.quick-cards {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.quick-card {
  background: #fff;
  border-radius: 12px;
  padding: 1rem;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
  display: flex;
  align-items: center;
  gap: 1rem;
  cursor: pointer;
}

.quick-card:hover {
  background: #f0f4f8;
}

.quick-icon {
  width: 50px;
  height: 50px;
}

.quick-card span {
  color: #023047;
  text-align: left;
  font-size: 0.95rem;
}

/* RESPONSIVO */
@media (max-width: 992px) {
  .content {
    grid-template-columns: 1fr;
  }

  .card-eval,
  .card-results,
  .card-rec,
  .section-title,
  .quick-cards {
    grid-column: 1;
    grid-row: auto;
  }
}
</style>
