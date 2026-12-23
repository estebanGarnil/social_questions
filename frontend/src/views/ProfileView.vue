<script setup lang="ts">
import {
  computed,
  reactive,
  ref,
  watch,
} from "vue"

import { useRouter } from "vue-router"

import {
  Globe,
  Heart,
  Layers,
  Lock,
  LogOut,
  Pencil,
  Play,
  Plus,
  Settings,
  Users,
} from "lucide-vue-next"

import { api } from "@/api/http"

import ErrorNotice from "@/components/ErrorNotice.vue"
import AccountPrivacyPanel from "@/components/AccountPrivacyPanel.vue"
import LoadingState from "@/components/LoadingState.vue"

import { useAuthStore } from "@/stores/auth"

import type {
  PaginatedResponse,
  QuestionList,
  UserProfile,
} from "@/types"

import { apiErrorMessage } from "@/utils/errors"

import "../styles/pages/profile.css"


const auth = useAuthStore()
const router = useRouter()


// --------------------------------------------------
// Navigation
// --------------------------------------------------

type ListScope =
  | "owned"
  | "collaborating"
  | "subscribed"

type ProfileTab = ListScope | "account"

const activeTab = ref<ProfileTab>("owned")

const tabs = [
  {
    id: "owned",
    label: "Mes listes",
    icon: Layers,
  },
  {
    id: "collaborating",
    label: "Collaborations",
    icon: Users,
  },
  {
    id: "subscribed",
    label: "Favoris",
    icon: Heart,
  },
  {
    id: "account",
    label: "Mon compte",
    icon: Settings,
  },
] as const


// --------------------------------------------------
// List states
// --------------------------------------------------

interface ListState {
  items: QuestionList[]
  loading: boolean
  loaded: boolean
  error: string
}

function createListState(): ListState {
  return {
    items: [],
    loading: false,
    loaded: false,
    error: "",
  }
}

const listStates = reactive<
  Record<ListScope, ListState>
>({
  owned: createListState(),
  collaborating: createListState(),
  subscribed: createListState(),
})

const currentState = computed(() => {
  if (activeTab.value === "account") {
    return null
  }

  return listStates[activeTab.value]
})

const emptyMessages: Record<ListScope, string> = {
  owned: "Tu n’as pas encore créé de liste.",
  collaborating: "Tu ne participes à aucune liste pour le moment.",
  subscribed: "Tu n’as pas encore de liste favorite.",
}

const emptyMessage = computed(() => {
  if (activeTab.value === "account") {
    return ""
  }

  return emptyMessages[activeTab.value]
})


// --------------------------------------------------
// Account state
// --------------------------------------------------

const displayName = ref(
  auth.user?.display_name ?? "",
)

const savingAccount = ref(false)
const loggingOut = ref(false)

const accountError = ref("")
const accountSuccess = ref("")

const initial = computed(() => {
  return (
    auth.user?.display_name
      ?.trim()
      .charAt(0)
      .toUpperCase() || "?"
  )
})

const accountChanged = computed(() => {
  return (
    displayName.value.trim() !==
    (auth.user?.display_name ?? "")
  )
})


// --------------------------------------------------
// Following state
// --------------------------------------------------

const following = ref<UserProfile[]>([])

const followingLoading = ref(false)
const followingLoaded = ref(false)
const followingError = ref("")

const unfollowingId = ref<string | null>(null)


// --------------------------------------------------
// Favorites state
// --------------------------------------------------

const removingFavoriteId = ref<string | null>(
  null,
)


// --------------------------------------------------
// Fetch lists
// --------------------------------------------------

