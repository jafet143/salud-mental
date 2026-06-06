<!-- src/components/ResultsUser.vue -->
<template>
  <div class="results-page">
    <div class="page">
      <!-- NAVBAR -->
      <nav class="navbar" role="navigation" aria-label="Principal">
        <div class="navbar-inner">
          <router-link to="/" class="brand" @click="closeMenu">
            <img :src="logo" alt="MENTE LABORAL" class="navbar-logo" />
          </router-link>

          <button
            class="nav-toggle"
            type="button"
            :aria-expanded="menuOpen.toString()"
            aria-controls="nav-links"
            @click="toggleMenu"
          >
            <span class="sr-only">Abrir menú</span>
            <span class="hamburger" :class="{ open: menuOpen }" aria-hidden="true"></span>
          </button>

          <ul class="nav-links" :class="{ open: menuOpen }" id="nav-links">
            <!-- Empleado -->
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

      <!-- ENCABEZADO / FILTROS -->
      <header class="top">
        <h2 class="greeting">Resultados personales, {{ userName }}</h2>

        <div class="filters">
          <label>
            Formulario
            <select v-model="selectedTipo">
              <option value="">Todos</option>
              <option value="PHQ-9">PHQ-9 (Depresión)</option>
              <option value="GAD-7">GAD-7 (Ansiedad)</option>
              <option value="PSS">PSS (Estrés)</option>
              <option value="BURNOUT">Burnout</option>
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

          <button class="btn" @click="fetchData" :disabled="loading">
            {{ loading ? 'Cargando…' : 'Aplicar' }}
          </button>
        </div>
      </header>

      <!-- BADGE RESUMEN -->
      <section class="summary" v-if="badge">
        <div class="badge" :class="badge.className">
          <span class="dot" />
          <div class="txt">
            <div class="label">{{ badge.label }}</div>
            <div class="sub">{{ badge.sub }}</div>
          </div>
        </div>
      </section>

      <!-- GRÁFICO -->
      <section class="chart-wrap">
        <div ref="chartEl" class="chart"></div>
      </section>

      <!-- TABLA -->
      <section v-if="tableRows.length" class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Fecha</th>
              <th>Formulario</th>
              <th>Puntaje</th>
              <th>Color</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in tableRows" :key="r.key">
              <td>{{ r.fecha }}</td>
              <td>{{ r.tipo }}</td>
              <td>{{ r.total }}</td>
              <td>
                <span class="pill" :style="{ background: r.dot }" />
                {{ r.colorName }}
              </td>
            </tr>
          </tbody>
        </table>
      </section>

      <p v-if="toast" class="toast">{{ toast }}</p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import * as echarts from 'echarts'
import { api } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { keycloak } from '@/keycloak'

/* -------------------- NAVBAR / AUTH -------------------- */
const auth = useAuthStore()

const logo = require('@/assets/MENTE LABORAL 2.png')
const logoutIcon = require('@/assets/logout.png')

const userName = computed(() => auth.displayName)
const userInitials = computed(() => auth.initials || '')

const isAdmin = computed(() => auth.hasRole?.('Admin') || auth.hasClientRole?.('Admin') || false)
const isRRHH  = computed(() => auth.hasAnyRole?.(['RRHH']) || false)
const isEmpleado = computed(() => auth.hasAnyRole?.(['Empleado', 'RRHH', 'Admin']) || false)

const menuOpen = ref(false)
const toggleMenu = () => { menuOpen.value = !menuOpen.value }
const closeMenu  = () => { menuOpen.value = false }
const logout = () => {
  localStorage.removeItem('auth')
  localStorage.removeItem('userName')
  keycloak.logout({ redirectUri: window.location.origin })
}

/* -------------------- FILTROS & ESTADO -------------------- */
const todayISO = () => new Date().toISOString().slice(0, 10)
const sixtyDaysAgoISO = () => {
  const d = new Date()
  d.setDate(d.getDate() - 60)
  return d.toISOString().slice(0, 10)
}

