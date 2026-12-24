
<script setup lang="ts">
import {
  computed,
  nextTick,
  onBeforeUnmount,
  ref,
  watch,
} from "vue"

import { useRoute } from "vue-router"

import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Check,
  RotateCcw,
  Trophy,
  Volume2,
  VolumeX,
} from "lucide-vue-next"

import { api } from "@/api/http"
import { isNetworkFailure, loadOfflineGame } from "@/pwa/offline"

import ErrorNotice from "@/components/ErrorNotice.vue"
import LoadingState from "@/components/LoadingState.vue"
import GameCard from "@/components/GameCard.vue"
import GameRules from "@/components/GameRules.vue"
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
import { hasReadRules, markRulesRead } from "@/utils/gameRules"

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
const showIntro = ref(false)
const rulesOpen = ref(false)
const rulesVisible = computed(() => showIntro.value || rulesOpen.value)
const rulesScreen = ref<HTMLElement | null>(null)
const rulesTrigger = ref<HTMLButtonElement | null>(null)
const description = computed(() => game.value?.description?.trim() ?? "")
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
  if (rulesVisible.value || currentIndex.value <= 0) return

  currentIndex.value--

  window.scrollTo({
    top: 0,
    behavior: "auto",
  })
}

function nextQuestion() {
  if (rulesVisible.value || finished.value || !currentQuestion.value) {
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
  if (rulesVisible.value) return
  startSeries(listCompleted.value)
}

/* The introduction is not a question and does not change card progress. */
function beginGame() {
  if (!game.value || !showIntro.value) return
  markRulesRead(game.value.id)
  showIntro.value = false
  startSeries()
}

function openRules() {
  if (loading.value || error.value || rulesVisible.value || !description.value) return

  // Keep the game stage mounted with v-show. Its card and timer
  // retain their internal state while the rules occupy the screen.
  rulesOpen.value = true
  void nextTick(() => {
    if (!rulesOpen.value) return
    window.scrollTo({ top: 0, behavior: "auto" })
    rulesScreen.value?.focus({ preventScroll: true })
  })
}

function closeRules() {
  rulesOpen.value = false
}

function dismissRules() {
  if (showIntro.value) {
    beginGame()
    return
  }

  if (!rulesOpen.value) return
  closeRules()
  void nextTick(() => {
    if (rulesVisible.value || loading.value) return
    window.scrollTo({ top: 0, behavior: "auto" })
    rulesTrigger.value?.focus({ preventScroll: true })
  })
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

  closeRules()
  showIntro.value = false
  loading.value = true
  error.value = ""

  game.value = null
  series.value = []
  currentIndex.value = 0
  seenQuestions.value = new Set()
  finished.value = false

  try {
    let result: GameData | null = null
    if (navigator.onLine) {
      try {
        const response = await api.get<GameData>(
          `/lists/${encodeURIComponent(listId)}/play/`,
          { signal: controller.signal, timeout: 5_000 },
        )
        result = response.data
      } catch (requestError) {
        if (!isNetworkFailure(requestError)) throw requestError
      }
    }

    if (version !== requestVersion) return

    if (!result) {
      result = await loadOfflineGame(listId)
    }

    if (version !== requestVersion) return

    if (!result) {
      error.value = "Cette liste n’a pas été téléchargée. Connecte-toi à Internet pour jouer."
      return
    }

    game.value = result

    seenQuestions.value = loadSeenQuestions(
      game.value.id,
      game.value.questions,
    )

    if (description.value && totalQuestions.value > 0 && !hasReadRules(game.value.id)) {
      showIntro.value = true
      window.scrollTo({ top: 0, behavior: "auto" })
    } else {
      startSeries()
    }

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
  closeRules()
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

      <button
        v-if="description && !rulesVisible && !loading && !error"
        ref="rulesTrigger"
        type="button"
        class="button button-ghost game-rules-trigger"
        aria-label="Afficher les règles du jeu"
        title="Règles du jeu"
        @click="openRules"
      >
        <BookOpen aria-hidden="true" />
      </button>

    </header>

    <!-- The same rules screen is used for the introduction and during play. -->
    <section
      v-if="rulesVisible && !loading && !error"
      ref="rulesScreen"
      class="game-intro"
      tabindex="-1"
      aria-labelledby="game-intro-title"
    >
      <GameRules
        :description="description"
        :question-count="totalQuestions"
        heading-id="game-intro-title"
      />
      <button type="button" class="button button-primary game-rules-action" @click="dismissRules">
        {{ showIntro ? "C’est parti !" : finished || !currentQuestion ? "Fermer" : "Reprendre la partie" }}
        <ArrowRight aria-hidden="true" />
      </button>
    </section>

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
      v-else-if="!showIntro && !totalQuestions"
      v-show="!rulesOpen"
      class="game-state"
    >
      <div class="game-empty">
        Cette liste ne contient aucune question.
      </div>
    </div>

    <!-- End of series -->

    <section
      v-else-if="!showIntro && finished"
      v-show="!rulesOpen"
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
      v-else-if="!showIntro && currentQuestion"
      v-show="!rulesOpen"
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

        <button
          v-if="hasTimedCards"
          type="button"
          class="button button-ghost game-sound"
          :aria-label="soundEnabled ? 'Désactiver le son du chronomètre' : 'Activer le son du chronomètre'"
          :aria-pressed="soundEnabled"
          @click="soundEnabled = !soundEnabled"
        >
          <Volume2 v-if="soundEnabled" aria-hidden="true" />
          <VolumeX v-else aria-hidden="true" />
        </button>

      </div>

      <GameCard :key="currentQuestion.id" :question="currentQuestion" />

      <QuestionTimer v-if="activeTimer !== null"
        :key="currentQuestion.id + ':' + activeTimer"
        :duration="activeTimer"
        :sound-enabled="soundEnabled"
        :pause-for-rules="rulesOpen" />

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

