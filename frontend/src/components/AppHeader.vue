<script setup lang="ts">
import { computed, ref } from "vue"

import {
  useRoute,
  useRouter,
} from "vue-router"

import {
  Gamepad2,
  LogOut,
  Plus,
  Search,
  User,
} from "lucide-vue-next"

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
  ["home", "list-detail"].includes(
    String(route.name),
  ),
)


const isSearchActive = computed(() =>
  ["search", "user-profile"].includes(
    String(route.name),
  ),
)


const isCreateActive = computed(() =>
  route.name === "list-create",
)


const isAccountActive = computed(() =>
  [
    "profile",
    "login",
    "register",
    "list-edit",
  ].includes(
    String(route.name),
  ),
)


async function logout() {
  if (loggingOut.value) return

  loggingOut.value = true

  try {
    await auth.logout()

  } catch {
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
</script>


<template>
  <header class="party-header">

    <div class="container party-header-inner">

      <!-- Brand -->

      <RouterLink
        class="party-brand"
        :to="{ name: 'home' }"
      >

        <img
          class="dancefloor-brand-icon"
          src="/dancefloor.svg"
          alt=""
          width="42"
          height="42"
        />

        <span class="party-brand-name">
          Dancefloor
        </span>

      </RouterLink>


      <!-- Navigation -->

      <nav
        class="party-navigation"
        aria-label="Navigation principale"
      >

        <RouterLink
          class="party-nav-link"
          :class="{
            'is-active': isHomeActive,
          }"
          :to="{ name: 'home' }"
        >

          <Gamepad2 aria-hidden="true" />

          <span>Jouer</span>

        </RouterLink>


        <RouterLink
          class="party-nav-link"
          :class="{
            'is-active': isSearchActive,
          }"
          :to="{ name: 'search' }"
        >

          <Search aria-hidden="true" />

          <span>Recherche</span>

        </RouterLink>


        <RouterLink
          v-if="auth.isAuthenticated"
          class="party-nav-link"
          :class="{
            'is-active': isCreateActive,
          }"
          :to="{ name: 'list-create' }"
        >

          <Plus aria-hidden="true" />

          <span>Créer</span>

        </RouterLink>


        <RouterLink
          class="party-nav-link"
          :class="{
            'is-active': isAccountActive,
          }"
          :to="{ name: accountRoute }"
        >

          <User aria-hidden="true" />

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

        <LogOut aria-hidden="true" />

        <span>
          {{
            loggingOut
              ? "Déconnexion…"
              : "Déconnexion"
          }}
        </span>

      </button>

    </div>

  </header>
</template>


<style scoped>
.dancefloor-brand-icon {
  display: block;

  flex-shrink: 0;

  width: 42px;
  height: 42px;

  transition: transform 100ms ease;
}

.party-brand-name {
  font-size: 1.45rem;
}

.party-brand:active .dancefloor-brand-icon {
  transform: translateY(2px);
}

@media (min-width: 900px) {
  .dancefloor-brand-icon {
    width: 46px;
    height: 46px;
  }

  .party-brand-name {
    font-size: 1.65rem;
  }
}
</style>