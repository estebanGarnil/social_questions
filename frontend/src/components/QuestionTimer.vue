<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue"
import { Play, Pause, Timer } from "lucide-vue-next"

const props = defineProps<{ duration: number; soundEnabled: boolean; pauseForRules?: boolean }>()
type TimerState = "idle" | "running" | "paused" | "ended"

const total = props.duration * 1000
const remaining = ref(total)
const state = ref<TimerState>("idle")
const seconds = computed(() => Math.ceil(remaining.value / 1000))
const percentage = computed(() => Math.max(0, Math.min(100, remaining.value / total * 100)))
const tone = computed(() => percentage.value <= 20 ? "danger" : percentage.value <= 50 ? "warning" : "normal")
const label = computed(() => ({
  idle: "Démarrer le chrono",
  running: "Mettre en pause",
  paused: "Reprendre",
  ended: "Temps écoulé !",
})[state.value])

let deadline = 0
let animationFrame: number | null = null
let timeout: number | null = null
let audio: AudioContext | null = null

function unlockAudio() {
  try {
    audio ??= new AudioContext()
    if (audio.state === "suspended") void audio.resume().catch(() => {})
  } catch {
    // The timer remains usable even if sound is not supported.
  }
}

function playEndSound() {
  if (!props.soundEnabled || !audio || audio.state !== "running") return
  const context = audio
  try {
    ;[660, 660, 880].forEach((frequency, index) => {
      const oscillator = context.createOscillator()
      const gain = context.createGain()
      const start = context.currentTime + index * 0.14
      oscillator.type = "sine"
      oscillator.frequency.value = frequency
      gain.gain.setValueAtTime(0.001, start)
      gain.gain.exponentialRampToValueAtTime(0.12, start + 0.02)
      gain.gain.exponentialRampToValueAtTime(0.001, start + 0.12)
      oscillator.connect(gain)
      gain.connect(context.destination)
      oscillator.onended = () => { oscillator.disconnect(); gain.disconnect() }
      oscillator.start(start)
      oscillator.stop(start + 0.13)
    })
  } catch {
    // No sound must never block game progression.
  }
}

function cancelClocks() {
  if (animationFrame !== null) cancelAnimationFrame(animationFrame)
  if (timeout !== null) window.clearTimeout(timeout)
  animationFrame = null
  timeout = null
}

function complete() {
  if (state.value !== "running") return
  cancelClocks()
  remaining.value = 0
  state.value = "ended"
  playEndSound()
}

function update() {
  if (state.value !== "running") return
  remaining.value = Math.max(0, deadline - performance.now())
  if (remaining.value <= 0) complete()
  else animationFrame = requestAnimationFrame(update)
}

function start() {
  unlockAudio()
  cancelClocks()
  state.value = "running"
  deadline = performance.now() + remaining.value
  timeout = window.setTimeout(complete, remaining.value)
  update()
}

function pause() {
  if (state.value !== "running") return
  remaining.value = Math.max(0, deadline - performance.now())
  if (remaining.value <= 0) complete()
  else {
    cancelClocks()
    state.value = "paused"
  }
}

function toggle() {
  if (state.value === "ended" || props.pauseForRules) return
  if (state.value === "running") pause()
  else start()
}

// Keep the remaining time. Closing the rules never restarts the timer.
watch(() => props.pauseForRules, (open) => {
  if (open) pause()
})

onBeforeUnmount(() => {
  cancelClocks()
  if (audio && audio.state !== "closed") void audio.close().catch(() => {})
})
</script>

<template>
  <div class="question-timer-wrap">
    <button type="button" class="question-timer" :class="'is-' + state"
      :data-tone="tone" :disabled="state === 'ended'"
      :aria-label="label + ', ' + seconds + ' secondes restantes'" @click="toggle">
      <span class="timer-top">
        <span class="timer-label">
          <Pause v-if="state === 'running'" :size="19" aria-hidden="true" />
          <Timer v-else-if="state === 'ended'" :size="19" aria-hidden="true" />
          <Play v-else :size="19" aria-hidden="true" />
          {{ label }}
        </span>
        <strong class="timer-seconds">{{ seconds }} s</strong>
      </span>
      <span class="timer-track" aria-hidden="true">
        <span class="timer-fill" :style="{ width: percentage + '%' }"></span>
      </span>
    </button>
    <span class="timer-sr" role="status">{{ state === "ended" ? "Temps écoulé !" : "" }}</span>
  </div>
</template>

<style scoped>
.question-timer-wrap { width: 100%; }
.question-timer {
  --timer-color: var(--color-green);
  display: grid;
  gap: var(--space-2);
  width: 100%;
  padding: var(--space-3);
  border: 3px solid var(--border-color);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-md);
  color: var(--color-ink);
  background: var(--color-surface);
  cursor: pointer;
  text-align: left;
}
.question-timer[data-tone="warning"] { --timer-color: var(--color-yellow); }
.question-timer[data-tone="danger"] { --timer-color: var(--color-red); }
.question-timer.is-ended {
  background: var(--color-red);
  cursor: default;
  animation: timer-finish 420ms ease-in-out 2;
}
.timer-top, .timer-label { display: flex; align-items: center; gap: var(--space-2); }
.timer-top { justify-content: space-between; }
.timer-label { font-weight: var(--font-weight-bold); font-size: .9rem; }
.timer-seconds { font: 600 1.4rem var(--font-heading); font-variant-numeric: tabular-nums; white-space: nowrap; }
.timer-track {
  display: block;
  width: 100%;
  height: 15px;
  background: var(--color-surface-soft);
  border: var(--border-default);
  border-radius: var(--radius-xs);
  overflow: hidden;
}
.timer-fill { display: block; height: 100%; background: var(--timer-color); transition: background-color 200ms; }
.timer-sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
@keyframes timer-finish {
  0%, 100% { transform: translateX(0); }
  25% { transform: translateX(-4px); }
  75% { transform: translateX(4px); }
}
@media (prefers-reduced-motion: reduce) {
  .question-timer.is-ended { animation: none; }
  .timer-fill { transition: none; }
}
</style>
