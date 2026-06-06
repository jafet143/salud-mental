<template>
  <div class="results-page">
    <div class="page">
      <!-- NAVBAR -->
      <nav class="navbar" role="navigation" aria-label="Principal">
        <div class="navbar-inner">
          <router-link to="/" class="brand" @click="closeMenu">
            <img :src="logo" alt="MENTE LABORAL" class="navbar-logo" />
          </router-link>

          <button class="nav-toggle" type="button" :aria-expanded="menuOpen.toString()" aria-controls="nav-links" @click="toggleMenu">
            <span class="sr-only">Abrir menú</span>
            <span class="hamburger" :class="{ open: menuOpen }" aria-hidden="true"></span>
          </button>

          <ul class="nav-links" :class="{ open: menuOpen }" id="nav-links">
            <li v-if="isEmpleado"><router-link to="/evaluations" @click="closeMenu">Evaluaciones</router-link></li>
            <li v-if="isEmpleado"><router-link to="/recommendations" @click="closeMenu">Recomendaciones</router-link></li>
            <li v-if="isEmpleado"><router-link to="/results" @click="closeMenu">Resultados</router-link></li>
            <li v-if="isRRHH"><router-link to="/dash" class="router-link-active" @click="closeMenu">Dashboards</router-link></li>
            <li v-if="isAdmin"><router-link to="/admin" @click="closeMenu">Administrador</router-link></li>
          </ul>
        </div>

        <div class="user-section only-desktop">
          <span class="user-name">{{ userName }}</span>
          <div class="user-avatar">{{ userInitials }}</div>
          <button class="btn-logout" @click="logout" title="Cerrar sesión" aria-label="Cerrar sesión">
            <img :src="logoutIcon" alt="" class="logout-icon" />
          </button>
        </div>
      </nav>

      <!-- FILTROS + KPIs -->
      <header class="filters-bar">
        <div class="filters">
          <label>
            Formulario
            <select v-model="selectedTipo">
              <option value="">Todos</option>
              <option value="PHQ-9">PHQ-9</option>
              <option value="GAD-7">GAD-7</option>
              <option value="PSS">PSS</option>
              <option value="BURNOUT">BURNOUT</option>
            </select>
          </label>

          <label>
            Departamento
            <select v-model.number="selectedDept">
              <option :value="null">Todos</option>
              <option v-for="d in departments" :key="d.id" :value="d.id">{{ d.nombre }}</option>
            </select>
          </label>

          <label>
            Desde
            <input type="date" v-model="dateFrom" />
          </label>

          <label>
            Hasta
            <input type="date" v-model="dateTo" />
          </label>

          <button class="btn" @click="fetchAll">Aplicar</button>
        </div>

        <div class="kpis">
          <div class="kpi">
            <div class="kpi-title">Personas</div>
            <div class="kpi-value">{{ totals.total_personas }}</div>
          </div>
          <div class="kpi">
            <div class="kpi-title">Departamentos</div>
            <div class="kpi-value">{{ (porDepartamento && porDepartamento.length) || 0 }}</div>
          </div>
          <div class="kpi">
            <div class="kpi-title">Registros</div>
            <div class="kpi-value">{{ totals.con_respuestas }}</div>
          </div>

          <div class="legend">
            <span class="dot green"></span> Verde
            <span class="dot yellow"></span> Amarillo
            <span class="dot red"></span> Rojo
          </div>
        </div>
      </header>

      <!-- GRAFICOS -->
      <section class="grid">
        <div class="card">
          <h3>Distribución por color (por departamento)</h3>
          <div ref="distEl" class="chart"></div>
        </div>

        <div class="card">
          <h3>Tendencia de puntaje promedio</h3>
          <div v-if="!hasTrend" class="nodata">Sin datos en el rango/filters actuales.</div>
          <div v-else ref="trendEl" class="chart"></div>
        </div>
      </section>

      <!-- TABLA + EXPORT -->
      <section class="table-wrap">
        <div class="table-actions">
          <button class="btn-outline" @click="exportCSV">Exportar CSV</button>
          <button class="btn-outline" @click="exportJSON">Exportar JSON</button>
        </div>
        <table>
          <thead>
            <tr>
              <th>Departamento</th>
              <th>Personas</th>
              <th>Verde</th>
              <th>Amarillo</th>
              <th>Rojo</th>
              <th>Sin datos</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in porDepartamento" :key="r.departamento_id">
              <td>{{ r.departamento }}</td>
              <td>{{ r.personas }}</td>
              <td>{{ r.verde }}</td>
              <td>{{ r.amarillo }}</td>
              <td>{{ r.rojo }}</td>
              <td>{{ r.sin_datos }}</td>
            </tr>
          </tbody>
        </table>
      </section>

      <p v-if="toast" class="toast">{{ toast }}</p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import * as echarts from 'echarts'
