
<script setup lang="ts">
import {
  computed,
  onBeforeUnmount,
  ref,
  watch,
} from "vue"

import { useRoute } from "vue-router"

import {
  ArrowLeft,
  ArrowRight,
  Check,
  RotateCcw,
  Trophy,
  Volume2,
  VolumeX,
} from "lucide-vue-next"

import { api } from "@/api/http"

import ErrorNotice from "@/components/ErrorNotice.vue"
import LoadingState from "@/components/LoadingState.vue"
import GameCard from "@/components/GameCard.vue"
import QuestionTimer from "@/components/QuestionTimer.vue"

import type {
  GameData,
  GameQuestion,
} from "@/types/game"

import {
  clearSeenQuestions,
  createSeries,
  loadSeenQuestions,
  saveSeenQuestions,
} from "@/utils/game"

import { apiErrorMessage } from "@/utils/errors"

import "../styles/pages/game.css"


const route = useRoute()

const game = ref<GameData | null>(null)

const series = ref<GameQuestion[]>([])
const currentIndex = ref(0)

const seenQuestions = ref<Set<string>>(
  new Set(),
)

const loading = ref(true)
const finished = ref(false)
const error = ref("")
const soundEnabled = ref(true)
const activeTimer = computed(() => {
  const question = currentQuestion.value
  const duration = question?.effective_time_limit_seconds
  return question?.has_timer && typeof duration === "number" && Number.isFinite(duration) && duration > 0 ? duration : null
})
const hasTimedCards = computed(() => game.value?.questions.some((question) => question.has_timer) ?? false)

let requestVersion = 0

let activeRequest: AbortController | null = null


/* ----------------------------------------------------------
   Computed values
   ---------------------------------------------------------- */

const currentQuestion = computed(() => {
  return series.value[currentIndex.value] ?? null
})

const totalQuestions = computed(() => {
  return game.value?.questions.length ?? 0
})

const seenCount = computed(() => {
  return seenQuestions.value.size
})

const seriesLength = computed(() => {
  return series.value.length
})

const currentPosition = computed(() => {
  return seriesLength.value
    ? currentIndex.value + 1
    : 0
})

const seriesProgress = computed(() => {
  if (!seriesLength.value) return 0

  return (
    currentPosition.value /
    seriesLength.value
  ) * 100
})

const listProgress = computed(() => {
  if (!totalQuestions.value) return 0

  return (
    seenCount.value /
    totalQuestions.value
  ) * 100
})

const listCompleted = computed(() => {
  return (
    totalQuestions.value > 0 &&
    seenCount.value >= totalQuestions.value
  )
})

const isLastQuestion = computed(() => {
  return (
    currentIndex.value ===
    seriesLength.value - 1
  )
})


/* ----------------------------------------------------------
   Game progression
   ---------------------------------------------------------- */

function markCurrentQuestionAsSeen() {
  if (!game.value || !currentQuestion.value) {
    return
  }

  const questionId = currentQuestion.value.id

  if (seenQuestions.value.has(questionId)) {
    return
  }

  const updatedSeen = new Set(
    seenQuestions.value,
  )

  updatedSeen.add(questionId)

  seenQuestions.value = updatedSeen

  saveSeenQuestions(
    game.value.id,
    updatedSeen,
  )
}

function startSeries(resetCycle = false) {
  if (!game.value) return

  if (resetCycle) {
    clearSeenQuestions(game.value.id)

    seenQuestions.value = new Set()
  }

  series.value = createSeries(
    game.value.questions,
    seenQuestions.value,
  )

  currentIndex.value = 0

  finished.value = (
    totalQuestions.value > 0 &&
    series.value.length === 0
  )

  if (!finished.value) {
    markCurrentQuestionAsSeen()
  }

  window.scrollTo({
    top: 0,
    behavior: "auto",
  })
}

function previousQuestion() {
  if (currentIndex.value <= 0) return

  currentIndex.value--

  window.scrollTo({
    top: 0,
    behavior: "auto",
  })
}

function nextQuestion() {
  if (finished.value || !currentQuestion.value) {
    return
  }

  if (isLastQuestion.value) {
    finished.value = true

    window.scrollTo({
      top: 0,
      behavior: "auto",
    })

    return
  }

  currentIndex.value++

  markCurrentQuestionAsSeen()

  window.scrollTo({
    top: 0,
    behavior: "auto",
  })
}

function continueGame() {
  startSeries(listCompleted.value)
}


/* ----------------------------------------------------------
   API loading
   ---------------------------------------------------------- */

async function loadGame() {
  const listId = String(
    route.params.id ?? "",
  )

  if (!listId) return

  const version = ++requestVersion

  activeRequest?.abort()

  const controller = new AbortController()

  activeRequest = controller

  loading.value = true
  error.value = ""

  game.value = null
  series.value = []
  currentIndex.value = 0
  seenQuestions.value = new Set()
  finished.value = false

  try {
    const response = await api.get<GameData>(
      `/lists/${encodeURIComponent(listId)}/play/`,
      {
        signal: controller.signal,
      },
    )

    if (version !== requestVersion) return

    game.value = response.data

    seenQuestions.value = loadSeenQuestions(
      game.value.id,
      game.value.questions,
    )

    startSeries()

  } catch (requestError) {
    if (version !== requestVersion) return

    error.value = apiErrorMessage(
      requestError,
      "Impossible de charger cette liste.",
    )

  } finally {
    if (version === requestVersion) {
      loading.value = false
      activeRequest = null
    }
  }
}