const selectedTipo = ref('')              // "", "PHQ-9", "GAD-7", "PSS", "BURNOUT"
const dateFrom = ref(sixtyDaysAgoISO())
const dateTo   = ref(todayISO())

const loading = ref(false)
const toast = ref('')

/* Datos normalizados (filas planas) */
const series = ref([]) // [{ f:'YYYY-MM-DD', tipo:'PHQ-9', total: N, riesgo_color: 'Rojo|Amarillo|Verde' }]

/* -------------------- UTILS -------------------- */
const toISODate = (d) => {
  if (!d) return null
  const dt = new Date(d)
  dt.setHours(0, 0, 0, 0)
  return dt.toISOString().slice(0, 10)
}

function riskDotHex (v) {
  if (!v) return '#e5e7eb'
  const s = String(v).toLowerCase()
  if (s.includes('verde') || s.includes('bajo')) return '#34d399' // verde
  if (s.includes('amar')) return '#f59e0b'                        // amarillo
  if (s.includes('rojo') || s.includes('alto')) return '#ef4444'  // rojo
  return '#9ca3af'
}

function colorLabel (v) {
  if (!v) return '—'
  const s = String(v).toLowerCase()
  if (s.includes('verde') || s.includes('bajo')) return 'Verde / Bajo'
  if (s.includes('amar')) return 'Amarillo / Moderado'
  if (s.includes('rojo') || s.includes('alto')) return 'Rojo / Alto'
  return v
}

function fmtDateLabel (iso) {
  if (!iso) return ''
  if (/^\d{4}-\d{2}-\d{2}$/.test(iso)) {
    const [y, m, d] = iso.split('-').map(Number)
    return `${String(d).padStart(2, '0')}/${String(m).padStart(2, '0')}/${y}`
  }
  const d = new Date(iso)
  return d.toLocaleDateString('es-GT', { day: '2-digit', month: '2-digit', year: 'numeric' })
}

/* Normaliza la respuesta del backend a filas planas */
function normalizeToRows (payload) {
  // Ya plano
  if (Array.isArray(payload)) return payload

  // { usuario_id, series: [ { tipo, puntos:[{fecha,total,riesgo_color} ] } ] }
  if (payload && Array.isArray(payload.series)) {
    const rows = []
    for (const s of payload.series) {
      const tipo = s.tipo || s.codigo || s.nombre || 'Otro'
      for (const p of (s.puntos || [])) {
        rows.push({
          f: p.fecha || p.f,
          tipo,
          total: Number(p.total ?? 0),
          riesgo_color: p.riesgo_color || p.color || null
        })
      }
    }
    return rows
  }

  return []
}

/* Badge con el último estado */
const badge = computed(() => {
  const rows = series.value
  if (!rows.length) return null
  const sorted = [...rows].sort((a, b) => (a.f > b.f ? 1 : -1))
  const last = sorted[sorted.length - 1]
  const label =
    /verde|bajo/i.test(last.riesgo_color) ? 'Estado bajo (verde)'
    : /amar/i.test(last.riesgo_color) ? 'Estado moderado (amarillo)'
    : 'Estado alto (rojo)'
  const className =
    /verde|bajo/i.test(last.riesgo_color) ? 'ok'
    : /amar/i.test(last.riesgo_color) ? 'mid'
    : 'high'
  const sub = `${last.tipo} | ${fmtDateLabel(last.f)} | ${last.total} pts`
  return { className, label, sub }
})

/* Tabla */
const tableRows = computed(() => {
  return series.value
    .slice()
    .sort((a, b) => (a.f === b.f ? a.tipo.localeCompare(b.tipo) : (a.f > b.f ? 1 : -1)))
    .map(r => ({
      key: `${r.f}|${r.tipo}`,
      fecha: fmtDateLabel(r.f),
      tipo: r.tipo,
      total: r.total,
      dot: riskDotHex(r.riesgo_color),
      colorName: colorLabel(r.riesgo_color)
    }))
})

