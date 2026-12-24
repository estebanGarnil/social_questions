<script setup lang="ts">
import { computed, ref, watch } from "vue"
import type { GameQuestion } from "@/types/game"

const props = defineProps<{ question: GameQuestion }>()
const flipped = ref(false)
const choices = computed(() => [2, 4].includes(props.question.choices?.length ?? 0) ? props.question.choices : [])
const fourChoices = computed(() => choices.value.length === 4)
const longChoices = computed(() => fourChoices.value && choices.value.some(choice => choice.length > 42))
const labels = ["A", "B", "C", "D"]
const frontLabel = computed(() => [
  props.question.text,
  ...choices.value.map((choice, index) => fourChoices.value ? labels[index] + ". " + choice : choice),
].join(". "))
const orderedAnswer = computed(() => {
  if (!fourChoices.value) return null
  const [line, ...notes] = (props.question.answer ?? "").split("\n")
  const parts = line.split(" → ")
  if (parts.length !== 4) return null
  const items: { label: string; text: string }[] = []
  for (const part of parts) {
    const match = /^([A-D])\. (.+)$/u.exec(part)
    if (!match || choices.value[labels.indexOf(match[1])] !== match[2]) return null
    items.push({ label: match[1], text: match[2] })
  }
  if (new Set(items.map(item => item.label)).size !== 4) return null
  return { items, note: notes.join("\n") }
})
watch(() => props.question.id, () => { flipped.value = false })
const hasAnswer = computed(() => Boolean(props.question.answer?.trim()))

function flip() {
  if (hasAnswer.value) flipped.value = !flipped.value
}
</script>

<template>
  <div v-if="!hasAnswer" class="game-question-card" :class="{ 'has-four-choices': fourChoices }">
    <img v-if="question.image" class="game-question-image" :src="question.image"
      alt="Image associée à la question" />
    <h2 class="game-question-text">{{ question.text }}</h2>
    <span v-if="choices.length" class="game-card-choices" :class="{ 'is-four': fourChoices, 'is-long': longChoices }">
      <span v-for="(choice, index) in choices" :key="index" class="game-card-choice">
            <span v-if="fourChoices" class="game-choice-letter">{{ labels[index] }}</span>
            <span>{{ choice }}</span>
          </span>
    </span>
  </div>

  <button v-else type="button" class="game-card-flip" :class="{ 'is-flipped': flipped, 'has-four-choices': fourChoices }"
    :aria-label="flipped ? 'Réponse : ' + question.answer + '. Revoir la question.' : 'Question : ' + frontLabel + '. Afficher la réponse.'"
    @click="flip">
    <span class="game-card-rotator">
      <span class="game-card-face game-card-front" aria-hidden="true">
        <span class="game-card-face-label">Question</span>
        <img v-if="question.image" class="game-question-image" :src="question.image" alt="" />
        <span class="game-question-text">{{ question.text }}</span>
        <span v-if="choices.length" class="game-card-choices" :class="{ 'is-four': fourChoices, 'is-long': longChoices }">
          <span v-for="(choice, index) in choices" :key="index" class="game-card-choice">
            <span v-if="fourChoices" class="game-choice-letter">{{ labels[index] }}</span>
            <span>{{ choice }}</span>
          </span>
        </span>
        <span class="game-card-hint">↻ Retourner la carte</span>
      </span>
      <span class="game-card-face game-card-back" aria-hidden="true">
        <span class="game-card-face-label">Réponse</span>
        <span v-if="orderedAnswer" class="game-ordered-answer">
          <span v-for="(item, index) in orderedAnswer.items" :key="item.label" class="game-order-row">
            <span class="game-order-position">{{ index + 1 }}.</span>
            <span class="game-choice-letter">{{ item.label }}</span>
            <span class="game-order-text">{{ item.text }}</span>
          </span>
          <span v-if="orderedAnswer.note" class="game-order-note">{{ orderedAnswer.note }}</span>
        </span>
        <span v-else class="game-question-text">{{ question.answer }}</span>
        <span class="game-card-hint">↻ Revoir la question</span>
      </span>
    </span>
  </button>
</template>

