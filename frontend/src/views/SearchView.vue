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
  ChevronRight,
  Layers,
  Search,
  Users,
  X,
} from "lucide-vue-next"

import { api } from "@/api/http"

import ErrorNotice from "@/components/ErrorNotice.vue"
import ListCard from "@/components/ListCard.vue"
import LoadingState from "@/components/LoadingState.vue"

import type {
  GlobalSearchResults,
} from "@/types"

import { apiErrorMessage } from "@/utils/errors"

import "../styles/pages/final-pages.css"


const route = useRoute()
const router = useRouter()


type SearchTab = "lists" | "users"

const activeTab = ref<SearchTab>("lists")

const results = ref<GlobalSearchResults | null>(
  null,
)

const loading = ref(false)
const error = ref("")

const retryIndex = ref(0)


const query = computed(() => {
  return typeof route.query.q === "string"
    ? route.query.q.trim()
    : ""
})

const searchInput = ref(query.value)


async function submitSearch() {
  const value = searchInput.value.trim()

  await router.push({
    name: "search",
    query: value
      ? { q: value }
      : {},
  })
}


async function clearSearch() {
  searchInput.value = ""

  await router.replace({
    name: "search",
  })
}


watch(
  query,
  (value) => {
    searchInput.value = value
  },
)


watch(
  [query, retryIndex],
  async ([value], _, onCleanup) => {

    const controller = new AbortController()

    onCleanup(() => {
      controller.abort()
    })

    results.value = null
    error.value = ""

    if (value.length < 2) {
      loading.value = false
      return
    }

    loading.value = true

    try {
      const response = await api.get<GlobalSearchResults>(
        "/discovery/search/",
        {
          params: {
            q: value,
          },

          signal: controller.signal,
        },
      )

      if (!controller.signal.aborted) {
        results.value = response.data
      }

    } catch (requestError) {
      if (!controller.signal.aborted) {
        error.value = apiErrorMessage(
          requestError,
          "Impossible de charger les résultats.",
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
</script>


<template>
  <div class="container df-page">

    <h1 class="df-page-title">
      Rechercher
    </h1>


    <!-- Search -->

    <form
      class="df-search-form"
      role="search"
      @submit.prevent="submitSearch"
    >

      <Search
        class="df-search-icon"
        :size="22"
        aria-hidden="true"
      />


      <input
        v-model="searchInput"
        type="search"
        placeholder="Une liste, un thème, un joueur…"
        aria-label="Rechercher une liste ou un utilisateur"
      />


      <button
        v-if="searchInput"
        type="button"
        class="df-search-clear"
        aria-label="Effacer la recherche"
        @click="clearSearch"
      >
        <X :size="20" />
      </button>


      <button
        type="submit"
        class="button button-primary df-search-submit"
        aria-label="Rechercher"
      >

        <Search
          :size="20"
          aria-hidden="true"
        />

        <span>Rechercher</span>

      </button>

    </form>


    <!-- Tabs -->

    <nav
      class="df-search-tabs"
      aria-label="Type de résultats"
    >

      <button
        type="button"
        class="df-tab"
        :class="{
          'is-active': activeTab === 'lists',
        }"
        :aria-pressed="activeTab === 'lists'"
        @click="activeTab = 'lists'"
      >

        <Layers
          :size="20"
          aria-hidden="true"
        />

        Listes

        <span v-if="results">
          ({{ results.lists.length }})
        </span>

      </button>


      <button
        type="button"
        class="df-tab"
        :class="{
          'is-active': activeTab === 'users',
        }"
        :aria-pressed="activeTab === 'users'"
        @click="activeTab = 'users'"
      >

        <Users
          :size="20"
          aria-hidden="true"
        />

        Utilisateurs

        <span v-if="results">
          ({{ results.users.length }})
        </span>

      </button>

    </nav>


    <!-- Loading -->

    <LoadingState v-if="loading" />


    <!-- Error -->

    <div
      v-else-if="error"
      class="df-feedback"
    >

      <ErrorNotice :message="error" />

      <button
        class="button button-ghost"
        type="button"
        @click="retryIndex++"
      >
        Réessayer
      </button>

    </div>


    <!-- Results -->

    <template v-else-if="results">

      <!-- Lists -->

      <section
        v-if="activeTab === 'lists'"
        aria-label="Listes trouvées"
      >

        <div
          v-if="results.lists.length"
          class="df-results-grid"
        >

          <ListCard
            v-for="item in results.lists"
            :key="item.id"
            :item="item"
          />

        </div>


        <div
          v-else
          class="df-empty"
        >

          <Layers
            :size="30"
            aria-hidden="true"
          />

          <p>
            Aucune liste trouvée pour
            « {{ results.query }} ».
          </p>

        </div>

      </section>


      <!-- Users -->

      <section
        v-else
        aria-label="Utilisateurs trouvés"
      >

        <div
          v-if="results.users.length"
          class="df-results-grid"
        >

          <RouterLink
            v-for="user in results.users"
            :key="user.id"
            class="df-user-card"
            :to="{
              name: 'user-profile',
              params: { id: user.id },
            }"
          >

            <div class="df-user-avatar">

              {{
                user.display_name
                  .charAt(0)
                  .toUpperCase() || "?"
              }}

            </div>


            <div class="df-user-identity">

              <h3>
                {{ user.display_name }}
              </h3>

            </div>


            <ChevronRight
              :size="22"
              aria-hidden="true"
            />

          </RouterLink>

        </div>


        <div
          v-else
          class="df-empty"
        >

          <Users
            :size="30"
            aria-hidden="true"
          />

          <p>
            Aucun utilisateur trouvé pour
            « {{ results.query }} ».
          </p>

        </div>

      </section>

    </template>


    <!-- Short query -->

    <p
      v-else-if="query.length === 1"
      class="df-search-hint"
    >
      Saisis au moins deux caractères.
    </p>

  </div>
</template>