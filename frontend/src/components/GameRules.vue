<script setup lang="ts">
import { BookOpen } from "lucide-vue-next"

defineProps<{
  description: string
  questionCount: number
  headingId: string
}>()
</script>

<template>
  <div class="game-rules-card">
    <BookOpen class="game-rules-icon" aria-hidden="true" />
    <h2 :id="headingId" class="game-rules-title">Règles du jeu</h2>
    <p class="game-rules-description">{{ description }}</p>
    <p class="game-rules-count">
      {{ questionCount }} {{ questionCount === 1 ? "question" : "questions" }}
    </p>
  </div>
</template>
