
<script setup lang="ts">
import {
  computed,
  reactive,
  ref,
  watch,
} from "vue"

import { useRoute, useRouter } from "vue-router"

import {
  ArrowLeft,
  ImagePlus,
  Pencil,
  Play,
  Plus,
  Search,
  Settings,
  Trash2,
  Users,
} from "lucide-vue-next"

import { api } from "@/api/http"

import ErrorNotice from "@/components/ErrorNotice.vue"
import LoadingState from "@/components/LoadingState.vue"
import QuestionOptionsFields from "@/components/QuestionOptionsFields.vue"
import { DEFAULT_TIMER_SECONDS, MAX_TIMER_SECONDS, emptyQuestionOptions, validDuration, validOptions, questionOptionsPayload, appendQuestionOptions, type QuestionOptionsPayload } from "@/utils/questionOptions"

import { useAuthStore } from "@/stores/auth"

import type {
  Collaboration,
  PaginatedResponse,
  Question,
  QuestionList,
} from "@/types"

import { apiErrorMessage } from "@/utils/errors"

import "../styles/pages/list-editor.css"


type EditorTab =
  | "questions"
  | "settings"
  | "collaborators"

type AddMode =
  | "single"
  | "bulk"

type CollaborationRole =
  | "contributor"
  | "administrator"


interface BulkQuestionResponse {
  added_count: number
  skipped_count: number
  questions: Question[]
}


const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const item = ref<QuestionList | null>(null)

const questions = ref<Question[]>([])
const collaborations = ref<Collaboration[]>([])

const loading = ref(false)
const busy = ref(false)

const loadError = ref("")
const actionError = ref("")
const success = ref("")

const activeTab = ref<EditorTab>("questions")
const addMode = ref<AddMode>("single")

let requestVersion = 0


/* ----------------------------------------------------------
   List information
   ---------------------------------------------------------- */

const listForm = reactive({
  name: "",
  description: "",
  visibility: "private" as "public" | "private",
  default_time_limit_seconds: DEFAULT_TIMER_SECONDS as number | string,
})

const isNew = computed(() => {
  return route.name === "list-create"
})

const listId = computed(() => {
  return String(route.params.id ?? "")
})

const canAdminister = computed(() => {
  return [
    "owner",
    "administrator",
  ].includes(
    item.value?.current_user_role ?? "",
  )
})

const canContribute = computed(() => {
  return [
    "owner",
    "administrator",
    "contributor",
  ].includes(
    item.value?.current_user_role ?? "",
  )
})

const isOwner = computed(() => {
  return item.value?.current_user_role === "owner"
})


/* ----------------------------------------------------------
   Adding questions
   ---------------------------------------------------------- */

const newQuestion = ref("")
const newOptions = ref(emptyQuestionOptions())
const savedDefaultDuration = computed(() => item.value?.default_time_limit_seconds ?? DEFAULT_TIMER_SECONDS)

const newQuestionImage = ref<File | null>(null)

const newImageInput = ref<HTMLInputElement | null>(
  null,
)

const bulkText = ref("")

const bulkQuestions = computed(() => {
  return bulkText.value
    .split(/\r?\n/)
    .map((text) => text.trim())
    .filter(Boolean)
})

const validBulkInput = computed(() => {
  return (
    bulkQuestions.value.length > 0 &&
    bulkQuestions.value.length <= 200 &&
    bulkQuestions.value.every(
      (text) => text.length <= 4000,
    )
  )
})


/* ----------------------------------------------------------
   Editing questions
   ---------------------------------------------------------- */

const editingId = ref<string | null>(null)

const editText = ref("")
const editOptions = ref(emptyQuestionOptions())
const editImage = ref<File | null>(null)
const removeEditImage = ref(false)

const questionSearch = ref("")
const visibleCount = ref(30)

const filteredQuestions = computed(() => {
  const search = questionSearch.value
    .trim()
    .toLowerCase()

  return questions.value
    .filter((question) => {
      return (
        !search ||
        question.text
          .toLowerCase()
          .includes(search)
      )
    })
    .reverse()
})

const displayedQuestions = computed(() => {
  return filteredQuestions.value.slice(
    0,
    visibleCount.value,
  )
})

