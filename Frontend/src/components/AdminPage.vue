<template>
  <div class="admin-page">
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



      <!-- TÍTULO -->
      <h2 class="greeting">Administrador, {{ userName }}</h2>
      <!-- CONFIG -->
      <section class="section">
        <header class="section-header">
          <h3>Configuración de cuestionarios</h3>
          <button class="btn" @click="guardar" :disabled="saving">
            {{ saving ? 'Guardando…' : 'Guardar cambios' }}
          </button>
        </header>


        <!-- Tarjetas en grid -->
        <div class="q-grid">
          <div v-for="item in config" :key="item.cuestionario_id" class="q-card">
            <div class="q-head">
              <div class="q-title">
                <span class="q-dot"></span>
                <h4>{{ item.tipo }}</h4>
              </div>
              <label class="switch">
                <input type="checkbox" v-model="item.activo" />
                <span class="slider"></span>
                <span class="switch-label">Activo</span>
              </label>
            </div>

            <!-- salto de línea para periodicidad -->
            <div class="q-period">
              <label>Periodicidad (días)</label>
              <input type="number" min="1" v-model.number="item.periocidad_dias" />
            </div>

            <!-- Umbrales -->
            <div class="thresholds">
              <div class="tbl-header">Umbrales de alerta — {{ item.tipo }}</div>
              <table class="tbl">
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Desde</th>
                    <th>Hasta</th>
                    <th>Color</th>
                    <th>Acción sugerida</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(n, idx) in item.niveles" :key="n.riesgo_id || idx">
                    <td>{{ idx + 1 }}</td>
                    <td><input type="number" v-model.number="n.rango_min" /></td>
                    <td><input type="number" v-model.number="n.rango_max" /></td>
                    <td>
                      <select v-model="n.color">
                        <option>Verde</option>
                        <option>Amarillo</option>
                        <option>Rojo</option>
                      </select>
                    </td>
                    <td>
                      <input type="text" v-model="n.accion_sugerida"
                        placeholder="p. ej. Respiración 4-7-8, derivación, etc." />
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div><!-- /q-card -->
        </div>

        <p v-if="toast" class="toast">{{ toast }}</p>
      </section>

      <!-- MATERIALES -->
      <section class="section">
        <h3>Material de apoyo</h3>


        <form class="res-form" @submit.prevent="crearRecurso">
          <div class="grid">
            <label>Tipo
              <select v-model="recurso.tipo" required>
                <option>Lectura</option>
                <option>Video</option>
                <option>Audio</option>
              </select>
            </label>
            <label>Título
              <input v-model="recurso.titulo" required />
            </label>
            <label>Enlace
              <input v-model="recurso.enlace" type="url" required />
            </label>
            <label class="full">Riesgos aplicables
              <select v-model="recurso.riesgo_ids" multiple size="8" @change="logRiesgosCrear">
                <option v-for="opt in opcionesRiesgo" :key="opt.value" :value="String(opt.value)">
                  {{ opt.label }}
                </option>
              </select>
              <!-- Debug opcional para ver el v-model -->
              <div class="muted">seleccionados: {{ recurso.riesgo_ids }}</div>
            </label>

          </div>
          <div class="actions">
            <button class="btn" type="submit">Agregar recurso</button>
          </div>
        </form>

        <h4>Recursos registrados</h4>
        <ul class="rec-list" v-if="recursos.length">
          <li v-for="r in recursos" :key="r.id" class="rec-item">
            <div class="rec-left">
              <strong>{{ r.titulo }}</strong>
              <small>({{ (r.tipo || '').toLowerCase() }})</small>
              <div><a :href="r.enlace" target="_blank" rel="noopener">Abrir</a></div>
            </div>

            <div class="rec-actions">
              <button class="btn btn-outline" type="button" @click.stop.prevent="abrirEditar(r)">Editar</button>
              <button class="btn btn-danger" type="button" @click="abrirConfirmEliminar(r)"
                :disabled="deletingId === r.id">
                {{ deletingId === r.id ? 'Eliminando…' : 'Eliminar' }}
              </button>
            </div>
          </li>
        </ul>


        <p v-else class="empty">Aún no hay recursos registrados.</p>
      </section>

      <!-- MODAL MINIMO -->
      <!-- MODAL EDICIÓN -->

      <teleport to="body">
        <div v-if="modalEditOpen" class="modal-overlay" @click.self="cerrarEditar">
          <div class="ml-modal" role="dialog" aria-modal="true">
            <div class="modal-header">
              <h4>Editar recurso</h4>
              <button class="icon-btn" type="button" @click="cerrarEditar">✕</button>
            </div>

            <div class="modal-body">
              <div class="grid">
                <label>Tipo
                  <select v-model="editRecurso.tipo" required>
                    <option>Lectura</option>
                    <option>Video</option>
                    <option>Audio</option>
                  </select>
                </label>

                <label>Título
                  <input v-model="editRecurso.titulo" required />
                </label>

                <label>Enlace
                  <input v-model="editRecurso.enlace" type="url" required />
                </label>

                <label class="full">Riesgos aplicables
                  <select v-model="editRecurso.riesgo_ids" multiple size="8" @change="logRiesgosEditar">
                    <option v-for="opt in opcionesRiesgo" :key="opt.value" :value="String(opt.value)">
                      {{ opt.label }}
                    </option>
                  </select>
                  <div class="muted">seleccionados: {{ editRecurso.riesgo_ids }}</div>
                </label>


              </div>
            </div>

            <div class="modal-footer">
              <button class="btn btn-outline" type="button" @click="cerrarEditar">Cancelar</button>
              <button class="btn" type="button" @click="guardarEdicion">Guardar cambios</button>
            </div>
          </div>
        </div>
      </teleport>



      <!-- Diálogo Confirmación Eliminar -->
      <teleport to="body">
        <div v-if="confirmOpen" class="modal-overlay" @click.self="cerrarConfirm">
          <div class="dialog">
            <h4>Eliminar recurso</h4>
            <p>¿Seguro que deseas eliminar <strong>{{ recursoAEliminar?.titulo }}</strong>? Esta acción no se puede
              deshacer.</p>
            <div class="dialog-actions">
              <button class="btn btn-outline" type="button" @click="cerrarConfirm">Cancelar</button>
              <button class="btn btn-danger" type="button" @click="confirmarEliminar">
                {{ deletingId === recursoAEliminar?.id ? 'Eliminando…' : 'Eliminar' }}
              </button>
            </div>
          </div>
        </div>
      </teleport>

    </div>
  </div>
