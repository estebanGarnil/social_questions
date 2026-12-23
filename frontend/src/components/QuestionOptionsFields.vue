<script setup lang="ts">
import { computed } from "vue"
import { MAX_TIMER_SECONDS, type QuestionOptionsDraft } from "@/utils/questionOptions"

const props = defineProps<{ defaultDuration: number; disabled?: boolean }>()
const model = defineModel<QuestionOptionsDraft>({ required: true })

const hasAnswer = computed({
  get: () => model.value.hasAnswer,
  set: (value: boolean) => { model.value = { ...model.value, hasAnswer: value } },
})
const answer = computed({
  get: () => model.value.answer,
  set: (value: string) => { model.value = { ...model.value, answer: value } },
})
const hasTimer = computed({
  get: () => model.value.hasTimer,
  set: (value: boolean) => { model.value = { ...model.value, hasTimer: value } },
})
const duration = computed({
  get: () => model.value.duration,
  set: (value: number | string) => { model.value = { ...model.value, duration: value } },
})
</script>

<template>
  <div class="card-options">
    <label class="card-options-toggle">
      <input v-model="hasAnswer" type="checkbox" :disabled="props.disabled" />
      Ajouter une réponse
    </label>
    <label v-if="hasAnswer">
      Réponse (verso)
      <textarea v-model="answer" rows="3" maxlength="4000" required
        :disabled="props.disabled" placeholder="Écris la réponse…" />
    </label>
    <label class="card-options-toggle">
      <input v-model="hasTimer" type="checkbox" :disabled="props.disabled" />
      Activer le chronomètre
    </label>
    <label v-if="hasTimer">
      Durée personnalisée (secondes)
      <input v-model.number="duration" type="number" min="1" :max="MAX_TIMER_SECONDS"
        step="1" :placeholder="String(props.defaultDuration)" :disabled="props.disabled" />
      <span class="card-options-help">Laisse vide pour utiliser la durée de la liste ({{ props.defaultDuration }} s).</span>
    </label>
  </div>
</template>

<style scoped>
.card-options {
  display: grid;
  gap: var(--space-3);
  padding: var(--space-3);
  background: var(--color-background);
  border: var(--border-default);
  border-radius: var(--radius-md);
}
.card-options-toggle {
  display: flex;
  flex-direction: row;
  align-items: center;
  font-weight: var(--font-weight-bold);
  gap: var(--space-3);
  min-height: 34px;
  cursor: pointer;
}
.card-options-toggle input {
  width: 21px;
  min-width: 21px;
  height: 21px;
  min-height: 21px;
  padding: 0;
  accent-color: var(--color-blue-dark);
}
.card-options-help { color: var(--color-muted); font-weight: 500; font-size: .82rem; }
</style>