/* -------------------- GRÁFICO -------------------- */
const chartEl = ref(null)
let chart = null

function handleResize () {
  if (chart) chart.resize()
}

function renderChart () {
  if (!chartEl.value) return
  if (!chart) {
    chart = echarts.init(chartEl.value)
    window.addEventListener('resize', handleResize)
  }

  const rows = series.value
  if (!rows.length) {
    chart.clear()
    chart.setOption({
      xAxis: { type: 'category', data: [] },
      yAxis: { type: 'value' },
      series: []
    })
    return
  }

  const byDate = {}
  const lines = {} // por tipo
  const datesSet = new Set()

  for (const r of rows) {
    datesSet.add(r.f)
    byDate[r.f] = byDate[r.f] || { sum: 0 }
    byDate[r.f].sum += Number(r.total || 0)

    lines[r.tipo] = lines[r.tipo] || {}
    lines[r.tipo][r.f] = (lines[r.tipo][r.f] || 0) + Number(r.total || 0)
  }

  const dates = Array.from(datesSet).sort()
  const lineSeries = Object.keys(lines).map((t) => ({
    name: t,
    type: 'line',
    smooth: true,
    showSymbol: false,
    emphasis: { focus: 'series' },
    data: dates.map(d => lines[t][d] ?? null)
  }))

  const barSeries = {
    name: 'Total diario',
    type: 'bar',
    barMaxWidth: 22,
    itemStyle: { opacity: 0.25 },
    data: dates.map(d => byDate[d].sum)
  }

  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { top: 0 },
    grid: { left: 30, right: 20, top: 42, bottom: 28 },
    xAxis: { type: 'category', data: dates.map(fmtDateLabel), axisTick: { show: false } },
    yAxis: { type: 'value', name: 'Puntos', splitLine: { lineStyle: { opacity: 0.2 } } },
    series: [barSeries, ...lineSeries]
  })
}

/* -------------------- FETCH -------------------- */
async function fetchData () {
  try {
    loading.value = true
    const params = {
      tipo: selectedTipo.value || null,
      desde: dateFrom.value ? toISODate(dateFrom.value) : null,
      hasta: dateTo.value ? toISODate(dateTo.value) : null
    }
    Object.keys(params).forEach(k => params[k] == null && delete params[k])

    const { data } = await api.get('/results/user', { params })
    series.value = normalizeToRows(data)

    await nextTick()
    renderChart()
  } catch (err) {
    toast.value = err?.response?.data?.detail || err.message
  } finally {
    loading.value = false
  }
}

/* -------------------- LIFECYCLE -------------------- */
onMounted(fetchData)
onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  if (chart) { chart.dispose(); chart = null }
})
</script>

<style scoped>
.results-page {
  background-color: #E8FAFF;
  min-height: 100vh;
  padding: 1rem;
  font-family: 'Poppins', sans-serif, system-ui;
}
.page { max-width: 1200px; margin: 0 auto; }

/* NAVBAR */
.navbar{
  position:relative;
  background:#fff; border-radius:12px; box-shadow:0 4px 12px rgba(0,0,0,.05);
  padding:.75rem 1rem; margin:0 auto 1rem;
  display:flex; align-items:center; justify-content:space-between; gap:1rem;
}
.navbar-inner{ display:flex; align-items:center; gap:1rem; min-width:0; }
.navbar-logo{ height:35px; }

