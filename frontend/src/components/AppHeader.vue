
<script setup lang="ts">
import { computed, ref } from "vue"
import { useRoute, useRouter } from "vue-router"

import { useAuthStore } from "@/stores/auth"

import "../styles/components/navigation.css"

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const loggingOut = ref(false)

const accountRoute = computed(() =>
  auth.isAuthenticated ? "profile" : "login",
)

const isHomeActive = computed(() =>
  ["home", "list-detail"].includes(String(route.name)),
)

const isSearchActive = computed(() =>
  ["search", "user-profile"].includes(String(route.name)),
)

const isCreateActive = computed(() =>
  route.name === "list-create",
)

const isAccountActive = computed(() =>
  ["profile", "login", "register", "list-edit"].includes(
    String(route.name),
  ),
)

async function logout() {
  if (loggingOut.value) return

  loggingOut.value = true

  try {
    await auth.logout()
  } catch {
    // The auth store clears local credentials even if
    // the server-side token revocation fails.
    console.warn("Unable to revoke the remote session.")
  } finally {
    loggingOut.value = false
    await router.replace({ name: "home" })
  }
}
</script>

<template>
  <header class="party-header">
    <div class="container party-header-inner">

      <!-- Brand -->

      <RouterLink
        class="party-brand"
        :to="{ name: 'home' }"
      >
        <span class="party-brand-mark" aria-hidden="true">
          ?
        </span>

        <span class="party-brand-name">
          Jeux de soirée
        </span>
      </RouterLink>

      <!-- Navigation -->

      <nav
        class="party-navigation"
        aria-label="Navigation principale"
      >

        <!-- Home -->

        <RouterLink
          class="party-nav-link"
          :class="{ 'is-active': isHomeActive }"
          :to="{ name: 'home' }"
        >
          <svg
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <path
              d="M6.5 8h11a4 4 0 0 1 4 4l.5 4a2.5 2.5 0 0 1-4.3 2l-3.1-3.5H9.4L6.3 18A2.5 2.5 0 0 1 2 16l.5-4a4 4 0 0 1 4-4Z"
            />
            <path d="M6 12h4M8 10v4" />
            <path d="M16 12h.01M19 14h.01" />
          </svg>

          <span>Jouer</span>
        </RouterLink>

        <!-- Search -->

        <RouterLink
          class="party-nav-link"
          :class="{ 'is-active': isSearchActive }"
          :to="{ name: 'search' }"
        >
          <svg
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <circle cx="10.5" cy="10.5" r="6.5" />
            <path d="m16 16 5 5" />
          </svg>

          <span>Recherche</span>
        </RouterLink>

        <!-- Create -->

        <RouterLink
          v-if="auth.isAuthenticated"
          class="party-nav-link"
          :class="{ 'is-active': isCreateActive }"
          :to="{ name: 'list-create' }"
        >
          <svg
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <path d="M12 5v14M5 12h14" />
          </svg>

          <span>Créer</span>
        </RouterLink>

        <!-- Account -->

        <RouterLink
          class="party-nav-link"
          :class="{ 'is-active': isAccountActive }"
          :to="{ name: accountRoute }"
        >
          <svg
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <circle cx="12" cy="8" r="4" />
            <path
              d="M4.5 21a7.5 7.5 0 0 1 15 0"
            />
          </svg>

          <span>Mon espace</span>
        </RouterLink>

      </nav>

      <!-- Logout -->

      <button
        v-if="auth.isAuthenticated"
        type="button"
        class="party-logout"
        aria-label="Se déconnecter"
        :disabled="loggingOut"
        @click="logout"
      >
        <svg
          viewBox="0 0 24 24"
          aria-hidden="true"
        >
          <path
            d="M10 17l5-5-5-5M15 12H3M12 3h7a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-7"
          />
        </svg>

        <span>
          {{ loggingOut ? "Déconnexion…" : "Déconnexion" }}
        </span>
      </button>

    </div>
  </header>
</template>