watch(questionSearch, () => {
  visibleCount.value = 30
})


/* ----------------------------------------------------------
   Collaborators
   ---------------------------------------------------------- */

const collaboratorForm = reactive({
  email: "",
  role: "contributor" as CollaborationRole,
})

function roleLabel(role: CollaborationRole) {
  return role === "administrator"
    ? "Administrateur"
    : "Contributeur"
}


/* ----------------------------------------------------------
   Shared helpers
   ---------------------------------------------------------- */

function clearFeedback() {
  actionError.value = ""
  success.value = ""
}

async function runAction(
  action: () => Promise<void>,
  fallback: string,
) {
  if (busy.value) return

  busy.value = true

  clearFeedback()

  try {
    await action()

  } catch (requestError) {
    actionError.value = apiErrorMessage(
      requestError,
      fallback,
    )

  } finally {
    busy.value = false
  }
}

async function fetchAll<T>(
  url: string,
): Promise<T[]> {
  const results: T[] = []

  let page = 1

  while (true) {
    const response = await api.get<
      PaginatedResponse<T> | T[]
    >(
      url,
      {
        params: {
          page,
        },
      },
    )

    const data = response.data

    if (Array.isArray(data)) {
      return [...results, ...data]
    }

    results.push(...data.results)

    if (!data.next || !data.results.length) {
      return results
    }

    page++
  }
}

function syncListForm(list: QuestionList) {
  listForm.name = list.name
  listForm.description = list.description
  listForm.visibility = list.visibility
  listForm.default_time_limit_seconds = list.default_time_limit_seconds ?? DEFAULT_TIMER_SECONDS
}

function resetListForm() {
  listForm.name = ""
  listForm.description = ""
  listForm.visibility = "private"
  listForm.default_time_limit_seconds = DEFAULT_TIMER_SECONDS
}

function switchTab(tab: EditorTab) {
  activeTab.value = tab

  clearFeedback()
  cancelQuestionEdit()
}

function getSelectedFile(event: Event) {
  const input = event.target as HTMLInputElement

  return input.files?.[0] ?? null
}

function selectNewImage(event: Event) {
  newQuestionImage.value = getSelectedFile(event)
}

function selectEditImage(event: Event) {
  editImage.value = getSelectedFile(event)

  if (editImage.value) {
    removeEditImage.value = false
  }
}

function resetNewQuestion() {
  newQuestion.value = ""
  newOptions.value = emptyQuestionOptions()
  newQuestionImage.value = null

  if (newImageInput.value) {
    newImageInput.value.value = ""
  }
}

function syncQuestionCount() {
  if (item.value) {
    item.value.question_count = questions.value.length
  }
}


/* ----------------------------------------------------------
   Loading
   ---------------------------------------------------------- */

async function loadEditor() {
  const version = ++requestVersion

  loading.value = !isNew.value

  loadError.value = ""

  clearFeedback()

  item.value = null
  questions.value = []
  collaborations.value = []

  activeTab.value = "questions"
  addMode.value = "single"

  questionSearch.value = ""
  visibleCount.value = 30

  bulkText.value = ""

  collaboratorForm.email = ""
  collaboratorForm.role = "contributor"

  resetNewQuestion()
  cancelQuestionEdit()
  resetListForm()

  if (isNew.value) {
    return
  }

  const id = listId.value

  if (!id) {
    loading.value = false
    return
  }

  try {
    const response = await api.get<QuestionList>(
      `/lists/${id}/`,
    )

    if (version !== requestVersion) return

    const list = response.data

    const role = list.current_user_role

    if (
      role !== "owner" &&
      role !== "administrator" &&
      role !== "contributor"
    ) {
      loadError.value = (
        "Tu n'as pas les droits nécessaires "
        + "pour modifier cette liste."
      )

      return
    }

    const [loadedQuestions, loadedCollaborators] =
      await Promise.all([
        fetchAll<Question>(
          `/lists/${id}/questions/`,
        ),

        role === "owner" || role === "administrator"
          ? fetchAll<Collaboration>(
              `/lists/${id}/collaborators/`,
            )
          : Promise.resolve([] as Collaboration[]),
      ])

    if (version !== requestVersion) return

    item.value = list

    syncListForm(list)

    questions.value = loadedQuestions
    collaborations.value = loadedCollaborators

    syncQuestionCount()

  } catch (requestError) {
    if (version !== requestVersion) return

    loadError.value = apiErrorMessage(
      requestError,
      "Impossible de charger cette liste.",
    )

  } finally {
    if (version === requestVersion) {
      loading.value = false
    }
  }
}