import { api } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { keycloak } from '@/keycloak'

/* ------------ Navbar / auth ------------ */
const auth = useAuthStore()
const logo = require('@/assets/MENTE LABORAL 2.png')
const logoutIcon = require('@/assets/logout.png')

const userName = computed(() => auth.displayName || 'Recursos Humanos')
const userInitials = computed(() => auth.initials || 'RH')
const isAdmin = computed(() => auth.hasRole?.('Admin') || auth.hasClientRole?.('Admin') || false)
const isRRHH  = computed(() => auth.hasAnyRole?.(['RRHH']) || true)
const isEmpleado = computed(() => auth.hasAnyRole?.(['Empleado']) || false)

const menuOpen = ref(false)
const toggleMenu = () => { menuOpen.value = !menuOpen.value }
const closeMenu = () => { menuOpen.value = false }
const logout = () => {
  localStorage.removeItem('auth')
  localStorage.removeItem('userName')
  keycloak.logout({ redirectUri: window.location.origin })
}

/* ------------ Filtros (estado real) ------------ */
const todayISO = () => new Date().toISOString().slice(0,10)
const twoMonthsAgoISO = () => { const d=new Date(); d.setMonth(d.getMonth()-2); return d.toISOString().slice(0,10) }

const tipo  = ref('')
const depto = ref(null)
const desde = ref(twoMonthsAgoISO())
const hasta = ref(todayISO())

/* Proxies para el template (corrigen el v-model) */
const selectedTipo = computed({
  get: () => tipo.value,
  set: v  => { tipo.value = v || '' }
})
const selectedDept = computed({
  get: () => depto.value,
  set: v  => { depto.value = v ?? null }
})
const dateFrom = computed({
  get: () => desde.value,
  set: v  => { desde.value = v }
})
const dateTo = computed({
  get: () => hasta.value,
  set: v  => { hasta.value = v }
})

/* ------------ Estado ------------ */
const loading = ref(false)
const toast = ref('')

/* Datos backend */
const totals = ref({ total_personas:0, con_respuestas:0, verde:0, amarillo:0, rojo:0 })
const porDepartamento = ref([])               // lista para tabla / barras
const trendSeries = ref([])                   // [{fecha:'YYYY-MM-DD', promedio:number}]
const departments = ref([])                   // para el <select>

/* Helpers */
const toISO = d => d ? new Date(d).toISOString().slice(0,10) : null
const fmt = iso => {
  if (!iso) return ''
  const [y,m,d] = iso.split('-')
  return `${d}/${m}/${y}`
}
const hasTrend = computed(() => Array.isArray(trendSeries.value) && trendSeries.value.length > 0)

/* ------------ Gráficas ------------ */
const distEl = ref(null)
const trendEl = ref(null)
let distChart = null
let trChart = null

function disposeCharts () {
  if (distChart) { distChart.dispose(); distChart = null }
  if (trChart)   { trChart.dispose(); trChart = null }
}
function handleResize () {
  distChart && distChart.resize()
  trChart && trChart.resize()
}

function renderDistribucion () {
  if (!distEl.value) return
  if (!distChart) {
    distChart = echarts.init(distEl.value)
    window.addEventListener('resize', handleResize)
  }
  const cats = (porDepartamento.value || []).map(x => x.departamento)
  const verde    = (porDepartamento.value || []).map(x => x.verde)
  const amarillo = (porDepartamento.value || []).map(x => x.amarillo)
  const rojo     = (porDepartamento.value || []).map(x => x.rojo)

  distChart.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type:'shadow' } },
    legend: { top: 0 },
    grid: { left: 30, right: 20, top: 40, bottom: 28 },
    xAxis: { type:'category', data: cats, axisTick:{show:false} },
    yAxis: { type:'value', name:'Personas' },
    series: [
      { name:'Verde',    type:'bar', stack:'t', data: verde,    itemStyle:{color:'#34d399'} },
      { name:'Amarillo', type:'bar', stack:'t', data: amarillo, itemStyle:{color:'#f59e0b'} },
      { name:'Rojo',     type:'bar', stack:'t', data: rojo,     itemStyle:{color:'#ef4444'} },
    ]
  })
}

