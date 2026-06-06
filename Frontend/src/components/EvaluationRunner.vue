<!-- src/components/EvaluationRun.vue -->
<template>
  <div class="page">
    <div class="card" v-if="detail">
      <header class="hdr">
        <h2 class="title">{{ title }}</h2>
        <p class="desc" v-if="detail.descripcion">{{ detail.descripcion }}</p>
        <p class="win" v-if="detail.ventana_inicio && detail.ventana_fin">
          Disponible: {{ fmt(detail.ventana_inicio) }} – {{ fmt(detail.ventana_fin) }}
        </p>
      </header>

      <div v-if="!detail.disponible" class="blocked">
        Este cuestionario no está disponible en la ventana indicada.
      </div>

      <form v-else class="form" @submit.prevent="submit">
        <div class="q" v-for="(p, i) in detail.preguntas" :key="p.pregunta_id">
          <div class="q-text"><span class="num">{{ i + 1 }}.</span> {{ p.texto }}</div>

          <!-- opciones como radios; vienen del backend -->
          <div class="opts" v-if="(p.opciones || []).length">
            <label v-for="opt in p.opciones" :key="opt.valor" class="opt">
              <input type="radio" :name="'p' + p.pregunta_id" v-model="answers[p.pregunta_id]" :value="opt.valor"
                required />
              <span>{{ noParen(opt.etiqueta ?? opt.valor) }}</span>
            </label>
          </div>

          <!-- fallback muy defensivo por si no hay opciones -->
          <div class="opts" v-else>
            <label v-for="v in [0, 1, 2, 3, 4]" :key="v" class="opt">
              <input type="radio" :name="'p' + p.pregunta_id" v-model="answers[p.pregunta_id]" :value="v" required />
              <span>{{ v }}</span>
            </label>
          </div>
        </div>

        <div class="actions">
          <button class="btn" type="submit" :disabled="saving || !allAnswered">
            {{ saving ? 'Enviando…' : 'Enviar respuestas' }}
          </button>
          <button class="btn-outline" type="button" @click="$router.back()" :disabled="saving">Cancelar</button>
        </div>
      </form>
    </div>

    <p v-else class="loading">Cargando…</p>

    <div v-if="toast" class="toast">{{ toast }}</div>
  </div>
</template>

<script>
import { api } from '@/services/api'

export default {
  name: 'EvaluationRun',
  props: { id: { type: [String, Number], default: null } },
  data() {
    return {
      detail: null,
      answers: {}, // { [pregunta_id]: valor }
      saving: false,
      toast: ''
    }
  },
  computed: {
    qid() {
      const v = this.id ?? this.$route.params.id
      const n = Number(v)
      return Number.isFinite(n) ? n : null
    },
    title() {
      const d = this.detail || {}
      return d.codigo || d.tipo || d.titulo || 'Cuestionario'
    },
    allAnswered() {
      if (!this.detail?.preguntas?.length) return false
      return this.detail.preguntas.every(p => this.answers[p.pregunta_id] !== undefined && this.answers[p.pregunta_id] !== null)
    }
  },
  async created() {
    if (!this.qid) {
      this.toast = 'ID de cuestionario inválido'
      this.$router.replace('/evaluations')
      return
    }
    await this.load()
  },
  methods: {
    async load() {
      try {
        const { data } = await api.get(`/evaluations/${this.qid}`)
        // Normaliza nombres de campos por si vienen con otros alias
        this.detail = {
          cuestionario_id: data.cuestionario_id,
          codigo: data.codigo || data.tipo || data.titulo,
          descripcion: data.descripcion ?? '',
          ventana_inicio: data.ventana_inicio,
          ventana_fin: data.ventana_fin,
          disponible: !!data.disponible,
          preguntas: (data.preguntas || []).map(p => ({
            pregunta_id: p.pregunta_id ?? p.id ?? p.preguntaId,
            texto: p.texto ?? p.texto_pregunta ?? p.enunciado,
            opciones: (p.opciones || []).map(o => ({
              valor: Number(o.valor),
              etiqueta: o.etiqueta ?? String(o.valor)
            }))
          }))
        }
        // inicia respuestas en undefined
        this.answers = {}
      } catch (err) {
        this.toast = `No se pudo cargar: ${err?.response?.data?.detail || err.message}`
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
    async submit() {
      try {
        this.saving = true
        const payload = {
          respuestas: this.detail.preguntas.map(p => ({
            pregunta_id: p.pregunta_id,
            valor: Number(this.answers[p.pregunta_id])
          }))
        }
        const { data } = await api.post(`/evaluations/${this.qid}/answers`, payload)

        // Manejo flexible del resultado (depende de tu services_eval)
        const msg =
          data?.mensaje ||
          data?.resumen ||
          (data?.ok ? 'Respuestas guardadas correctamente.' : 'Respuestas registradas.')

        this.toast = msg
        // redirigir (ajusta si tienes página de resultados)
        setTimeout(() => this.$router.push('/evaluations'), 1200)
      } catch (err) {
        this.toast = err?.response?.data?.detail || err.message
      } finally {
        this.saving = false
        setTimeout(() => (this.toast = ''), 3000)
      }
    },
    noParen(label) {
      // quita " (n)" al final, p. ej. "Casi nunca (1)" -> "Casi nunca"
      return String(label).replace(/\s*\(\d+\)\s*$/, '');
    }
  },
}
</script>

<style scoped>
.page {
  max-width: 980px;
  margin: 0 auto;
  padding: 1rem
}

.card {
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 12px 32px rgba(2, 48, 71, .08);
  padding: 1rem
}

.hdr {
  margin-bottom: .6rem
}

.title {
  margin: .2rem 0;
  color: #083b66;
  text-align: center
}

.desc,
.win {
  color: #3b5166;
  text-align: center
}

.blocked {
  background: #f8fafc;
  border: 1px dashed #cbd5e1;
  border-radius: 12px;
  padding: 1rem;
  color: #64748b;
  margin-top: .8rem
}

.form {
  margin-top: .8rem
}

.q {
  padding: .7rem .6rem;
  border-bottom: 1px dashed #e5e7eb
}

.q-text {
  font-weight: 600;
  color: #0f3352;
  margin-bottom: .35rem
}

.num {
  color: #2563eb;
  margin-right: .35rem
}

.opts {
  display: flex;
  flex-wrap: wrap;
  gap: .5rem
}

.opt {
  display: inline-flex;
  align-items: center;
  gap: .35rem;
  background: #f4f8fc;
  border: 1px solid #e3eef8;
  border-radius: 999px;
  padding: .25rem .6rem
}

.actions {
  display: flex;
  gap: .6rem;
  justify-content: flex-end;
  margin-top: 1rem
}

.btn {
  background: #0b5fad;
  color: #fff;
  border: none;
  padding: .6rem 1rem;
  border-radius: 10px;
  cursor: pointer
}

.btn:disabled {
  opacity: .6;
  cursor: not-allowed
}

.btn-outline {
  background: #fff;
  border: 1px solid #cfe8f6;
  color: #0b5fad;
  padding: .6rem 1rem;
  border-radius: 10px
}

.loading {
  color: #2b4a63;
  text-align: center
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