watch(
  () => route.fullPath,
  () => {
    if (
      route.name === "list-create" ||
      route.name === "list-edit"
    ) {
      void loadEditor()
    }
  },
  {
    immediate: true,
  },
)


/* ----------------------------------------------------------
   Save list information
   ---------------------------------------------------------- */

async function saveList() {
  if (!validDuration(listForm.default_time_limit_seconds)) return
  const payload = {
    name: listForm.name.trim(),
    description: listForm.description.trim(),
    visibility: listForm.visibility,
    default_time_limit_seconds: listForm.default_time_limit_seconds,
  }

  if (!payload.name) return

  if (!isNew.value && !canAdminister.value) {
    return
  }

  await runAction(
    async () => {
      if (isNew.value) {
        const response = await api.post<QuestionList>(
          "/lists/",
          payload,
        )

        await router.replace({
          name: "list-edit",

          params: {
            id: response.data.id,
          },
        })

      } else {
        const id = listId.value

        const response = await api.patch<QuestionList>(
          `/lists/${id}/`,
          payload,
        )

        if (item.value?.id !== id) return

        item.value = response.data

        syncListForm(response.data)
        syncQuestionCount()

        success.value = "Liste enregistrée."
      }
    },
    "Impossible d'enregistrer la liste.",
  )
}


/* ----------------------------------------------------------
   Add one question
   ---------------------------------------------------------- */

async function addQuestion() {
  const text = newQuestion.value.trim()

  if (!canContribute.value || !text || !validOptions(newOptions.value)) return

  const id = listId.value

  await runAction(
    async () => {
      const formData = new FormData()

      formData.append("text", text)
      appendQuestionOptions(formData, questionOptionsPayload(newOptions.value))

      if (newQuestionImage.value) {
        formData.append(
          "image",
          newQuestionImage.value,
        )
      }

      const response = await api.post<Question>(
        `/lists/${id}/questions/`,
        formData,
      )

      if (item.value?.id !== id) return

      questions.value.push(response.data)

      resetNewQuestion()
      syncQuestionCount()

      questionSearch.value = ""
      visibleCount.value = 30

      success.value = "Question ajoutée."
    },
    "Impossible d'ajouter la question.",
  )
}


/* ----------------------------------------------------------
   Add multiple questions
   ---------------------------------------------------------- */

async function addBulkQuestions() {
  if (
    !canContribute.value ||
    !validBulkInput.value
  ) {
    return
  }

  const id = listId.value

  const payload = {
    questions: [...bulkQuestions.value],
  }

  await runAction(
    async () => {
      const response =
        await api.post<BulkQuestionResponse>(
          `/lists/${id}/questions/bulk/`,
          payload,
        )

      if (item.value?.id !== id) return

      questions.value.push(
        ...response.data.questions,
      )

      syncQuestionCount()

      bulkText.value = ""

      questionSearch.value = ""
      visibleCount.value = 30

      const added = response.data.added_count
      const skipped = response.data.skipped_count

      success.value =
        `${added} question(s) ajoutée(s).`

      if (skipped > 0) {
        success.value +=
          ` ${skipped} doublon(s) ignoré(s).`
      }
    },
    "Impossible d'ajouter les questions.",
  )
}


/* ----------------------------------------------------------
   Edit and delete questions
   ---------------------------------------------------------- */

function canModifyQuestion(question: Question) {
  return (
    canAdminister.value ||
    Boolean(auth.user && question.author?.id === auth.user.id)
  )
}