</template>

<script>
import { api } from '@/services/api';
import { keycloak } from '@/keycloak';
import { useAuthStore } from '@/stores/auth';

export default {
  name: 'AdminPage',
  setup() {
    const auth = useAuthStore();
    return { auth };
  },
  data() {
    return {
      logo: require('@/assets/MENTE LABORAL 2.png'),
      logoutIcon: require('@/assets/logout.png'),
      menuOpen: false,

      // Config de cuestionarios
      config: [],
      saving: false,
      toast: '',

      // Recursos
      recursos: [],
      recurso: { tipo: 'Video', titulo: '', enlace: '', riesgo_id: [] },
      opcionesRiesgo: [],
      modalEditOpen: false,
      editLoading: false,
      editRecurso: { id: null, tipo: 'Video', titulo: '', enlace: '', riesgo_ids: [] },
      confirmOpen: false,
      recursoAEliminar: null,
      deletingId: null,
    };
  },
  computed: {
    userName() {
      return this.auth.displayName;
    },
    userInitials() {
      return this.auth.initials || '';
    }, hasRole() {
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
  async created() {
    await this.cargarConfig();
    await this.cargarRecursos();
  },
  methods: {
    logout() {
      localStorage.removeItem('auth');
      localStorage.removeItem('userName');
      keycloak.logout({ redirectUri: window.location.origin });
    },
    toggleMenu() { this.menuOpen = !this.menuOpen; },
    closeMenu() { this.menuOpen = false; },

    // -------- CONFIG CUESTIONARIOS --------
    async cargarConfig() {
      const { data } = await api.get('/admin/config');
      this.config = data;

      // Construir catálogo de riesgos desde los niveles
      const opts = [];
      if (Array.isArray(data)) {
        data.forEach(c => {
          (c.niveles || []).forEach(n => {
            opts.push({
              value: n.riesgo_id,
              label: `${c.tipo ?? 'Nivel'}: ${n.color} [${n.rango_min}-${n.rango_max}]`
            });
          });
        });
      } else if (data && typeof data === 'object') {
        (data.niveles || []).forEach(n => {
          opts.push({
            value: n.riesgo_id,
            label: `${n.color} [${n.rango_min}-${n.rango_max}]`
          });
        });
      }
      this.opcionesRiesgo = opts;

      // ⬇️ snapshot de periodicidad
      const base = {};
      (data || []).forEach(c => {
        base[c.cuestionario_id] = Number.isFinite(Number(c.periocidad_dias))
          ? Number(c.periocidad_dias)
          : null;
      });
      this.basePeriocidad = base;
    },


    async guardar() {
      try {
        this.saving = true;

        const toIntOrNull = (v) => {
          const n = Number(v);
          return Number.isFinite(n) ? n : null;
        };

        // 1) Validación: si activo=true, usa valor EFECTIVO (input o snapshot)
        for (const c of this.config) {
          if (c.activo) {
            const inputVal = toIntOrNull(c.periocidad_dias);
            const snapshot = this.basePeriocidad?.[c.cuestionario_id] ?? null;
            const pEfectivo = inputVal ?? snapshot;  // cae al snapshot si input está vacío

            if (!(Number.isInteger(pEfectivo) && pEfectivo >= 1)) {
              this.toast = `La periodicidad de ${c.tipo} debe ser un entero ≥ 1`;
              this.saving = false;
              return;
            }
          }
        }

        // 2) Payload: NUNCA mandes null en periocidad_dias (para no borrarlo si está inactivo)
        const payload = (this.config || []).map(c => {
          const inputVal = toIntOrNull(c.periocidad_dias);
          const snapshot = this.basePeriocidad?.[c.cuestionario_id] ?? null;
          const pEfectivo = inputVal ?? snapshot;

          return {
            cuestionario_id: c.cuestionario_id,
            activo: !!c.activo,
            periocidad_dias: pEfectivo,  // siempre número o (si no tienes NOT NULL) null explícito
            ventana_vigencia_dias: toIntOrNull(c.ventana_vigencia_dias),
            niveles: (c.niveles || []).map(n => ({
              riesgo_id: n.riesgo_id || null,
              rango_min: toIntOrNull(n.rango_min),
              rango_max: toIntOrNull(n.rango_max),
              color: n.color,
              accion_sugerida: n.accion_sugerida || null
            })),
          };
        });

        await api.put('/admin/config', payload);
        this.toast = 'Cambios guardados';
        setTimeout(() => (this.toast = ''), 3000);
        await this.cargarConfig();
      } finally {
        this.saving = false;
      }
    },


    // -------- RECURSOS --------
    async cargarRecursos() {
      const { data } = await api.get('/admin/recursos');
      this.recursos = data;
    },

    async crearRecurso() {
      if (!this.recurso.tipo || !this.recurso.titulo || !this.recurso.enlace) {
        this.toast = 'Completa tipo, título y enlace'; return;
      }
      // 👇 convierte strings -> números y limpia vacíos
      const riesgo_ids = Array.isArray(this.recurso.riesgo_ids)
        ? this.recurso.riesgo_ids
          .filter(v => v !== '' && v != null)
          .map(v => Number(v))
          .filter(n => Number.isInteger(n))
        : [];

      const payload = {
        tipo: this.recurso.tipo,
        titulo: this.recurso.titulo.trim(),
        enlace: this.recurso.enlace.trim(),
        riesgo_ids,
      };
      console.log('POST /admin/recursos payload =>', payload);

      const { data } = await api.post('/admin/recursos', payload);
      this.recursos.unshift(data);
      this.recurso = { tipo: 'Video', titulo: '', enlace: '', riesgo_ids: [] };
      this.toast = 'Recurso agregado';
      setTimeout(() => (this.toast = ''), 2000);
    },

    mapRiesgos(ids) {
      const dict = Object.fromEntries(this.opcionesRiesgo.map(o => [o.value, o.label]));
      return (ids || []).map(id => dict[id]).filter(Boolean);
    },

    // -------- MODAL EDITAR --------

    normalizeTipo(t) {
      if (!t) return 'Video';
      const v = String(t).toLowerCase();
      if (v === 'video') return 'Video';
      if (v === 'audio') return 'Audio';
      return 'Lectura';
    },

    async abrirEditar(r) {
      // Abre el modal primero, aun si hay problemas con el id
      this.modalEditOpen = true;

      const id = r?.id ?? r?.ID ?? r?.recurso_id ?? null;

      this.editRecurso = {
        id,
        tipo: this.normalizeTipo(r?.tipo),
        titulo: r?.titulo ?? '',
        enlace: r?.enlace ?? '',
        // tolera 'riesgo_ids' o 'riesgo_id'
        riesgo_ids: Array.isArray(r?.riesgo_ids)
          ? r.riesgo_ids.map(Number)
          : Array.isArray(r?.riesgo_id)
            ? r.riesgo_id.map(Number)
            : [],
      };

      // Si realmente NO hay id (null o undefined), nos quedamos con el modal abierto
      if (id == null) return;

      try {
        this.editLoading = true;
        const { data } = await api.get(`/admin/recursos/${id}`);
        this.editRecurso = {
          id: data.id,
          tipo: this.normalizeTipo(data.tipo),
          titulo: data.titulo ?? '',
          enlace: data.enlace ?? '',
          riesgo_ids: Array.isArray(data.riesgo_ids) ? data.riesgo_ids.map(Number) : [],
        };
      } catch (err) {
        this.toast = `No se pudo cargar el detalle: ${err?.response?.data?.detail || err.message}`;
        setTimeout(() => (this.toast = ''), 2500);
      } finally {
        this.editLoading = false;
      }
    },

    cerrarEditar() {
      this.modalEditOpen = false;
      this.editRecurso = { id: null, tipo: 'Video', titulo: '', enlace: '', riesgo_ids: [] };
    },

    async guardarEdicion() {
      const b = this.editRecurso;
      if (!b?.id) { this.toast = 'Falta ID de recurso'; return; }
      if (!b.titulo?.trim() || !b.enlace?.trim()) {
        this.toast = 'Completa título y enlace'; return;
      }
      const riesgo_ids = Array.isArray(b.riesgo_ids)
        ? b.riesgo_ids
          .filter(v => v !== '' && v != null)
          .map(v => Number(v))
          .filter(n => Number.isInteger(n))
        : [];

      const payload = {
        tipo: b.tipo,
        titulo: b.titulo.trim(),
        enlace: b.enlace.trim(),
        riesgo_ids,
      };
      console.log('PUT /admin/recursos/:id payload =>', payload);

      const { data } = await api.put(`/admin/recursos/${b.id}`, payload);
      const i = this.recursos.findIndex(x => x.id === b.id);
      if (i !== -1) this.recursos.splice(i, 1, data);
      this.toast = 'Recurso actualizado';
      setTimeout(() => (this.toast = ''), 2000);
      this.cerrarEditar();
    },



    // -------- DIÁLOGO ELIMINAR --------
    abrirConfirmEliminar(r) {
      this.recursoAEliminar = r;
      this.confirmOpen = true;
    },
    cerrarConfirm() {
      this.confirmOpen = false;
      this.recursoAEliminar = null;
    },
    async confirmarEliminar() {
      if (!this.recursoAEliminar) return;
      const id = this.recursoAEliminar.id;
      this.deletingId = id;
      try {
        await api.delete(`/admin/recursos/${id}`);
        this.recursos = this.recursos.filter(x => x.id !== id);
        this.toast = 'Recurso eliminado';
        setTimeout(() => (this.toast = ''), 2000);
      } catch (err) {
        this.toast = `Error al eliminar: ${err?.response?.data?.detail || err.message}`;
      } finally {
        this.deletingId = null;
        this.cerrarConfirm();
      }
    },
  },
  watch: {
    $route() { this.menuOpen = false; } // cierra al navegar
  }
};
</script>

<style scoped>
/* ===== Layout base ===== */
.admin-page {
  background: #E8FAFF;
  min-height: 100vh;
  padding: 1rem;
  font-family: 'Poppins', system-ui, sans-serif;
}

.page {
  max-width: 1200px;
  margin: 0 auto;
}

/* ===== Navbar ===== */
/* --- base --- */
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

/* ===== Secciones ===== */
.greeting {
  color: #023047;
  margin: .5rem 0 1rem;
  font-weight: 600;
}

.section {
  background: #fff;
  border-radius: 16px;
  padding: 1rem;
  margin-bottom: 1rem;
  box-shadow: 0 6px 20px rgba(0, 0, 0, .06);
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: .75rem;
  margin-bottom: .6rem;
}

/* ===== Botones ===== */
.btn {
  background: #0077b6;
  color: #fff;
  border: none;
  padding: .6rem 1rem;
  border-radius: 10px;
  cursor: pointer;
  transition: filter .15s;
  white-space: nowrap;
}

.btn:hover {
  filter: brightness(.93);
}

.btn-outline {
  background: #fff;
  color: #0b5580;
  border: 1px solid #cfe8f6;
}

.btn-outline:hover {
  background: #f5fbff;
}

.btn-danger {
  background: #dc2626;
  color: #fff;
  border: none;
}

.btn-danger:hover {
  filter: brightness(.95);
}

/* ===== Tarjetas de cuestionario ===== */
.q-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(280px, 1fr));
  gap: 1rem;
}

