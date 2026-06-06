<template>
  <div
    class="mood-wrap"
    :style="{ width: sizePx, height: sizePx }"
    :aria-label="aria"
    role="img"
  >
    <svg viewBox="0 0 120 120" class="mood-svg" :class="[moodCls, quizCls]">
      <!-- Definimos gradientes y filtros para la piel y sombras -->
      <defs>
        <!-- Gradientes de piel para cada color -->
        <radialGradient id="skin-green" cx="40%" cy="30%" r="80%">
          <stop offset="0%" stop-color="#f0fff5"/>
          <stop offset="100%" stop-color="#c8f7d6"/>
        </radialGradient>
        <radialGradient id="skin-yellow" cx="40%" cy="30%" r="80%">
          <stop offset="0%" stop-color="#fff9e8"/>
          <stop offset="100%" stop-color="#ffe2a1"/>
        </radialGradient>
        <radialGradient id="skin-red" cx="40%" cy="30%" r="80%">
          <stop offset="0%" stop-color="#ffeef0"/>
          <stop offset="100%" stop-color="#ffc1c9"/>
        </radialGradient>
        <radialGradient id="skin-neutral" cx="40%" cy="30%" r="80%">
          <stop offset="0%" stop-color="#f4f6f9"/>
          <stop offset="100%" stop-color="#e7edf2"/>
        </radialGradient>

        <!-- Brillo en la parte superior -->
        <linearGradient id="shine" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#ffffff" stop-opacity="0.55"/>
          <stop offset="60%" stop-color="#ffffff" stop-opacity="0"/>
        </linearGradient>

        <!-- Sombra exterior sutil -->
        <filter id="softShadow" x="-20%" y="-20%" width="140%" height="140%">
          <feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#083b66" flood-opacity="0.08"/>
        </filter>

        <!-- Contorno interior sutil -->
        <filter id="innerGlow" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur in="SourceAlpha" stdDeviation="1.8" result="blur"/>
          <feComposite in="blur" in2="SourceAlpha" operator="out" result="inverse"/>
          <feFlood flood-color="#ffffff" flood-opacity="0.5" result="color"/>
          <feComposite in="color" in2="inverse" operator="in" result="glow"/>
          <feComposite in="glow" in2="SourceGraphic" operator="over"/>
        </filter>
      </defs>

      <!-- Círculo principal -->
      <g filter="url(#softShadow)">
        <circle cx="60" cy="60" r="46" :fill="skinFill"/>
        <!-- Luz superior -->
        <ellipse cx="50" cy="37" rx="28" ry="15" fill="url(#shine)"/>
        <!-- Borde interior -->
        <circle cx="60" cy="60" r="46" class="skin-outline" filter="url(#innerGlow)"/>
      </g>

      <!-- Ojeras suavizadas (Burnout) -->
      <g v-if="quiz === 'BURNOUT'" class="bags">
        <ellipse cx="42" cy="59" rx="13" ry="5"/>
        <ellipse cx="78" cy="59" rx="13" ry="5"/>
      </g>

      <!-- Ojos con brillo -->
      <g class="eyes" :class="eyesCls">
        <g class="eye">
          <circle cx="42" cy="50" r="5"/>
          <circle cx="41" cy="49" r="1.5" class="eye-shine"/>
        </g>
        <g class="eye">
          <circle cx="78" cy="50" r="5"/>
          <circle cx="77" cy="49" r="1.5" class="eye-shine"/>
        </g>
      </g>

      <!-- Boca con curvas suaves -->
      <path :d="mouthPath" class="mouth"/>

      <!-- Lágrima brillante (PHQ-9) -->
      <g v-if="quiz === 'PHQ-9'" class="tear">
        <path d="M85 59 C90 64,82 70,78 73 C75 69,69 64,74 59 C77 56,82 56,85 59 Z"/>
        <ellipse cx="83" cy="60" rx="2.4" ry="1.2" fill="#ffffff" opacity=".6"/>
      </g>

      <!-- Sudor brillante (GAD-7) -->
      <g v-if="quiz === 'GAD-7'" class="sweat">
        <path d="M32 30 C37 20,41 20,46 30 C40 36,36 36,32 30 Z"/>
        <ellipse cx="39" cy="28" rx="2.2" ry="1.1" fill="#ffffff" opacity=".6"/>
      </g>

      <!-- Vapor estrés (PSS) estilizado -->
      <g v-if="quiz === 'PSS'" class="steam">
        <path d="M24 74 c-6 -9 6 -10 0 -18"/>
        <path d="M96 74 c6 -9 -6 -10 0 -18"/>
      </g>

      <!-- Zzz sutiles (Burnout) -->
      <g v-if="quiz === 'BURNOUT'" class="zzz">
        <text x="90" y="24">Z</text>
        <text x="97" y="18">Z</text>
      </g>
    </svg>
  </div>