function renderTendencia () {
  if (!trendEl.value || !hasTrend.value) return
  if (!trChart) {
    trChart = echarts.init(trendEl.value)
    window.addEventListener('resize', handleResize)
  }
  const fechas = trendSeries.value.map(x => x.fecha)
  const proms  = trendSeries.value.map(x => x.promedio)

  trChart.setOption({
    tooltip: { trigger:'axis' },
    grid: { left: 30, right: 20, top: 40, bottom: 28 },
    xAxis: { type:'category', data: fechas.map(fmt), axisTick:{show:false} },
    yAxis: { type:'value', name:'Promedio' },
    series: [
      { name:'Promedio diario', type:'line', smooth:true, showSymbol:false, data: proms }
    ]
  })
}

/* Re-render al cambiar datos o al alternar v-if del trend */
watch(porDepartamento, async () => { await nextTick(); renderDistribucion() })
watch(trendSeries, async () => {
  await nextTick()
  if (!hasTrend.value && trChart) { trChart.dispose(); trChart = null }
  renderTendencia()
})

/* ------------ Fetch ------------ */
async function fetchAll () {
  try {
    loading.value = true
    const params = {
      tipo:  tipo.value || null,
      departamento_id: depto.value || null,
      desde: toISO(desde.value),
      hasta: toISO(hasta.value),
    }
    Object.keys(params).forEach(k => params[k]==null && delete params[k])

    const { data } = await api.get('/results/overview', { params })

    totals.value = data?.totales || { total_personas:0, con_respuestas:0, verde:0, amarillo:0, rojo:0 }
    porDepartamento.value = data?.por_departamento || []
    trendSeries.value = data?.series_trend || []

    // Rellenar opciones de departamentos para el select
    const rawDeps = Array.isArray(data?.por_departamento) ? data.por_departamento : []
    departments.value = rawDeps.map(d => ({ id: d.departamento_id, nombre: d.departamento }))

    await nextTick()
    renderDistribucion()
    renderTendencia()
  } catch (err) {
    toast.value = err?.response?.data?.detail || err.message
  } finally {
    loading.value = false
  }
}