.q-card {
  background: #F5FCFF;
  border-radius: 14px;
  padding: .9rem 1rem;
}

.q-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: .75rem;
  flex-wrap: wrap;
}

.q-title {
  display: flex;
  align-items: center;
  gap: .6rem;
}

.q-title h4 {
  margin: 0;
  color: #023047;
}

.q-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: #0077b6;
  box-shadow: 0 0 0 4px rgba(0, 119, 182, .15);
}

.switch {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: .5rem;
}

.switch input {
  display: none;
}

.slider {
  width: 44px;
  height: 24px;
  background: #cbd5e1;
  border-radius: 16px;
  position: relative;
  transition: .2s;
}

.slider::after {
  content: "";
  position: absolute;
  width: 18px;
  height: 18px;
  top: 3px;
  left: 3px;
  background: #fff;
  border-radius: 50%;
  transition: .2s;
}

input:checked+.slider {
  background: #0077b6;
}

input:checked+.slider::after {
  transform: translateX(20px);
}

.switch-label {
  color: #023047;
  font-size: .9rem;
}

/* Periodicidad */
.q-period {
  display: flex;
  align-items: center;
  gap: .5rem;
  margin: .6rem 0 .2rem;
}

.q-period input {
  width: 120px;
}

/* ===== Tabla de umbrales ===== */
.tbl-header {
  font-weight: 600;
  color: #023047;
  margin: .3rem 0 .4rem;
}

