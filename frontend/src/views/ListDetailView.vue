
<script setup lang="ts">
import {
  computed,
  ref,
  watch,
} from "vue"

import { useRoute } from "vue-router"

import { Play } from "lucide-vue-next"

import { api } from "@/api/http"

import ErrorNotice from "@/components/ErrorNotice.vue"
import LoadingState from "@/components/LoadingState.vue"
import UserLink from "@/components/UserLink.vue"

import { useAuthStore } from "@/stores/auth"

import type { QuestionList } from "@/types"

import { apiErrorMessage } from "@/utils/errors"


const route = useRoute()
const auth = useAuthStore()

const item = ref<QuestionList | null>(null)

const loading = ref(true)
const actionLoading = ref(false)

const error = ref("")
const actionError = ref("")

let requestVersion = 0


const listId = computed(() => {
  return String(route.params.id ?? "")
})

const canEdit = computed(() => {
  return [
    "owner",
    "administrator",
    "contributor",
  ].includes(
    item.value?.current_user_role ?? "",
  )
})

const authorName = computed(() => {
  return item.value?.owner?.display_name?.trim() || ""
})


async function load() {
  const id = listId.value

  if (!id) return

  const version = ++requestVersion

  loading.value = true
  error.value = ""
  actionError.value = ""
  item.value = null

  try {
    const response = await api.get<QuestionList>(
      `/lists/${encodeURIComponent(id)}/`,
    )

    if (version !== requestVersion) return

    item.value = response.data

  } catch (requestError) {
    if (version !== requestVersion) return

    error.value = apiErrorMessage(
      requestError,
      "Cette liste est introuvable ou privée.",
    )

  } finally {
    if (version === requestVersion) {
      loading.value = false
    }
  }
}


async function toggleSubscription() {
  if (
    !auth.isAuthenticated ||
    !item.value ||
    actionLoading.value
  ) {
    return
  }

  const currentItem = item.value

  actionLoading.value = true
  actionError.value = ""

  try {
    if (currentItem.is_subscribed) {
      await api.delete(
        `/lists/${currentItem.id}/subscribe/`,
      )

      currentItem.is_subscribed = false

      currentItem.subscriber_count = Math.max(
        0,
        currentItem.subscriber_count - 1,
      )

    } else {
      await api.post(
        `/lists/${currentItem.id}/subscribe/`,
      )

      currentItem.is_subscribed = true
      currentItem.subscriber_count++
    }

  } catch (requestError) {
    actionError.value = apiErrorMessage(
      requestError,
      "Impossible de modifier l'abonnement.",
    )

  } finally {
    actionLoading.value = false
  }
}


watch(
  listId,
  () => {
    if (route.name === "list-detail") {
      void load()
    }
  },
  {
    immediate: true,
  },
)
</script>

<template>
  <div class="container detail-page">

    <LoadingState v-if="loading" />

    <ErrorNotice
      v-else-if="error"
      :message="error"
    />

    <template v-else-if="item">

      <section class="detail-hero">

        <div class="detail-copy">

          <div
            v-if="
              item.visibility === 'private' ||
              authorName ||
              (!item.owner && !item.is_official)
            "
            class="card-topline"
          >

            <span
              v-if="item.visibility === 'private'"
              class="visibility-badge private"
            >
              Privée
            </span>

            <span v-if="item.owner && authorName">
              Créée par
              <UserLink :user="item.owner" />
            </span>

            <span v-else-if="!item.owner && !item.is_official">Compte supprimé</span>

          </div>

          <h1>
            {{ item.name }}
          </h1>

          <p v-if="item.description">
            {{ item.description }}
          </p>

          <div class="stats-row">

            <span>
              <strong>
                {{ item.question_count }}
              </strong>

              question{{
                item.question_count > 1
                  ? "s"
                  : ""
              }}
            </span>

          </div>

        </div>

        <div class="detail-actions">

          <RouterLink
            v-if="item.question_count > 0"
            class="button button-secondary"
            :to="{
              name: 'list-play',
              params: { id: item.id },
            }"
          >
            <Play
              :size="20"
              aria-hidden="true"
            />

            Jouer
          </RouterLink>

          <button
            v-else
            type="button"
            class="button button-secondary"
            disabled
          >
            Aucune question
          </button>

          <RouterLink
            v-if="canEdit"
            class="button button-ghost"
            :to="{
              name: 'list-edit',
              params: { id: item.id },
            }"
          >
            Modifier la liste
          </RouterLink>

          <button
            v-if="auth.isAuthenticated"
            type="button"
            class="button button-ghost"
            :disabled="actionLoading"
            @click="toggleSubscription"
          >
            {{
              item.is_subscribed
                ? "Ne plus suivre"
                : "Suivre cette liste"
            }}
          </button>

          <ErrorNotice
            v-if="actionError"
            :message="actionError"
          />

        </div>

      </section>

    </template>

  </div>
</template>

