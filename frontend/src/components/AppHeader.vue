<script setup lang="ts">
import { computed } from "vue"
import { useRoute } from "vue-router"

import {
  Gamepad2,
  Search,
  User,
} from "lucide-vue-next"

import { useAuthStore } from "@/stores/auth"

import "../styles/components/navigation.css"

const auth = useAuthStore()
const route = useRoute()

// Use the protected profile route so the existing router guard
// retains the intended destination when authentication is required.
const accountRoute = computed(() => {
  // Do not discard an existing post-login redirect if the guest
  // is already viewing the connection or registration screen.
  if (!auth.isAuthenticated && route.name === "login") {
    return { name: "login", query: route.query }
  }

  if (!auth.isAuthenticated && route.name === "register") {
    return { name: "register", query: route.query }
  }

  return { name: "profile" }
})

const activeSection = computed(() => {
  switch (route.name) {
    case "home":
    case "list-detail":
      return "play"

    case "search":
    case "user-profile":
      return "search"

    case "profile":
    case "login":
    case "register":
    case "list-create":
    case "list-edit":
      return "account"

    default:
      return null
  }
})
</script>

<template>
  <header class="party-header">
    <div class="container party-header-inner">
      <RouterLink
        class="party-brand"
        :to="{ name: 'home' }"
      >
        <img
          class="dancefloor-brand-icon"
          src="/dancefloor.svg"
          alt=""
          width="34"
          height="34"
        />

        <span class="party-brand-name">
          Dancefloor
        </span>
      </RouterLink>

      <nav
        class="party-navigation"
        aria-label="Navigation principale"
      >
        <RouterLink
          class="party-nav-link"
          :class="{ 'is-active': activeSection === 'play' }"
          :aria-current="activeSection === 'play' ? 'location' : undefined"
          :to="{ name: 'home' }"
        >
          <span class="party-nav-icon" aria-hidden="true">
            <Gamepad2 />
          </span>

          <span class="party-nav-label">Jouer</span>
        </RouterLink>

        <RouterLink
          class="party-nav-link"
          :class="{ 'is-active': activeSection === 'search' }"
          :aria-current="activeSection === 'search' ? 'location' : undefined"
          :to="{ name: 'search' }"
        >
          <span class="party-nav-icon" aria-hidden="true">
            <Search />
          </span>

          <span class="party-nav-label">Recherche</span>
        </RouterLink>

        <RouterLink
          class="party-nav-link"
          :class="{ 'is-active': activeSection === 'account' }"
          :aria-current="activeSection === 'account' ? 'location' : undefined"
          :to="accountRoute"
        >
          <span class="party-nav-icon" aria-hidden="true">
            <User />
          </span>

          <span class="party-nav-label">Mon espace</span>
        </RouterLink>
      </nav>
    </div>
  </header>
</template>