.tbl {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0 6px;
}

.tbl th {
  text-align: left;
  color: #4b5563;
  font-weight: 600;
  padding: .35rem .45rem;
}

.tbl td {
  background: #fff;
  padding: .35rem .45rem;
  border-top: 1px solid #e5e7eb;
  border-bottom: 1px solid #e5e7eb;
}

.tbl td:first-child {
  border-left: 1px solid #e5e7eb;
  border-top-left-radius: 8px;
  border-bottom-left-radius: 8px;
  width: 46px;
}

.tbl td:last-child {
  border-right: 1px solid #e5e7eb;
  border-top-right-radius: 8px;
  border-bottom-right-radius: 8px;
}

.tbl input,
.tbl select {
  width: 100%;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  padding: .38rem .5rem;
  background: #fff;
}

/* ===== Toast ===== */
.toast {
  margin-top: .5rem;
  color: #0a7b28;
}

/* ===== Material de apoyo ===== */
.res-form .grid {
  display: grid;
  gap: .75rem;
  grid-template-columns: 160px 1fr 1fr;
}

.res-form .grid .full {
  grid-column: 1 / -1;
}

.res-form select[multiple] {
  width: 100%;
  min-height: 180px;
}

.actions {
  margin-top: .5rem;
}

.rec-list {
  list-style: none;
  padding: 0;
  margin: .5rem 0 0;
}

