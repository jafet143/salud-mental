<template>
  <div class="eval-page">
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

      <h1 class="title">Evaluaciones pendientes</h1>

      <div v-if="loading" class="loading">Cargando…</div>

      <div v-else class="cards">
  <article
    v-for="(it, i) in safeItems"
    :key="it.cuestionario_id ?? i"
    class="card"
    :class="{ disabled: !it.disponible, done: !!it.completado }"
  >
    <h3 class="card-title">
      {{ it.tipo }}
      <span v-if="it.completado" class="chip done">Completado ✓</span>
      <span v-else-if="!it.disponible" class="chip out">No disponible</span>
    </h3>

    <p class="card-desc">{{ it.descripcion }}</p>

    <p class="window" v-if="it.fecha_inicio && it.fecha_fin">
      Disponible: {{ fmt(it.fecha_inicio) }} – {{ fmt(it.fecha_fin) }}
    </p>

    <button
      v-if="it.disponible"
      class="btn"
      :disabled="!!it.completado"
      :aria-disabled="it.completado ? 'true' : 'false'"
      @click="go(it)"
    >
      {{ it.completado ? 'Realizada' : 'Iniciar' }}
    </button>

    <p v-else class="nope">No disponible</p>
  </article>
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
  name: 'EvaluationsPage',
  setup() {
    const auth = useAuthStore()
    return { auth }
  },
  data() {
    return {
      logo: require('@/assets/MENTE LABORAL 2.png'),
      logoutIcon: require('@/assets/logout.png'),
        menuOpen: false,
        loading: true,
      items: [],
      toast: ''
    }
  },
  computed: {
  userName() { return this.auth.displayName; },
  userInitials() { return this.auth.initials || ''; },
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

  // ← NUEVO: siempre entrega objetos bien formados (evita undefined)
  safeItems() {
    const defaults = {
      cuestionario_id: null,
      tipo: '',
      descripcion: '',
      fecha_inicio: null,
      fecha_fin: null,
      disponible: false,
      completado: false,
    };
    const arr = Array.isArray(this.items) ? this.items : (this.items ? [this.items] : []);
    return arr
      .filter(x => x && typeof x === 'object')
      .map(x => ({ ...defaults, ...x }));
  },
  },
  created() {
    this.load()
  },
    toggleMenu() { this.menuOpen = !this.menuOpen; },
    closeMenu() { this.menuOpen = false; },
  methods: {

  toggleMenu() { this.menuOpen = !this.menuOpen; },
  closeMenu() { this.menuOpen = false; },

  async load() {
    try {
      this.loading = true
      const { data } = await api.get('/evaluations/pending') // o /status si quieres ver completados
      this.items = data ?? []
    } catch (e) {
      this.toast = `No se pudo cargar: ${e?.response?.data?.detail || e.message}`
      setTimeout(() => (this.toast = ''), 2500)
    } finally {
      this.loading = false
    }
  },

  fmt(s) {
    if (!s) return "";
    if (/^\d{4}-\d{2}-\d{2}$/.test(s)) {
      const [y, m, d] = s.split("-").map(Number);
      return `${d}/${m}/${y}`;
    }
    return new Date(s).toLocaleDateString("es-GT", { day: "numeric", month: "numeric", year: "numeric" });
  },

  go(it) {
    if (!it) return
    if (!it.disponible) {
      this.toast = 'La evaluación no está disponible.'
      setTimeout(() => (this.toast = ''), 2000)
      return
    }
    if (it.completado) {
      this.toast = 'Esta evaluación ya fue completada en la ventana vigente.'
      setTimeout(() => (this.toast = ''), 2000)
      return
    }
    const id = it.cuestionario_id ?? it.id
    if (!id) {
      console.error('Card sin cuestionario_id:', it)
      return
    }
    this.$router.push({ name: 'evaluation-run', params: { id } })
  },

  logout() {
    localStorage.removeItem('auth')
    localStorage.removeItem('userName')
    keycloak.logout({ redirectUri: window.location.origin })
  }
  },  watch: {
    $route() { this.menuOpen = false; } // cierra al navegar
  }
}
</script>

<style scoped>
.eval-page {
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


.title {
  text-align: center;
  color: #063b5b;
  margin: 28px 0 16px;
}

.loading {
  text-align: center;
  color: #063b5b;
}

.cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 18px;
}

.card {
  background: #fff;
  border-radius: 16px;
  padding: 22px;
  box-shadow: 0 10px 26px rgba(2, 48, 71, .08);
  border: 1px solid #e8eef5;
}

.card.disabled {
  opacity: .6;
}

.card-title {
  font-size: 28px;
  margin: 0 0 8px;
  color: #072c43;
  text-align: center;
}

.card-desc {
  color: #334155;
  text-align: center;
  min-height: 44px;
}

.window {
  color: #65758b;
  text-align: center;
  margin: 16px 0 14px;
}

.btn {
  width: 100%;
  border: none;
  border-radius: 12px;
  padding: 14px;
  background: #0b56a5;
  color: #fff;
  font-weight: 600;
  cursor: pointer;
}

.btn:hover {
  filter: brightness(.95);
}

.nope {
  text-align: center;
  color: #8b98a7;
  font-weight: 600;
}

.toast {
  margin-top: 10px;
  color: #0a7b28;
}

.chip {
  padding: .25rem .5rem;
  border-radius: 9999px;
  font-size: .75rem;
  margin-left: .5rem;
}
.chip.done { background: #e6ffe9; border: 1px solid #2ea043; }
.chip.out  { background: #f3f4f6; border: 1px solid #cbd5e1; }


@media (max-width: 980px) {
  .cards {
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 640px) {
  .cards {
    grid-template-columns: 1fr;
  }
}
</style>