<style scoped>
.game-question-card { white-space: pre-wrap; }
.game-card-choices {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  align-items: stretch;
  width: 100%;
  gap: var(--space-3);
}
.game-card-choice {
  display: grid;
  place-items: center;
  min-width: 0;
  min-height: 84px;
  padding: clamp(8px, 2vw, 22px);
  border: var(--border-default);
  border-radius: var(--radius-md);
  background: #a8d7f6;
  color: var(--color-ink);
  font-family: var(--font-heading);
  font-size: clamp(1.05rem, 3.8vw, 1.65rem);
  font-weight: 600;
  line-height: 1.25;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.game-card-choice:nth-child(2) { background: #f4a6a6; }

.has-four-choices .game-question-text {
  font-size: clamp(1.25rem, 5vw, 2rem);
}
.game-card-choices.is-four {
  gap: var(--space-2);
}
.is-four .game-card-choice {
  display: flex;
  align-items: center;
  justify-content: flex-start;
  gap: 8px;
  min-height: 66px;
  padding: 10px;
  background: #fff;
  text-align: left;
  font-size: clamp(.95rem, 3.6vw, 1.35rem);
}
.game-choice-letter {
  display: inline-grid;
  place-items: center;
  flex: 0 0 1.65rem;
  width: 1.65rem;
  height: 1.65rem;
  border: 1.5px solid var(--color-ink);
  border-radius: 6px;
  background: #fff;
  font-size: .85rem;
  font-weight: 700;
}
.game-card-choices.is-long { grid-template-columns: minmax(0, 1fr); }
.game-card-choices.is-long .game-card-choice { min-height: 48px; }
.game-ordered-answer {
  display: grid;
  width: 100%;
  gap: var(--space-2);
  text-align: left;
}
.game-order-row {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  padding: 8px 10px;
  border: var(--border-default);
  border-radius: var(--radius-md);
  background: #fff;
  color: var(--color-ink);
}
.game-order-position {
  flex: 0 0 1.1rem;
  font-weight: 700;
}
.game-order-text {
  min-width: 0;
  font-family: var(--font-heading);
  font-size: clamp(.95rem, 3.6vw, 1.35rem);
  line-height: 1.25;
  overflow-wrap: anywhere;
}
.game-order-note {
  text-align: center;
  font-weight: 600;
  font-size: .9rem;
}
@media (max-width: 360px) {
  .game-card-choices.is-four { grid-template-columns: minmax(0, 1fr); }
  .is-four .game-card-choice { min-height: 46px; }
}

.game-card-flip {
  flex: 1;
  display: flex;
  width: 100%;
  min-width: 0;
  min-height: 280px;
  padding: 0;
  background: none;
  border: none;
  color: var(--color-ink);
  text-align: center;
  cursor: pointer;
  perspective: 1200px;
}
.game-card-rotator {
  display: grid;
  flex: 1;
  min-width: 0;
  grid-template-columns: minmax(0, 1fr);
  transform-style: preserve-3d;
  transition: transform 440ms cubic-bezier(.25,.8,.25,1);
}
.game-card-flip.is-flipped .game-card-rotator { transform: rotateY(180deg); }
.game-card-face {
  grid-area: 1 / 1;
  display: flex;
  min-width: 0;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--space-4);
  padding: var(--space-5);
  border: 3px solid var(--border-color);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-lg);
  backface-visibility: hidden;
  -webkit-backface-visibility: hidden;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.has-four-choices .game-card-face {
  gap: var(--space-3);
  padding: var(--space-4);
}
.game-card-front { background: var(--game-color); }
.game-card-back { background: var(--color-green); transform: rotateY(180deg); }
.game-card-face-label {
  font-size: .75rem;
  font-weight: var(--font-weight-bold);
  text-transform: uppercase;
  letter-spacing: .06em;
}
.game-card-hint {
  font-size: .85rem;
  font-weight: var(--font-weight-semibold);
  margin-top: var(--space-2);
}
@media (min-width: 900px) {
  .game-card-flip { min-height: 350px; }
  .game-card-face { padding: var(--space-8); }
}
@media (max-height: 650px) {
  .game-card-flip { min-height: 220px; }
}
@media (prefers-reduced-motion: reduce) {
  .game-card-rotator { transition: none; }
}
</style>