.rec-item {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  padding: .6rem 0;
  border-bottom: 1px dashed #e5e7eb;
}

.rec-left a {
  color: #0077b6;
  text-decoration: none;
}

.rec-left a:hover {
  text-decoration: underline;
}

.rec-actions {
  display: flex;
  align-items: center;
  gap: .5rem;
}

.rec-tags {
  display: flex;
  flex-wrap: wrap;
  gap: .35rem;
}

.tag {
  background: #eef7fc;
  color: #005f73;
  padding: .18rem .55rem;
  border-radius: 999px;
  font-size: .8rem;
}

.empty {
  background: #F5FCFF;
  border: 1px dashed #cfe8f6;
  border-radius: 12px;
  padding: .8rem;
  color: #475569;
}

/* ===== Responsividad ===== */
@media (max-width: 1024px) {
  .navbar {
    padding: .65rem .9rem;
  }

  .nav-links {
    gap: .7rem;
  }
}

@media (max-width: 900px) {
  .q-grid {
    grid-template-columns: 1fr;
  }

  .res-form .grid {
    grid-template-columns: 1fr;
  }

  .q-period input {
    width: 100%;
    max-width: 200px;
  }
}

@media (max-width: 640px) {
  .navbar {
    flex-wrap: wrap;
    gap: .6rem;
  }

  .user-name {
    display: none;
  }

  /* compacta cabecera */
  .section {
    padding: .9rem;
  }

  .tbl th,
  .tbl td {
    padding: .3rem .4rem;
  }

  .btn {
    padding: .55rem .9rem;
  }
}