.nav-links{ display:flex; gap:1rem; list-style:none; padding:0; margin:0; }
.nav-links a{ color:#023047; text-decoration:none; font-weight:600; }
.nav-links a.router-link-active{ text-decoration:underline; text-underline-offset:4px; }

.user-section{ display:flex; align-items:center; gap:.6rem; }
.user-name{ color:#023047; font-weight:600; white-space:nowrap; }
.user-avatar{
  width:36px;height:36px;background:#0077b6;color:#fff;border-radius:50%;
  display:flex;align-items:center;justify-content:center;font-weight:700;
}
.btn-logout{ background:transparent;border:none;cursor:pointer;padding:0; }
.logout-icon{ width:26px;height:26px; }

/* hamburguesa */
.nav-toggle{
  display:none; background:transparent; border:none; cursor:pointer;
  width:44px; height:44px; border-radius:10px; align-items:center; justify-content:center;
}
.nav-toggle:focus-visible{ outline:2px solid #0077b6; outline-offset:2px; }
.hamburger{ position:relative; display:block; width:22px; height:2px; background:#023047; border-radius:2px; transition:background .2s ease; }
.hamburger::before,.hamburger::after{
  content:""; position:absolute; left:0; width:22px; height:2px; background:#023047; border-radius:2px;
  transition:transform .2s ease, top .2s ease, opacity .2s ease;
}
.hamburger::before{ top:-6px; } .hamburger::after { top:6px; }
.hamburger.open{ background:transparent; }
.hamburger.open::before{ top:0; transform:rotate(45deg); }
.hamburger.open::after { top:0; transform:rotate(-45deg); }
.only-desktop{ display:flex; }

/* responsive menu */
@media (max-width: 900px){
  .nav-toggle{ display:flex; }
  .nav-links{
    position:absolute; left:0; right:0; top:calc(100% + .5rem);
    width:min(960px, 94vw); margin:0 auto;
    flex-direction:column; gap:.9rem;
    background:#fff; border-radius:12px; box-shadow:0 20px 60px rgba(0,0,0,.12);
    padding:1rem;
    max-height:0; overflow:hidden; opacity:0; pointer-events:none;
    transition:max-height .25s ease, opacity .2s ease; z-index: 9999;
  }
  .nav-links.open{ max-height:500px; opacity:1; pointer-events:auto; }
}

/* ACCESIBILIDAD */
.sr-only{
  position:absolute; width:1px; height:1px; padding:0; margin:-1px;
  overflow:hidden; clip:rect(0,0,0,0); white-space:nowrap; border:0;
}

/* HEADER / FILTROS */
.top { display:flex; align-items:end; justify-content:space-between; gap:12px; margin-bottom:10px; }
.filters { display:flex; gap:10px; flex-wrap:wrap; align-items:end; }
.filters label { display:grid; gap:6px; font-size:.9rem; color:#294861; }
.filters select, .filters input[type="date"] { padding:8px 10px; border-radius:8px; border:1px solid #dbe4ee; }
.btn { background:#0b5fad; color:#fff; border:0; border-radius:10px; padding:9px 14px; cursor:pointer; }

/* BADGE */
.summary { margin: 8px 0 4px; }
.badge { display:inline-flex; align-items:center; gap:8px; padding:8px 10px; border-radius:12px; }
.badge .dot { width:10px; height:10px; border-radius:999px; background: currentColor; }
.badge.ok  { color:#059669; background:#d1fae5; }
.badge.mid { color:#b45309; background:#fff7ed; }
.badge.high{ color:#b91c1c; background:#fee2e2; }
.badge .label{ font-weight:700; color:#062c4b; }
.badge .sub  { font-size:.85rem; color:#375266; }

/* CHART & TABLA */
.chart-wrap { background:#fff; border-radius:16px; box-shadow:0 10px 26px rgba(2,48,71,.06); padding:8px; }
.chart { width:100%; height:380px; }
@media (max-width: 840px){ .chart { height: 300px; } }

.table-wrap { margin-top:12px; background:#fff; border-radius:12px; overflow:hidden; box-shadow:0 6px 18px rgba(2,48,71,.05); }
table { width:100%; border-collapse:collapse; }
thead th { text-align:left; background:#f8fafc; color:#233b52; font-weight:600; padding:10px; }
tbody td { padding:10px; border-top:1px solid #eef2f7; color:#2b3f53; }
.pill { display:inline-block; width:12px; height:12px; border-radius:999px; margin-right:8px; vertical-align:middle; }

.toast { margin-top:10px; color:#0a7b28; }
</style>
