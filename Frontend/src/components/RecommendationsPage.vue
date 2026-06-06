<template>
  <div class="reco-page">
    <div class="page">
      <!-- NAV -->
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
            <li v-if="isEmpleado"><router-link to="/recommendations" @click="closeMenu">Recomendaciones</router-link>
            </li>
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

      <h1 class="title">Recomendaciones personalizadas</h1>

      <div v-if="loading" class="loading">Cargando…</div>

      <div v-else>
        <p v-if="!items.length" class="empty">
          Aún no hay recomendaciones. Completa tus evaluaciones vigentes.
        </p>

        <section v-for="it in items" :key="it.cuestionario_id" class="card">
          <header class="hdr">
            <h2 class="qtitle">{{ it.tipo }} - {{ it.nombrediagnostico }}</h2>
            <p class="desc" v-if="it.descripcion">{{ it.descripcion }}</p>
            <p class="win" v-if="it.fecha_inicio && it.fecha_fin">
              Vigencia: {{ fmtDate(it.fecha_inicio) }} – {{ fmtDate(it.fecha_fin) }}
            </p>
          </header>

          <div class="status">
            <div class="pill" :class="pillClass(it.riesgo_color)">
              {{ it.riesgo_color ? it.riesgo_color : 'Sin nivel' }}
            </div>
            <div class="total" v-if="it.total !== null && it.total !== undefined">
              Puntaje total: <strong>{{ it.total }}</strong>
            </div>
          </div>

          <p class="action" v-if="it.accion_sugerida">
            {{ it.accion_sugerida }}
          </p>

          <ul class="rec-list" v-if="(it.recursos || []).length">
            <li v-for="r in it.recursos" :key="r.id" class="rec-item">
              <div class="rtype">{{ r.tipo }}</div>
              <div class="rtxt">
                <strong>{{ r.titulo }}</strong>
                <div><a :href="r.enlace" target="_blank" rel="noopener">Abrir recurso</a></div>
              </div>
            </li>
          </ul>

          <p class="no-res" v-else>Sin material asociado a este nivel.</p>
        </section>
      </div>

      <p v-if="toast" class="toast">{{ toast }}</p>
    </div>
  </div>
</template>

<script>
import { api } from '@/services/api'
import { keycloak } from '@/keycloak'
import { useAuthStore } from '@/stores/auth'

export default {
  name: 'RecommendationsPage',
  setup() {
    const auth = useAuthStore()
    return { auth }
  },
  data() {
    return {
      logo: require('@/assets/MENTE LABORAL 2.png'),
      logoutIcon: require('@/assets/logout.png'),
      menuOpen: false,
      items: [],
      loading: true,
      toast: ''
    }
  },
  computed: {
    userName() {
      return this.auth.displayName;
    },
    userInitials() {
      return this.auth.initials || '';
    },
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
    isAdmin() { return this.hasRole('Admin') }
  },
  created() { this.load() },
  methods: {
    async load() {
      try {
        this.loading = true
        const { data } = await api.get('/recommendations')
        this.items = data
      } catch (e) {
        this.toast = `No se pudo cargar: ${e?.response?.data?.detail || e.message}`
        setTimeout(() => (this.toast = ''), 2500)
      } finally {
        this.loading = false
      }
    },
    // evita el desfase de -1 día cuando vienen YYYY-MM-DD
    fmtDate(s) {
      if (!s) return ''
      if (/^\d{4}-\d{2}-\d{2}$/.test(s)) {
        const [y, m, d] = s.split('-').map(Number)
        return `${d}/${m}/${y}`
      }
      return new Date(s).toLocaleDateString('es-GT', { day: 'numeric', month: 'numeric', year: 'numeric' })
    },
    pillClass(color) {
      if (!color) return 'pill-neutral'
      const v = String(color).toLowerCase()
      if (v.includes('rojo')) return 'pill-red'
      if (v.includes('amarillo')) return 'pill-yellow'
      if (v.includes('verde')) return 'pill-green'
      return 'pill-neutral'
    },
    logout() {
      localStorage.removeItem('auth')
      localStorage.removeItem('userName')
      keycloak.logout({ redirectUri: window.location.origin })
    }
  },
  watch: {
    $route() { this.menuOpen = false; } // cierra al navegar
  }
}
</script>