</template>

<script>
export default {
  name: "MoodFace",
  props: {
    mood:  { type: String, default: "neutral" }, // green | yellow | red | neutral
    quiz:  { type: String, default: "GEN" },     // PHQ-9 | GAD-7 | PSS | BURNOUT
    size:  { type: [Number, String], default: 120 },
    label: { type: String, default: "" },
  },
  computed: {
    sizePx() {
      return typeof this.size === "number" ? `${this.size}px` : this.size;
    },
    moodCls() {
      return `mood-${this.mood}`;
    },
    quizCls() {
      return `quiz-${(this.quiz || "").toLowerCase().replace(/[^a-z0-9]+/g, "-")}`;
    },
    skinFill() {
      switch (this.mood) {
        case "green":  return "url(#skin-green)";
        case "yellow": return "url(#skin-yellow)";
        case "red":    return "url(#skin-red)";
        default:       return "url(#skin-neutral)";
      }
    },
    mouthPath() {
      // Curvas suaves para cada estado
      if (this.mood === "green")
        return "M38,80 Q60,96 82,80 Q60,88 38,80";
      if (this.mood === "yellow")
        return "M40,82 Q60,80 80,82";
      if (this.mood === "red")
        return "M40,92 Q60,70 80,92";
      return "M40,82 Q60,80 80,82";
    },
    eyesCls() {
      // Animaciones de ojos según cuestionario
      if (this.quiz === "PHQ-9")    return "blink-slow";
      if (this.quiz === "BURNOUT")  return "half";
      return "calm";
    },
    aria() {
      if (this.label) return this.label;
      const moodTxt =
        this.mood === "green"  ? "estado positivo" :
        this.mood === "yellow" ? "estado moderado" :
        this.mood === "red"    ? "estado alto" : "estado neutro";
      return `Indicador emocional: ${moodTxt} (${this.quiz})`;
    },
  },
};
</script>

<style scoped>
.mood-wrap { display:inline-block; }
.mood-svg { width:100%; height:100%; transform-origin:60px 60px; }

/* Bordes suaves */
.skin-outline { fill:none; stroke:#063b5a; stroke-opacity:.08; stroke-width:1.4; }

.eye         { fill:#083650; }
.eye-shine   { fill:#ffffff; }

.mouth       { fill:none; stroke:#083650; stroke-width:4.5; stroke-linecap:round; stroke-linejoin:round; }

/* Ojeras */
.bags ellipse { fill:#083650; opacity:.05; }

/* Animaciones globales */
@keyframes breathe { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-1.6px); } }
@keyframes shake { 0%,100% { transform: translateX(0); } 25% { transform: translateX(-1.2px);} 75% { transform: translateX(1.2px);} }
@keyframes blink { 0%, 94%, 100% { transform: scaleY(1); } 96% { transform: scaleY(0.1); } }

/* Animaciones ojos */
.eyes { transform-origin:60px 50px; }
.blink-slow .eye { animation: blink 4.5s infinite; }
.half .eye { transform: scaleY(0.7); }
.calm .eye { animation:none; }

/* Animaciones por cuestionario */
.quiz-gad-7 .mood-svg { animation: shake 3s infinite ease-in-out; }
.quiz-pss  .mood-svg { animation: breathe 3s infinite ease-in-out; }

/* Tear & sweat animaciones */
.tear, .sweat { fill:#7fccf9; stroke:none; }
.tear { animation: drop 3.2s infinite ease-in-out; transform-origin:82px 62px; }
.sweat { animation: drop 2.7s infinite ease-in-out; transform-origin:39px 28px; }
@keyframes drop {
  0%{ transform: translateY(0); opacity:.95;}
  80%{ transform: translateY(7px); opacity:.45;}
  100%{ transform: translateY(0); opacity:.95;}
}

/* Vapor estrés */
.steam path { fill:none; stroke:#083650; stroke-width:2; opacity:.22; animation: steamUp 2.6s infinite ease-in-out; }
.steam path:nth-child(2) { animation-delay:.6s; }
@keyframes steamUp {
  0%{ transform: translateY(6px); opacity:.12;}
  50%{ opacity:.38;}
  100%{ transform: translateY(-5px); opacity:.12;}
}

/* Zzz */
.zzz text { fill:#083650; opacity:.18; font: 700 12px/1 'Poppins', sans-serif; }
</style>