function beginQuestionEdit(question: Question) {
  if (
    busy.value ||
    !canModifyQuestion(question)
  ) {
    return
  }

  clearFeedback()

  editingId.value = question.id
  editText.value = question.text
  editOptions.value = {
    hasChoices: question.choices?.length === 2 || question.choices?.length === 4,
    choiceCount: question.choices?.length === 4 ? 4 : 2,
    choiceC: question.choices?.[2] ?? "",
    choiceD: question.choices?.[3] ?? "",
    choiceA: question.choices?.[0] ?? "",
    choiceB: question.choices?.[1] ?? "",
    hasAnswer: !!question.answer?.trim(),
    answer: question.answer ?? "",
    hasTimer: question.has_timer ?? false,
    duration: question.time_limit_seconds ?? "",
  }

  editImage.value = null
  removeEditImage.value = false
}

function cancelQuestionEdit() {
  editingId.value = null
  editText.value = ""
  editOptions.value = emptyQuestionOptions()
  editImage.value = null
  removeEditImage.value = false
}

async function saveQuestion(question: Question) {
  const text = editText.value.trim()

  if (
    !text ||
    !validOptions(editOptions.value) ||
    !canModifyQuestion(question)
  ) {
    return
  }

  const id = listId.value

  await runAction(
    async () => {
      let payload:
        | FormData
        | (QuestionOptionsPayload & { text: string; image?: null })

      if (editImage.value) {
        const formData = new FormData()

        formData.append("text", text)
        appendQuestionOptions(formData, questionOptionsPayload(editOptions.value))

        formData.append(
          "image",
          editImage.value,
        )

        payload = formData

      } else {
        payload = {
          text,
          ...questionOptionsPayload(editOptions.value),
        }

        if (removeEditImage.value) {
          payload.image = null
        }
      }

      const response = await api.patch<Question>(
        `/lists/${id}/questions/${question.id}/`,
        payload,
      )

      if (item.value?.id !== id) return

      const index = questions.value.findIndex(
        (entry) => entry.id === question.id,
      )

      if (index >= 0) {
        questions.value[index] = response.data
      }

      cancelQuestionEdit()

      success.value = "Question enregistrée."
    },
    "Impossible de modifier la question.",
  )
}

async function deleteQuestion(question: Question) {
  if (
    busy.value ||
    !canModifyQuestion(question)
  ) {
    return
  }

  if (!window.confirm("Supprimer cette question ?")) {
    return
  }

  const id = listId.value

  await runAction(
    async () => {
      await api.delete(
        `/lists/${id}/questions/${question.id}/`,
      )

      if (item.value?.id !== id) return

      questions.value = questions.value.filter(
        (entry) => entry.id !== question.id,
      )

      if (editingId.value === question.id) {
        cancelQuestionEdit()
      }

      syncQuestionCount()

      success.value = "Question supprimée."
    },
    "Impossible de supprimer la question.",
  )
}


/* ----------------------------------------------------------
   Manage collaborators
   ---------------------------------------------------------- */

async function addCollaborator() {
  if (!canAdminister.value) return

  const id = listId.value

  const payload = {
    email: collaboratorForm.email.trim(),
    role: collaboratorForm.role,
  }

  if (!payload.email) return

  await runAction(
    async () => {
      const response = await api.post<Collaboration>(
        `/lists/${id}/collaborators/`,
        payload,
      )

      if (item.value?.id !== id) return

      if (response.data.user.id === auth.user?.id) {
        await loadEditor()
        return
      }

      const index = collaborations.value.findIndex(
        (entry) => entry.id === response.data.id,
      )

      if (index >= 0) {
        collaborations.value[index] = response.data

      } else {
        collaborations.value.push(response.data)
      }

      collaboratorForm.email = ""

      success.value = "Collaborateur enregistré."
    },
    "Impossible d'ajouter le collaborateur.",
  )
}

async function changeCollaboratorRole(
  collaboration: Collaboration,
  event: Event,
) {
  if (
    busy.value ||
    !canAdminister.value ||
    collaboration.user.id === auth.user?.id
  ) {
    return
  }

  const input = event.target as HTMLSelectElement

  const role = input.value

  if (
    role !== "contributor" &&
    role !== "administrator"
  ) {
    return
  }

  const id = listId.value

  await runAction(
    async () => {
      const response = await api.patch<Collaboration>(
        `/lists/${id}/collaborators/${collaboration.id}/`,
        {
          role,
        },
      )

      if (item.value?.id !== id) return

      Object.assign(collaboration, response.data)

      success.value = "Permissions modifiées."
    },
    "Impossible de modifier les permissions.",
  )

  input.value = collaboration.role
}

