<script setup lang="ts">
import { computed, ref } from "vue"
import type { GameQuestion } from "@/types/game"

const props = defineProps<{ question: GameQuestion }>()
const flipped = ref(false)
const choices = computed(() => props.question.choices?.length === 2 ? props.question.choices : [])
const frontLabel = computed(() => [props.question.text, ...choices.value].join(". "))
const hasAnswer = computed(() => Boolean(props.question.answer?.trim()))

function flip() {
  if (hasAnswer.value) flipped.value = !flipped.value
}
</script>

<template>
  <div v-if="!hasAnswer" class="game-question-card">
    <img v-if="question.image" class="game-question-image" :src="question.image"
      alt="Image associée à la question" />
    <h2 class="game-question-text">{{ question.text }}</h2>
    <span v-if="choices.length === 2" class="game-card-choices">
      <span v-for="(choice, index) in choices" :key="index" class="game-card-choice">{{ choice }}</span>
    </span>
  </div>

  <button v-else type="button" class="game-card-flip" :class="{ 'is-flipped': flipped }"
    :aria-label="flipped ? 'Réponse : ' + question.answer + '. Revoir la question.' : 'Question : ' + frontLabel + '. Afficher la réponse.'"
    @click="flip">
    <span class="game-card-rotator">
      <span class="game-card-face game-card-front" aria-hidden="true">
        <span class="game-card-face-label">Question</span>
        <img v-if="question.image" class="game-question-image" :src="question.image" alt="" />
        <span class="game-question-text">{{ question.text }}</span>
        <span v-if="choices.length === 2" class="game-card-choices">
          <span v-for="(choice, index) in choices" :key="index" class="game-card-choice">{{ choice }}</span>
        </span>
        <span class="game-card-hint">↻ Retourner la carte</span>
      </span>
      <span class="game-card-face game-card-back" aria-hidden="true">
        <span class="game-card-face-label">Réponse</span>
        <span class="game-question-text">{{ question.answer }}</span>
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