<style scoped>
.reco-page {
  background: #E8FAFF;
  min-height: 100vh;
  padding: 1rem;
  font-family: 'Poppins', system-ui, sans-serif;
}

.page {
  max-width: 1200px;
  margin: 0 auto;
}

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



.user-section {
  display: flex;
  align-items: center;
  gap: .6rem;
}

.user-name {
  color: #023047;
  font-weight: 500;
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

.tabs {
  display: flex;
  gap: 14px
}

.tab {
  padding: 8px 12px;
  border-radius: 10px;
  text-decoration: none;
  color: #0b3b5e;
  background: #f2fbff
}

.tab.active {
  background: #e8f5ff;
  font-weight: 600
}

.user {
  display: flex;
  align-items: center;
  gap: 10px
}

.name {
  color: #022d4b
}

.avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: #0b6aa7;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700
}

.logout {
  background: transparent;
  border: none;
  cursor: pointer
}

.logout-icon {
  width: 24px;
  height: 24px
}

.title {
  text-align: center;
  color: #063b5b;
  margin: 28px 0 16px
}

.loading {
  text-align: center;
  color: #063b5b
}

.card {
  background: #fff;
  border-radius: 16px;
  padding: 16px 18px;
  margin-bottom: 16px;
  box-shadow: 0 10px 26px rgba(2, 48, 71, .08);
  border: 1px solid #e8eef5
}

.hdr {
  text-align: center
}

.qtitle {
  margin: 0;
  color: #072c43
}

.desc {
  color: #334155;
  margin: .25rem 0
}

.win {
  color: #65758b;
  margin: .25rem 0
}

.status {
  display: flex;
  gap: .6rem;
  align-items: center;
  justify-content: center;
  margin: .5rem 0
}

.pill {
  border-radius: 999px;
  padding: .25rem .7rem;
  font-weight: 600
}

.pill-red {
  background: #fee2e2;
  color: #991b1b
}

.pill-yellow {
  background: #fef3c7;
  color: #8a5900
}

.pill-green {
  background: #dcfce7;
  color: #166534
}

.pill-neutral {
  background: #e5e7eb;
  color: #374151
}

.total {
  color: #0f3352
}

.action {
  text-align: center;
  background: #f5fbff;
  border: 1px dashed #cfe8f6;
  border-radius: 12px;
  padding: .6rem;
  color: #0b5580;
  margin: .5rem 0
}

.rec-list {
  list-style: none;
  padding: 0;
  margin: .6rem 0 0;
  display: grid;
  gap: .5rem
}

.rec-item {
  display: flex;
  gap: .6rem;
  align-items: flex-start;
  background: #f8fafc;
  border: 1px solid #e5e7eb;
  border-radius: 10px;
  padding: .5rem .6rem
}

.rtype {
  font-size: .8rem;
  background: #eef7fc;
  border: 1px solid #dbeafe;
  border-radius: 999px;
  padding: .15rem .5rem;
  color: #0b5fad;
  white-space: nowrap
}

.rtxt a {
  color: #0b5fad;
  text-decoration: none
}

.rtxt a:hover {
  text-decoration: underline
}

.no-res {
  text-align: center;
  color: #6b7280
}

.empty {
  text-align: center;
  color: #6b7280;
  background: #F5FCFF;
  border: 1px dashed #cfe8f6;
  border-radius: 12px;
  padding: 1rem
}

.toast {
  position: fixed;
  bottom: 14px;
  right: 14px;
  background: #0b5fad;
  color: #fff;
  padding: .6rem .8rem;
  border-radius: 10px
}
</style>