async function removeCollaborator(
  collaboration: Collaboration,
) {
  if (
    busy.value ||
    !canAdminister.value ||
    collaboration.user.id === auth.user?.id
  ) {
    return
  }

  if (!window.confirm("Retirer ce collaborateur ?")) {
    return
  }

  const id = listId.value

  await runAction(
    async () => {
      await api.delete(
        `/lists/${id}/collaborators/${collaboration.id}/`,
      )

      if (item.value?.id !== id) return

      collaborations.value = collaborations.value.filter(
        (entry) => entry.id !== collaboration.id,
      )

      success.value = "Collaborateur retiré."
    },
    "Impossible de retirer le collaborateur.",
  )
}


/* ----------------------------------------------------------
   Delete list
   ---------------------------------------------------------- */

async function deleteList() {
  if (!isOwner.value || busy.value) return

  const confirmed = window.confirm(
    "Supprimer cette liste ? "
    + "Elle ne sera plus accessible aux joueurs.",
  )

  if (!confirmed) return

  const id = listId.value

  await runAction(
    async () => {
      await api.delete(
        `/lists/${id}/`,
      )

      await router.push({
        name: "profile",
      })
    },
    "Impossible de supprimer la liste.",
  )
}
</script>

<template>
  <div class="container list-editor">

    <!-- Header -->

    <header class="list-editor-header">

      <RouterLink
        class="list-editor-back"
        :to="{ name: 'profile' }"
      >
        <ArrowLeft
          :size="18"
          aria-hidden="true"
        />

        Mon espace
      </RouterLink>

      <div class="list-editor-heading">

        <div>

          <h1>
            {{
              isNew
                ? "Créer une liste"
                : item?.name ?? "Modifier la liste"
            }}
          </h1>

          <p v-if="item">
            {{ questions.length }} question{{
              questions.length > 1 ? "s" : ""
            }}
          </p>

        </div>

        <RouterLink
          v-if="item && questions.length"
          class="button button-secondary list-editor-play"
          :to="{
            name: 'list-play',
            params: { id: item.id },
          }"
        >
          <Play
            :size="18"
            aria-hidden="true"
          />

          Jouer
        </RouterLink>

      </div>

    </header>

    <LoadingState v-if="loading" />

    <div
      v-else-if="loadError"
      class="list-editor-feedback"
    >
      <ErrorNotice :message="loadError" />

      <button
        type="button"
        class="button button-ghost"
        @click="loadEditor"
      >
        Réessayer
      </button>
    </div>

    <template v-else-if="isNew || item">

      <!-- Tabs -->

      <nav
        v-if="item"
        class="list-editor-tabs"
        aria-label="Sections de l'éditeur"
      >

        <button
          type="button"
          class="list-editor-tab"
          :class="{
            'is-active': activeTab === 'questions',
          }"
          :aria-pressed="activeTab === 'questions'"
          :disabled="busy"
          @click="switchTab('questions')"
        >
          <Pencil aria-hidden="true" />

          Questions
        </button>

        <button
          v-if="canAdminister"
          type="button"
          class="list-editor-tab"
          :class="{
            'is-active': activeTab === 'settings',
          }"
          :aria-pressed="activeTab === 'settings'"
          :disabled="busy"
          @click="switchTab('settings')"
        >
          <Settings aria-hidden="true" />

          Paramètres
        </button>

        <button
          v-if="canAdminister"
          type="button"
          class="list-editor-tab"
          :class="{
            'is-active': activeTab === 'collaborators',
          }"
          :aria-pressed="activeTab === 'collaborators'"
          :disabled="busy"
          @click="switchTab('collaborators')"
        >
          <Users aria-hidden="true" />

          Collaborateurs
        </button>

      </nav>

      <!-- Feedback -->

      <div
        v-if="actionError || success"
        class="list-editor-feedback"
      >

        <ErrorNotice
          v-if="actionError"
          :message="actionError"
        />

        <div
          v-if="success"
          class="notice notice-success"
          role="status"
        >
          {{ success }}
        </div>

      </div>

      <!-- Create / settings -->

      <template
        v-if="
          isNew ||
          (activeTab === 'settings' && canAdminister)
        "
      >

        <section class="list-editor-panel">

          <h2 v-if="!isNew">
            Informations de la liste
          </h2>

          <form
            class="form-stack"
            @submit.prevent="saveList"
          >

            <label>
              Nom de la liste

              <input
                v-model="listForm.name"
                type="text"
                maxlength="200"
                placeholder="Questions entre amis"
                :disabled="busy"
                required
              />
            </label>

            <label>
              Description facultative

              <textarea
                v-model="listForm.description"
                rows="3"
                placeholder="De quoi parle cette liste ?"
                :disabled="busy"
              ></textarea>
            </label>

            <label>
              Visibilité

              <select
                v-model="listForm.visibility"
                :disabled="busy"
              >
                <option value="private">
                  Privée
                </option>

                <option value="public">
                  Publique
                </option>
              </select>
            </label>

            <label>
              Durée par défaut du chronomètre (secondes)
              <input v-model.number="listForm.default_time_limit_seconds" type="number"
                min="1" :max="MAX_TIMER_SECONDS" step="1" required :disabled="busy" />
              <span class="list-editor-help">Utilisée uniquement par les questions chronométrées sans durée personnalisée.</span>
            </label>

            <p class="list-editor-help">
              {{
                listForm.visibility === "private"
                  ? "Seulement toi et tes collaborateurs."
                  : "Tout le monde peut jouer à cette liste."
              }}
            </p>

            <button
              type="submit"
              class="button button-primary list-editor-submit"
              :disabled="busy || !listForm.name.trim() || !validDuration(listForm.default_time_limit_seconds)"
            >
              {{
                busy
                  ? "Enregistrement…"
                  : isNew
                    ? "Créer la liste"
                    : "Enregistrer"
              }}
            </button>

          </form>

        </section>

        <section
          v-if="item && isOwner"
          class="list-editor-danger"
        >

          <div>
            <h2>Supprimer la liste</h2>

            <p>
              Elle ne sera plus accessible aux joueurs.
            </p>
          </div>

          <button
            type="button"
            class="button button-danger"
            :disabled="busy"
            @click="deleteList"
          >
            Supprimer
          </button>

        </section>

      </template>

      <!-- Questions -->

      <template
        v-else-if="
          item &&
          activeTab === 'questions' &&
          canContribute
        "
      >

        <section class="list-editor-panel">

          <h2>Ajouter des questions</h2>

          <div class="list-editor-add-modes">

            <button
              type="button"
              class="list-editor-mode"
              :class="{
                'is-active': addMode === 'single',
              }"
              :aria-pressed="addMode === 'single'"
              :disabled="busy"
              @click="addMode = 'single'"
            >
              Une question
            </button>

            <button
              type="button"
              class="list-editor-mode"
              :class="{
                'is-active': addMode === 'bulk',
              }"
              :aria-pressed="addMode === 'bulk'"
              :disabled="busy"
              @click="addMode = 'bulk'"
            >
              Plusieurs
            </button>

          </div>

          <!-- Single question -->

          <form
            v-if="addMode === 'single'"
            class="form-stack"
            @submit.prevent="addQuestion"
          >

            <label>
              Question

              <textarea
                v-model="newQuestion"
                rows="3"
                maxlength="4000"
                placeholder="Écris ta question…"
                :disabled="busy"
                required
              ></textarea>
            </label>

            <QuestionOptionsFields v-model="newOptions" :disabled="busy" :default-duration="savedDefaultDuration" />

            <div class="list-editor-add-actions">

              <label class="list-editor-file">
                <span>
                  <ImagePlus
                    :size="18"
                    aria-hidden="true"
                  />

                  Image facultative
                </span>

                <input
                  ref="newImageInput"
                  type="file"
                  accept="image/*"
                  :disabled="busy"
                  @change="selectNewImage"
                />
              </label>

              <button
                type="submit"
                class="button button-secondary"
                :disabled="busy || !newQuestion.trim() || !validOptions(newOptions)"
              >
                <Plus
                  :size="18"
                  aria-hidden="true"
                />

                Ajouter
              </button>

            </div>

          </form>

          <!-- Multiple questions -->

          <form
            v-else
            class="form-stack"
            @submit.prevent="addBulkQuestions"
          >

            <label>
              Une question par ligne

              <textarea
                v-model="bulkText"
                rows="7"
                placeholder="Première question…&#10;Deuxième question…&#10;Troisième question…"
                :disabled="busy"
              ></textarea>
            </label>

            <div class="list-editor-add-actions">

              <span class="list-editor-help">
                {{ bulkQuestions.length }} / 200 questions
              </span>

              <button
                type="submit"
                class="button button-secondary"
                :disabled="busy || !validBulkInput"
              >
                <Plus
                  :size="18"
                  aria-hidden="true"
                />

                Ajouter {{ bulkQuestions.length }}
                question{{
                  bulkQuestions.length > 1 ? "s" : ""
                }}
              </button>

            </div>

            <p
              v-if="bulkQuestions.length && !validBulkInput"
              class="list-editor-validation"
              role="alert"
            >
              200 questions maximum par ajout,
              avec 4 000 caractères maximum par question.
            </p>

          </form>

        </section>

        <!-- Search -->

        <section class="list-editor-question-section">

          <h2>
            Questions de la liste
          </h2>

          <label class="list-editor-search">

            <Search
              :size="20"
              aria-hidden="true"
            />

            <input
              v-model="questionSearch"
              type="search"
              placeholder="Rechercher une question…"
              aria-label="Rechercher une question"
            />

          </label>

          <p
            v-if="!filteredQuestions.length"
            class="list-editor-empty"
          >
            {{
              questionSearch.trim()
                ? "Aucune question trouvée."
                : "Aucune question pour le moment."
            }}
          </p>

          <div class="list-editor-question-list">

            <article
              v-for="question in displayedQuestions"
              :key="question.id"
              class="list-editor-question"
            >

              <!-- Edit mode -->

              <form
                v-if="editingId === question.id"
                class="form-stack list-editor-inline-form"
                @submit.prevent="saveQuestion(question)"
              >

                <label>
                  Modifier la question

                  <textarea
                    v-model="editText"
                    rows="3"
                    maxlength="4000"
                    :disabled="busy"
                    required
                  ></textarea>
                </label>

                <QuestionOptionsFields v-model="editOptions" :disabled="busy" :default-duration="savedDefaultDuration" />

                <label class="list-editor-file">
                  <span>
                    <ImagePlus
                      :size="18"
                      aria-hidden="true"
                    />

                    Remplacer ou ajouter une image
                  </span>

                  <input
                    type="file"
                    accept="image/*"
                    :disabled="busy"
                    @change="selectEditImage"
                  />
                </label>

                <label
                  v-if="question.image && !editImage"
                  class="list-editor-checkbox"
                >
                  <input
                    v-model="removeEditImage"
                    type="checkbox"
                    :disabled="busy"
                  />

                  Retirer l'image actuelle
                </label>

                <ErrorNotice
                  v-if="actionError"
                  :message="actionError"
                />

                <div class="list-editor-inline-actions">

                  <button
                    type="button"
                    class="button button-ghost button-small"
                    :disabled="busy"
                    @click="cancelQuestionEdit"
                  >
                    Annuler
                  </button>

                  <button
                    type="submit"
                    class="button button-secondary button-small"
                    :disabled="busy || !editText.trim() || !validOptions(editOptions)"
                  >
                    Enregistrer
                  </button>

                </div>

              </form>

              <!-- Read mode -->

              <template v-else>

                <div class="list-editor-question-body">

                  <img
                    v-if="question.image"
                    class="list-editor-thumbnail"
                    :src="question.image"
                    alt=""
                    loading="lazy"
                  />

                  <div class="list-editor-question-content">

                    <p class="list-editor-question-text">
                      {{ question.text }}
                    </p>

                    <p v-if="question.choices?.length" class="list-editor-author">
                      Choix : {{ question.choices.join(" / ") }}
                    </p>
                    <p v-if="question.answer" class="list-editor-author">
                      Réponse : {{ question.answer }}
                    </p>
                    <span v-if="question.has_timer" class="list-editor-author">
                      Chrono : {{ question.time_limit_seconds ?? savedDefaultDuration }} s
                    </span>

                    <span
                      v-if="
                        question.author?.id !== auth.user?.id &&
                        question.author?.display_name
                      "
                      class="list-editor-author"
                    >
                      Par {{ question.author?.display_name }}
                    </span>

                  </div>

                </div>

                <div
                  v-if="canModifyQuestion(question)"
                  class="list-editor-question-actions"
                >

                  <button
                    type="button"
                    class="button button-ghost list-editor-icon-button"
                    aria-label="Modifier la question"
                    :disabled="busy"
                    @click="beginQuestionEdit(question)"
                  >
                    <Pencil aria-hidden="true" />
                  </button>

                  <button
                    type="button"
                    class="button button-ghost list-editor-icon-button list-editor-delete-button"
                    aria-label="Supprimer la question"
                    :disabled="busy"
                    @click="deleteQuestion(question)"
                  >
                    <Trash2 aria-hidden="true" />
                  </button>

                </div>

              </template>

            </article>

          </div>

          <button
            v-if="visibleCount < filteredQuestions.length"
            type="button"
            class="button button-ghost button-full"
            @click="visibleCount += 30"
          >
            Afficher plus de questions
            ({{ displayedQuestions.length }} /
            {{ filteredQuestions.length }})
          </button>

        </section>

      </template>

      <!-- Collaborators -->

      <template
        v-else-if="
          item &&
          activeTab === 'collaborators' &&
          canAdminister
        "
      >

        <section class="list-editor-panel">

          <h2>Ajouter un collaborateur</h2>

          <form
            class="form-stack"
            @submit.prevent="addCollaborator"
          >

            <label>
              Adresse e-mail

              <input
                v-model="collaboratorForm.email"
                type="email"
                placeholder="ami@exemple.fr"
                :disabled="busy"
                required
              />
            </label>

            <label>
              Permissions

              <select
                v-model="collaboratorForm.role"
                :disabled="busy"
              >
                <option value="contributor">
                  Contributeur
                </option>

                <option value="administrator">
                  Administrateur
                </option>
              </select>
            </label>

            <p class="list-editor-help">
              {{
                collaboratorForm.role === "contributor"
                  ? "Peut ajouter, modifier et supprimer ses propres questions."
                  : "Peut gérer la liste, toutes ses questions et ses collaborateurs."
              }}
            </p>

            <button
              type="submit"
              class="button button-primary list-editor-submit"
              :disabled="busy || !collaboratorForm.email.trim()"
            >
              <Plus
                :size="18"
                aria-hidden="true"
              />

              Ajouter
            </button>

          </form>

        </section>

        <section class="list-editor-question-section">

          <h2>Collaborateurs</h2>

          <p
            v-if="!collaborations.length"
            class="list-editor-empty"
          >
            Aucun collaborateur pour le moment.
          </p>

          <div class="list-editor-question-list">

            <article
              v-for="collaboration in collaborations"
              :key="collaboration.id"
              class="list-editor-collaborator"
            >

              <div class="list-editor-person">

                <div
                  class="list-editor-person-avatar"
                  aria-hidden="true"
                >
                  {{
                    collaboration.user.display_name
                      ?.charAt(0)
                      .toUpperCase() || "?"
                  }}
                </div>

                <div class="list-editor-person-name">
                  <strong>
                    {{
                      collaboration.user.display_name
                      || "Utilisateur"
                    }}
                  </strong>

                  <small>
                    {{ roleLabel(collaboration.role) }}
                  </small>
                </div>

              </div>

              <div
                v-if="
                  collaboration.user.id !== auth.user?.id
                "
                class="list-editor-collaborator-actions"
              >

                <select
                  :value="collaboration.role"
                  :disabled="busy"
                  aria-label="Permissions du collaborateur"
                  @change="
                    changeCollaboratorRole(
                      collaboration,
                      $event,
                    )
                  "
                >
                  <option value="contributor">
                    Contributeur
                  </option>

                  <option value="administrator">
                    Administrateur
                  </option>
                </select>

                <button
                  type="button"
                  class="button button-ghost list-editor-icon-button list-editor-delete-button"
                  aria-label="Retirer le collaborateur"
                  :disabled="busy"
                  @click="removeCollaborator(collaboration)"
                >
                  <Trash2 aria-hidden="true" />
                </button>

              </div>

            </article>

          </div>

        </section>

      </template>

    </template>

  </div>
</template>