@media (max-width: 420px) {
  .nav-links {
    font-size: .95rem;
  }

  .q-head {
    gap: .5rem;
  }

  .switch-label {
    display: none;
  }
}
</style>
<style>
/* ===== MODALES (global, por <teleport>) ===== */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(2, 48, 71, .35);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
  z-index: 9999;
}

/* antes: .modal, .dialog { ... } */
.ml-modal,
.dialog {
  width: min(720px, 95vw);
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, .18);
}

/* antes: .modal .grid { ... } */
.ml-modal .grid {
  display: grid;
  gap: .75rem;
  grid-template-columns: 160px 1fr 1fr;
}

.ml-modal .grid .full {
  grid-column: 1 / -1;
}

.ml-modal select[multiple] {
  width: 100%;
  min-height: 180px;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: .9rem 1.1rem;
  border-bottom: 1px solid #eef2f7;
}

.modal-header h4 {
  margin: 0;
  color: #023047;
}

.icon-btn {
  background: transparent;
  border: none;
  font-size: 1.1rem;
  cursor: pointer;
  color: #64748b;
}

.modal-body {
  padding: 1rem 1.1rem;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: .6rem;
  padding: .9rem 1.1rem;
  border-top: 1px solid #eef2f7;
}

.dialog {
  width: min(520px, 95vw);
  padding: 1rem 1.1rem;
}

.dialog h4 {
  margin: .2rem 0 .4rem;
  color: #1f2937;
}

.dialog p {
  color: #374151;
}

.dialog-actions {
  display: flex;
  justify-content: flex-end;
  gap: .6rem;
  margin-top: .8rem;
}

/* Responsive modal */
/* media queries */
@media (max-width: 720px) {
  .ml-modal .grid {
    grid-template-columns: 1fr;
  }
}

/* (opcional) por si hay animaciones */
@media (prefers-reduced-motion: reduce) {

  .modal-overlay,
  .ml-modal,
  .dialog {
    transition: none !important;
  }
}
</style>