/* ------------ Exportaciones ------------ */
function exportCSV () {
  const header = ['Departamento','Personas','Verde','Amarillo','Rojo','Sin datos']
  const csv = [header.join(',')]
  for (const r of (porDepartamento.value || [])) {
    csv.push([r.departamento, r.personas, r.verde, r.amarillo, r.rojo, r.sin_datos].join(','))
  }
  const blob = new Blob([csv.join('\n')], { type:'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `dashboard_rrhh_${toISO(new Date())}.csv`
  a.click()
  URL.revokeObjectURL(url)
}
function exportJSON () {
  const payload = {
    filtros: {
      tipo: tipo.value || 'Todos',
      departamento_id: depto.value,
      desde: desde.value,
      hasta: hasta.value,
    },
    totales: totals.value,
    por_departamento: porDepartamento.value,
    tendencia: trendSeries.value,
  }
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type:'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `dashboard_rrhh_${toISO(new Date())}.json`
  a.click()
  URL.revokeObjectURL(url)
}

/* ------------ Lifecycle ------------ */
onMounted(fetchAll)
onBeforeUnmount(disposeCharts)
</script>

<style scoped>
/* (tus estilos, sin cambios relevantes) */
.results-page { background-color:#E8FAFF; min-height:100vh; padding:1rem; font-family:'Poppins',sans-serif,system-ui; }
.page { max-width:1200px; margin:0 auto; }
/* navbar, botones, grid, etc... (igual a lo que ya tenías) */
.navbar{ position:relative; background:#fff; border-radius:12px; box-shadow:0 4px 12px rgba(0,0,0,.05); padding:.75rem 1rem; margin:0 auto 1rem; display:flex; align-items:center; justify-content:space-between; gap:1rem; }
.navbar-inner{ display:flex; align-items:center; gap:1rem; min-width:0; }
.navbar-logo{ height:35px; }
.nav-links{ display:flex; gap:1rem; list-style:none; padding:0; margin:0; }
.nav-links a{ color:#023047; text-decoration:none; font-weight:600; }
.nav-links a.router-link-active{ text-decoration:underline; text-underline-offset:4px; }
.user-section{ display:flex; align-items:center; gap:.6rem; }
.user-name{ color:#023047; font-weight:600; white-space:nowrap; }
.user-avatar{ width:36px;height:36px;background:#0077b6;color:#fff;border-radius:50%; display:flex;align-items:center;justify-content:center;font-weight:700; }
.btn-logout{ background:transparent;border:none;cursor:pointer;padding:0; }
.logout-icon{ width:26px;height:26px; }
.nav-toggle{ display:none; background:transparent;border:none; cursor:pointer; width:44px;height:44px;border-radius:10px;align-items:center;justify-content:center; }
.hamburger{ position:relative; display:block; width:22px;height:2px;background:#023047;border-radius:2px; }
.hamburger::before,.hamburger::after{ content:""; position:absolute; left:0; width:22px;height:2px;background:#023047;border-radius:2px; }
.hamburger::before{ top:-6px;} .hamburger::after{ top:6px;}
.hamburger.open{ background:transparent; } .hamburger.open::before{ top:0; transform:rotate(45deg);} .hamburger.open::after{ top:0; transform:rotate(-45deg);}
.only-desktop{ display:flex; }
@media (max-width:900px){
  .nav-toggle{ display:flex; }
  .nav-links{ position:absolute; left:0; right:0; top:calc(100% + .5rem); width:min(960px,94vw); margin:0 auto; flex-direction:column; gap:.9rem; background:#fff; border-radius:12px; box-shadow:0 20px 60px rgba(0,0,0,.12); padding:1rem; max-height:0; overflow:hidden; opacity:0; pointer-events:none; transition:max-height .25s ease, opacity .2s ease; z-index:9999; }
  .nav-links.open{ max-height:500px; opacity:1; pointer-events:auto; }
}
.filters-bar{ display:flex; align-items:flex-end; justify-content:space-between; gap:12px; margin-bottom:10px; flex-wrap:wrap; }
.filters{ align-content: center;max-width:1200px; margin:0 auto; display:flex; gap:10px; flex-wrap:wrap; align-items:end; }
.filters label{ display:grid; gap:6px; font-size:.9rem; color:#294861; }
.filters select,.filters input[type="date"]{ padding:8px 10px; border-radius:8px; border:1px solid #dbe4ee; }
.btn{ background:#0b5fad; color:#fff; border:0; border-radius:10px; padding:9px 14px; cursor:pointer; }
.btn-outline{ background:#fff; border:1px solid #dbe4ee; color:#0b5fad; border-radius:10px; padding:8px 12px; cursor:pointer; }
.kpis{ align-content: center;max-width:1200px; margin:0 auto; display:grid; grid-template-columns:repeat(3,1fr); gap:10px; align-items:end; }
.kpi{ background:#fff; border-radius:12px; padding:14px; box-shadow:0 8px 20px rgba(2,48,71,.06); }
.kpi-title{ color:#556874; font-size:.9rem; }
.kpi-value{ font-size:1.6rem; color:#023047; font-weight:700; }
.legend{ align-content: center; max-width:1200px; margin:0 auto; display:flex; align-items:center; gap:12px; color:#294861; }
.legend .dot{ width:10px; height:10px; border-radius:999px; display:inline-block; margin-right:6px; }
.legend .green{ background:#34d399; } .legend .yellow{ background:#f59e0b; } .legend .red{ background:#ef4444; }
.grid{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }
.card{ background:#fff; border-radius:16px; box-shadow:0 10px 26px rgba(2,48,71,.06); padding:10px; }
.card h3{ margin:0 0 6px; color:#023047; }
.nodata{ height:360px; display:flex; align-items:center; justify-content:center; color:#6b7280; background:#fff; border-radius:16px; box-shadow:0 10px 26px rgba(2,48,71,.06); }
.chart{ width:100%; height:360px; }
@media (max-width: 920px){ .grid{ grid-template-columns:1fr; } .chart{ height:300px; } }
.table-wrap{ margin-top:12px; background:#fff; border-radius:12px; overflow:hidden; box-shadow:0 6px 18px rgba(2,48,71,.05); }
.table-actions{ display:flex; gap:8px; justify-content:flex-end; padding:10px; }
table{ width:100%; border-collapse:collapse; }
thead th{ text-align:left; background:#f8fafc; color:#233b52; font-weight:600; padding:10px; }
tbody td{ padding:10px; border-top:1px solid #eef2f7; color:#2b3f53; }
.toast{ margin-top:10px; color:#0a7b28; }
</style>
