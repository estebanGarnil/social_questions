<script setup lang="ts">
import {
  computed,
  ref,
  watch,
} from "vue"

import {
  useRoute,
  useRouter,
} from "vue-router"

import {
  UserCheck,
  UserPlus,
} from "lucide-vue-next"

import { api } from "@/api/http"

import ErrorNotice from "@/components/ErrorNotice.vue"
import ListCard from "@/components/ListCard.vue"
import LoadingState from "@/components/LoadingState.vue"

import { useAuthStore } from "@/stores/auth"

import type {
  PaginatedResponse,
  QuestionList,
  UserProfile,
} from "@/types"

import {
  apiErrorMessage,
} from "@/utils/errors"

import "../styles/pages/final-pages.css"


const auth = useAuthStore()
const route = useRoute()
const router = useRouter()


const user = ref<UserProfile | null>(null)

const lists = ref<QuestionList[]>([])

const loading = ref(true)
const followLoading = ref(false)

const error = ref("")
const followError = ref("")

const retryIndex = ref(0)


const userId = computed(() => {
  return String(route.params.id ?? "")
})


const isOwnProfile = computed(() => {
  return Boolean(
    user.value &&
    auth.user?.id === user.value.id,
  )
})


// --------------------------------------------------
// Load public profile
// --------------------------------------------------

watch(
  [userId, retryIndex],
  async ([id], _, onCleanup) => {

    const controller = new AbortController()

    onCleanup(() => {
      controller.abort()
    })

    if (!id) return

    loading.value = true

    error.value = ""
    followError.value = ""

    user.value = null
    lists.value = []

    try {
      const userResponse = await api.get<UserProfile>(
        `/users/${encodeURIComponent(id)}/`,
        {
          signal: controller.signal,
        },
      )

      const items: QuestionList[] = []

      let page = 1

      while (true) {
        const response = await api.get<
          PaginatedResponse<QuestionList> |
          QuestionList[]
        >(
          `/users/${encodeURIComponent(id)}/lists/`,
          {
            params: {
              page,
            },

            signal: controller.signal,
          },
        )

        const data = response.data

        if (Array.isArray(data)) {
          items.push(...data)
          break
        }

        items.push(...data.results)

        if (!data.next) {
          break
        }

        page++
      }

      if (!controller.signal.aborted) {
        user.value = userResponse.data

        lists.value = Array.from(
          new Map(
            items.map((item) => [
              item.id,
              item,
            ]),
          ).values(),
        )
      }

    } catch (requestError) {
      if (!controller.signal.aborted) {
        error.value = apiErrorMessage(
          requestError,
          "Impossible de charger ce profil.",
        )
      }

    } finally {
      if (!controller.signal.aborted) {
        loading.value = false
      }
    }
  },
  {
    immediate: true,
  },
)


// --------------------------------------------------
// Follow user
// --------------------------------------------------

async function toggleFollow() {
  if (
    !user.value ||
    followLoading.value ||
    isOwnProfile.value
  ) {
    return
  }

  if (!auth.isAuthenticated) {
    await router.push({
      name: "login",
      query: {
        redirect: route.fullPath,
      },
    })

    return
  }

  const currentUser = user.value
  const wasFollowing = currentUser.is_following

  followLoading.value = true
  followError.value = ""

  try {
    const response = wasFollowing

      ? await api.delete<UserProfile>(
          `/users/${currentUser.id}/follow/`,
        )

      : await api.post<UserProfile>(
          `/users/${currentUser.id}/follow/`,
        )


    if (user.value?.id === currentUser.id) {
      user.value = response.data
    }


    if (auth.user) {
      auth.user.following_count = Math.max(
        0,
        auth.user.following_count +
          (
            response.data.is_following
              ? wasFollowing ? 0 : 1
              : wasFollowing ? -1 : 0
          ),
      )
    }

  } catch (requestError) {
    if (user.value?.id === currentUser.id) {
      followError.value = apiErrorMessage(
        requestError,
        "Impossible de modifier l’abonnement.",
      )
    }

  } finally {
    followLoading.value = false
  }
}
</script>


<template>
  <div class="container df-page">

    <LoadingState v-if="loading" />


    <div
      v-else-if="error"
      class="df-feedback"
    >

      <ErrorNotice :message="error" />

      <button
        type="button"
        class="button button-ghost"
        @click="retryIndex++"
      >
        Réessayer
      </button>

    </div>


    <template v-else-if="user">

      <!-- Identity -->

      <header class="df-public-header">

        <div class="df-public-identity">

          <div
            class="df-public-avatar"
            aria-hidden="true"
          >
            {{
              user.display_name
                .charAt(0)
                .toUpperCase() || "?"
            }}
          </div>


          <div>

            <h1>
              {{ user.display_name }}
            </h1>

            <p>
              {{ lists.length }}

              liste{{
                lists.length !== 1 ? "s" : ""
              }}

              publique{{
                lists.length !== 1 ? "s" : ""
              }}
            </p>

          </div>

        </div>


        <RouterLink
          v-if="isOwnProfile"
          class="button button-primary"
          :to="{ name: 'profile' }"
        >
          Mon espace
        </RouterLink>


        <button
          v-else
          type="button"
          class="button"
          :class="
            user.is_following
              ? 'button-ghost'
              : 'button-secondary'
          "
          :disabled="followLoading"
          @click="toggleFollow"
        >

          <UserCheck
            v-if="user.is_following"
            :size="20"
            aria-hidden="true"
          />

          <UserPlus
            v-else
            :size="20"
            aria-hidden="true"
          />

          {{
            user.is_following
              ? "Ne plus suivre"
              : "Suivre"
          }}

        </button>

      </header>


      <ErrorNotice
        v-if="followError"
        :message="followError"
      />


      <!-- Public lists -->

      <section class="df-public-lists">

        <h2>Ses listes</h2>

        <div
          v-if="lists.length"
          class="df-results-grid"
        >

          <ListCard
            v-for="item in lists"
            :key="item.id"
            :item="item"
          />

        </div>


        <div
          v-else
          class="df-empty"
        >

          <p>
            Aucune liste publique pour le moment.
          </p>

        </div>

      </section>

    </template>

  </div>
</template>