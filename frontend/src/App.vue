
<script setup lang="ts">
import { computed } from "vue"
import { useRoute } from "vue-router"

import AppHeader from "@/components/AppHeader.vue"
import LegalFooter from "@/components/LegalFooter.vue"

const route = useRoute()

const isPlaying = computed(() =>
  route.name === "list-play",
)
</script>

<template>
  <div
    class="app-shell"
    :class="{ 'is-playing': isPlaying }"
  >
    <AppHeader v-if="!isPlaying" />

    <main class="main-content">
      <RouterView />
      <LegalFooter v-if="!isPlaying" />
    </main>
  </div>
</template>