watch(
  () => route.params.id,
  () => {
    if (route.name === "list-play") {
      void loadGame()
    }
  },
  {
    immediate: true,
  },
)

onBeforeUnmount(() => {
  requestVersion++

  activeRequest?.abort()
})
</script>

<template>
  <div
    class="game-page"
    :data-color="game?.color ?? 'blue'"
  >

    <!-- Game header -->

    <header class="game-header">

      <RouterLink
        class="button button-ghost game-back"
        :to="{ name: 'home' }"
        aria-label="Quitter la partie"
      >
        <ArrowLeft aria-hidden="true" />
      </RouterLink>

      <h1 class="game-title">
        {{ game?.name ?? "Partie" }}
      </h1>

      <button v-if="hasTimedCards" type="button" class="button button-ghost game-back"
        :aria-label="soundEnabled ? 'Désactiver le son du chronomètre' : 'Activer le son du chronomètre'"
        :aria-pressed="soundEnabled" @click="soundEnabled = !soundEnabled">
        <Volume2 v-if="soundEnabled" aria-hidden="true" />
        <VolumeX v-else aria-hidden="true" />
      </button>

    </header>

    <!-- Loading -->

    <div
      v-if="loading"
      class="game-state"
    >
      <LoadingState />
    </div>

    <!-- Error -->

    <div
      v-else-if="error"
      class="game-state"
    >
      <ErrorNotice :message="error" />

      <button
        type="button"
        class="button button-primary"
        @click="loadGame"
      >
        Réessayer
      </button>
    </div>

    <!-- Empty list -->

    <div
      v-else-if="!totalQuestions"
      class="game-state"
    >
      <div class="game-empty">
        Cette liste ne contient aucune question.
      </div>
    </div>

    <!-- End of series -->

    <section
      v-else-if="finished"
      class="game-finished"
    >

      <div class="game-result-card">

        <Trophy
          class="game-trophy"
          aria-hidden="true"
        />

        <h2 class="game-result-title">
          {{
            listCompleted
              ? "Liste terminée !"
              : "Partie terminée !"
          }}
        </h2>

        <div class="game-result-count">
          {{ seenCount }} / {{ totalQuestions }}
        </div>

        <p class="game-result-label">
          Questions découvertes
        </p>

        <div
          class="game-progress-track game-result-progress"
          role="progressbar"
          aria-label="Progression dans la liste"
          :aria-valuenow="seenCount"
          :aria-valuemin="0"
          :aria-valuemax="totalQuestions"
        >
          <span
            :style="{
              width: `${listProgress}%`,
            }"
          ></span>
        </div>

      </div>

      <div class="game-result-actions">

        <button
          type="button"
          class="button button-secondary"
          @click="continueGame"
        >
          <RotateCcw
            v-if="listCompleted"
            aria-hidden="true"
          />

          {{
            listCompleted
              ? "Rejouer"
              : "Continuer à jouer"
          }}

          <ArrowRight
            v-if="!listCompleted"
            aria-hidden="true"
          />
        </button>

        <RouterLink
          class="button button-ghost"
          :to="{ name: 'home' }"
        >
          Retour à l'accueil
        </RouterLink>

      </div>

    </section>

    <!-- Active game -->

    <section
      v-else-if="currentQuestion"
      class="game-stage"
    >

      <!-- Progress -->

      <div class="game-progress">

        <span class="game-progress-count">
          {{ currentPosition }} /
          {{ seriesLength }}
        </span>

        <div
          class="game-progress-track"
          role="progressbar"
          aria-label="Progression dans la série"
          :aria-valuenow="currentPosition"
          :aria-valuemin="0"
          :aria-valuemax="seriesLength"
        >
          <span
            :style="{
              width: `${seriesProgress}%`,
            }"
          ></span>
        </div>

      </div>

      <GameCard :key="currentQuestion.id" :question="currentQuestion" />

      <QuestionTimer v-if="activeTimer !== null"
        :key="currentQuestion.id + ':' + activeTimer"
        :duration="activeTimer"
        :sound-enabled="soundEnabled" />

      <!-- Game controls -->

      <div class="game-controls">

        <button
          type="button"
          class="button button-ghost game-previous"
          :disabled="currentIndex === 0"
          aria-label="Question précédente"
          @click="previousQuestion"
        >
          <ArrowLeft aria-hidden="true" />
        </button>

        <button
          type="button"
          class="button button-secondary game-next"
          @click="nextQuestion"
        >
          {{
            isLastQuestion
              ? "Terminer"
              : "Suivante"
          }}

          <Check
            v-if="isLastQuestion"
            aria-hidden="true"
          />

          <ArrowRight
            v-else
            aria-hidden="true"
          />

        </button>

      </div>

    </section>

  </div>
</template>