async function fetchLists(scope: ListScope) {
  const state = listStates[scope]

  if (state.loading) return

  const userId = auth.user?.id

  if (!userId) return

  state.loading = true
  state.error = ""

  try {
    const items: QuestionList[] = []

    let page = 1

    while (true) {
      const response = await api.get<
        PaginatedResponse<QuestionList> |
        QuestionList[]
      >(
        "/lists/",
        {
          params: {
            scope,
            page,
          },
        },
      )

      if (auth.user?.id !== userId) {
        return
      }

      const data = response.data

      // Support non-paginated responses as well.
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

    // Avoid duplicates if a list appears twice.
    const uniqueItems = Array.from(
      new Map(
        items.map((item) => [
          item.id,
          item,
        ]),
      ).values(),
    )

    // Keep only items matching the selected scope.
    state.items = uniqueItems.filter((item) => {
      if (scope === "owned") {
        return item.current_user_role === "owner"
      }

      if (scope === "collaborating") {
        return [
          "administrator",
          "contributor",
        ].includes(
          item.current_user_role ?? "",
        )
      }

      return item.is_subscribed
    })

    state.loaded = true

  } catch (requestError) {
    state.error = apiErrorMessage(
      requestError,
      "Impossible de charger les listes.",
    )

  } finally {
    state.loading = false
  }
}


function retryLists() {
  if (activeTab.value !== "account") {
    void fetchLists(activeTab.value)
  }
}


// --------------------------------------------------
// List helpers
// --------------------------------------------------

function canEdit(item: QuestionList) {
  return [
    "owner",
    "administrator",
    "contributor",
  ].includes(
    item.current_user_role ?? "",
  )
}


function roleLabel(item: QuestionList) {
  switch (item.current_user_role) {
    case "owner":
      return "Propriétaire"

    case "administrator":
      return "Administrateur"

    case "contributor":
      return "Contributeur"

    default:
      return ""
  }
}


// --------------------------------------------------
// Remove favorite
// --------------------------------------------------

async function removeFavorite(
  item: QuestionList,
) {
  if (removingFavoriteId.value) return

  removingFavoriteId.value = item.id

  const state = listStates.subscribed

  state.error = ""

  try {
    await api.delete(
      `/lists/${item.id}/subscribe/`,
    )

    state.items = state.items.filter(
      (list) => list.id !== item.id,
    )

    // Keep cached lists consistent.
    for (const scope of [
      "owned",
      "collaborating",
    ] as const) {
      const cachedItem = listStates[
        scope
      ].items.find(
        (list) => list.id === item.id,
      )

      if (cachedItem) {
        cachedItem.is_subscribed = false

        cachedItem.subscriber_count = Math.max(
          0,
          cachedItem.subscriber_count - 1,
        )
      }
    }

  } catch (requestError) {
    state.error = apiErrorMessage(
      requestError,
      "Impossible de retirer cette liste des favoris.",
    )

  } finally {
    removingFavoriteId.value = null
  }
}


// --------------------------------------------------
// Update account
// --------------------------------------------------

async function saveAccount() {
  if (
    savingAccount.value ||
    !accountChanged.value
  ) {
    return
  }

  const name = displayName.value.trim()

  accountError.value = ""
  accountSuccess.value = ""

  if (!name) {
    accountError.value =
      "Ton nom ne peut pas être vide."

    return
  }

  if (name.length > 150) {
    accountError.value =
      "Ton nom ne peut pas dépasser 150 caractères."

    return
  }

  savingAccount.value = true

  try {
    const response = await api.patch<UserProfile>(
      "/auth/me/",
      {
        display_name: name,
      },
    )

    auth.user = response.data

    displayName.value =
      response.data.display_name

    accountSuccess.value =
      "Tes modifications ont été enregistrées."

  } catch (requestError) {
    accountError.value = apiErrorMessage(
      requestError,
      "Impossible de modifier ton compte.",
    )

  } finally {
    savingAccount.value = false
  }
}


// --------------------------------------------------
// Followed users
// --------------------------------------------------

async function loadFollowing() {
  if (followingLoading.value) return

  const userId = auth.user?.id

  if (!userId) return

  followingLoading.value = true
  followingError.value = ""

  try {
    const response = await api.get<UserProfile[]>(
      "/users/following/",
    )

    if (auth.user?.id !== userId) {
      return
    }

    following.value = response.data
    followingLoaded.value = true

  } catch (requestError) {
    followingError.value = apiErrorMessage(
      requestError,
      "Impossible de charger les personnes suivies.",
    )

  } finally {
    followingLoading.value = false
  }
}


function onFollowingToggle(event: Event) {
  const details = event.currentTarget as
    HTMLDetailsElement

  if (
    details.open &&
    !followingLoaded.value
  ) {
    void loadFollowing()
  }
}


async function unfollow(user: UserProfile) {
  if (unfollowingId.value) return

  unfollowingId.value = user.id
  followingError.value = ""

  try {
    await api.delete(
      `/users/${user.id}/follow/`,
    )

    following.value = following.value.filter(
      (item) => item.id !== user.id,
    )

    if (auth.user) {
      auth.user.following_count = Math.max(
        0,
        auth.user.following_count - 1,
      )
    }

  } catch (requestError) {
    followingError.value = apiErrorMessage(
      requestError,
      "Impossible de ne plus suivre cette personne.",
    )

  } finally {
    unfollowingId.value = null
  }
}


// --------------------------------------------------
// Logout
// --------------------------------------------------

async function logout() {
  if (loggingOut.value) return

  loggingOut.value = true

  try {
    await auth.logout()

  } catch {
    // The auth store clears local credentials
    // even if remote token revocation fails.
    console.warn(
      "Unable to revoke the remote session.",
    )

  } finally {
    loggingOut.value = false

    await router.replace({
      name: "home",
    })
  }
}


// --------------------------------------------------
// Load tabs on demand
// --------------------------------------------------

watch(
  activeTab,
  (tab) => {
    if (tab === "account") {
      return
    }

    if (!listStates[tab].loaded) {
      void fetchLists(tab)
    }
  },
  {
    immediate: true,
  },
)
</script>


<template>
  <div class="container account-space">

    <!-- Header -->

    <header class="account-space-header">

      <div class="account-space-identity">

        <div
          class="account-space-avatar"
          aria-hidden="true"
        >
          {{ initial }}
        </div>

        <div class="account-space-heading">

          <h1>Mon espace</h1>

          <p>
            {{ auth.user?.display_name }}
          </p>

        </div>

      </div>

      <RouterLink
        class="button button-secondary account-space-create"
        :to="{ name: 'list-create' }"
      >
        <Plus
          :size="22"
          aria-hidden="true"
        />

        Créer une liste
      </RouterLink>

    </header>


    <!-- Navigation -->

    <nav
      class="account-space-tabs"
      aria-label="Rubriques de mon espace"
    >

      <button
        v-for="tab in tabs"
        :key="tab.id"
        type="button"
        class="account-space-tab"
        :class="{
          'is-active': activeTab === tab.id,
        }"
        :aria-pressed="activeTab === tab.id"
        @click="activeTab = tab.id"
      >
        <component
          :is="tab.icon"
          :size="20"
          aria-hidden="true"
        />

        <span>{{ tab.label }}</span>
      </button>

    </nav>


    <!-- Lists -->

    <section
      v-if="currentState"
      class="account-space-content"
      :aria-label="
        tabs.find(
          (tab) => tab.id === activeTab,
        )?.label
      "
    >

      <LoadingState
        v-if="
          currentState.loading &&
          !currentState.loaded
        "
      />

      <template v-else>

        <div
          v-if="currentState.error"
          class="account-space-feedback"
        >
          <ErrorNotice
            :message="currentState.error"
          />

          <button
            type="button"
            class="button button-ghost button-small"
            @click="retryLists"
          >
            Réessayer
          </button>
        </div>


        <!-- List cards -->

        <div
          v-if="currentState.items.length"
          class="account-space-grid"
        >

          <article
            v-for="item in currentState.items"
            :key="item.id"
            class="account-list-card"
          >

            <!-- Visibility and role -->

            <div class="account-list-meta">

              <span
                class="account-list-visibility"
                :class="`is-${item.visibility}`"
              >
                <Globe
                  v-if="item.visibility === 'public'"
                  :size="14"
                  aria-hidden="true"
                />

                <Lock
                  v-else
                  :size="14"
                  aria-hidden="true"
                />

                {{
                  item.visibility === "public"
                    ? "Publique"
                    : "Privée"
                }}
              </span>

              <span
                v-if="activeTab === 'collaborating'"
                class="account-list-role"
              >
                {{ roleLabel(item) }}
              </span>

              <button
                v-if="activeTab === 'subscribed'"
                type="button"
                class="account-list-favorite"
                :disabled="removingFavoriteId !== null"
                :aria-label="`Retirer ${item.name} des favoris`"
                title="Retirer des favoris"
                @click="removeFavorite(item)"
              >
                <Heart
                  :size="20"
                  fill="currentColor"
                  aria-hidden="true"
                />
              </button>

            </div>


            <!-- List information -->

            <div class="account-list-information">

              <RouterLink
                :to="{
                  name: 'list-detail',
                  params: { id: item.id },
                }"
                class="account-list-title"
              >
                <h2>{{ item.name }}</h2>
              </RouterLink>

              <p
                v-if="item.description"
                class="account-list-description"
              >
                {{ item.description }}
              </p>

            </div>


            <div class="account-list-details">

              <span>
                <strong>
                  {{ item.question_count }}
                </strong>

                question{{
                  item.question_count !== 1
                    ? "s"
                    : ""
                }}
              </span>

              <RouterLink
                v-if="
                  activeTab !== 'owned' &&
                  item.owner?.display_name
                "
                class="account-list-author"
                :to="{
                  name: 'user-profile',
                  params: {
                    id: item.owner.id,
                  },
                }"
              >
                {{ item.owner.display_name }}
              </RouterLink>

            </div>


            <!-- Actions -->

            <div class="account-list-actions">

              <RouterLink
                v-if="canEdit(item)"
                class="button button-primary"
                :to="{
                  name: 'list-edit',
                  params: { id: item.id },
                }"
              >
                <Pencil
                  :size="17"
                  aria-hidden="true"
                />

                Modifier
              </RouterLink>

              <RouterLink
                v-else
                class="button button-ghost"
                :to="{
                  name: 'list-detail',
                  params: { id: item.id },
                }"
              >
                Voir la liste
              </RouterLink>

              <RouterLink
                v-if="item.question_count > 0"
                class="button button-secondary"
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

              <button
                v-else
                type="button"
                class="button button-secondary"
                disabled
              >
                <Play
                  :size="18"
                  aria-hidden="true"
                />

                Jouer
              </button>

            </div>

          </article>

        </div>


        <!-- Empty state -->

        <div
          v-else-if="
            !currentState.error &&
            currentState.loaded
          "
          class="account-space-empty"
        >

          <div
            class="account-space-empty-icon"
            :class="`is-${activeTab}`"
          >

            <Layers
              v-if="activeTab === 'owned'"
              :size="34"
              aria-hidden="true"
            />

            <Users
              v-else-if="activeTab === 'collaborating'"
              :size="34"
              aria-hidden="true"
            />

            <Heart
              v-else
              :size="34"
              aria-hidden="true"
            />

          </div>

          <p>{{ emptyMessage }}</p>

          <RouterLink
            v-if="activeTab === 'owned'"
            class="button button-secondary"
            :to="{ name: 'list-create' }"
          >
            <Plus
              :size="20"
              aria-hidden="true"
            />

            Créer ma première liste
          </RouterLink>

          <RouterLink
            v-else-if="activeTab === 'subscribed'"
            class="button button-primary"
            :to="{ name: 'search' }"
          >
            Découvrir des listes
          </RouterLink>

        </div>

      </template>

    </section>


    <!-- Account -->

    <section
      v-else-if="activeTab === 'account'"
      class="account-space-settings"
      aria-label="Paramètres du compte"
    >

      <div class="account-settings-panel">

        <h2>Informations personnelles</h2>

        <form
          class="account-settings-form"
          @submit.prevent="saveAccount"
        >

          <div class="account-settings-field">

            <label for="account-display-name">
              Nom affiché
            </label>

            <input
              id="account-display-name"
              v-model="displayName"
              type="text"
              autocomplete="nickname"
              maxlength="150"
              required
              :disabled="savingAccount"
            />

          </div>

          <div class="account-settings-field">

            <label for="account-email">
              Adresse e-mail
            </label>

            <input
              id="account-email"
              type="email"
              :value="auth.user?.email ?? ''"
              autocomplete="email"
              readonly
            />

          </div>

          <ErrorNotice
            v-if="accountError"
            :message="accountError"
          />

          <p
            v-if="accountSuccess"
            class="account-settings-success"
            role="status"
          >
            {{ accountSuccess }}
          </p>

          <button
            type="submit"
            class="button button-primary"
            :disabled="
              savingAccount ||
              !accountChanged ||
              !displayName.trim()
            "
          >
            {{
              savingAccount
                ? "Enregistrement…"
                : "Enregistrer"
            }}
          </button>

        </form>

      </div>


      <!-- Secondary social functionality -->

      <details
        class="account-settings-panel account-following"
        @toggle="onFollowingToggle"
      >

        <summary>

          <Users
            :size="20"
            aria-hidden="true"
          />

          <span>
            Personnes suivies
          </span>

        </summary>

        <div class="account-following-content">

          <LoadingState
            v-if="followingLoading"
          />

          <template v-else>

            <div
              v-if="followingError"
              class="account-space-feedback"
            >
              <ErrorNotice
                :message="followingError"
              />

              <button
                type="button"
                class="button button-ghost button-small"
                @click="loadFollowing"
              >
                Réessayer
              </button>
            </div>

            <div
              v-for="user in following"
              :key="user.id"
              class="account-following-person"
            >

              <RouterLink
                class="account-following-link"
                :to="{
                  name: 'user-profile',
                  params: { id: user.id },
                }"
              >

                <span
                  class="account-following-avatar"
                  aria-hidden="true"
                >
                  {{
                    user.display_name
                      .charAt(0)
                      .toUpperCase()
                  }}
                </span>

                <strong>
                  {{ user.display_name }}
                </strong>

              </RouterLink>

              <button
                type="button"
                class="button button-ghost button-small"
                :disabled="unfollowingId !== null"
                @click="unfollow(user)"
              >
                Ne plus suivre
              </button>

            </div>

            <p
              v-if="
                followingLoaded &&
                !following.length &&
                !followingError
              "
              class="account-following-empty"
            >
              Tu ne suis encore personne.
            </p>

            <RouterLink
              class="account-following-search"
              :to="{ name: 'search' }"
            >
              Trouver un utilisateur
            </RouterLink>

          </template>

        </div>

      </details>


      <AccountPrivacyPanel />

      <!-- Session -->

      <button
        type="button"
        class="button button-danger account-space-logout"
        :disabled="loggingOut"
        @click="logout"
      >

        <LogOut
          :size="20"
          aria-hidden="true"
        />

        {{
          loggingOut
            ? "Déconnexion…"
            : "Se déconnecter"
        }}

      </button>

    </section>

  </div>
</template>
