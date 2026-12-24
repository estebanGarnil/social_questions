<script setup lang="ts">
import { computed } from "vue"
import { useRoute } from "vue-router"

import AppHeader from "@/components/AppHeader.vue"
import LegalFooter from "@/components/LegalFooter.vue"

import { useScreenWakeLock } from "@/composables/useScreenWakeLock"

const route = useRoute()

const isPlaying = computed(() =>
  route.name === "list-play",
)

useScreenWakeLock(isPlaying)
</script>

<template>
  <div
    class="app-shell"
    :class="{ 'is-playing': isPlaying }"
  >
    <AppHeader v-if="!isPlaying" />

    <main class="main-content">
      <RouterView />
    </main>

    <LegalFooter v-if="!isPlaying" />
  </div>
</template>

<style scoped>
.app-shell:not(.is-playing) {
  display: flex;
  flex-direction: column;

  min-height: 100vh;
  min-height: 100dvh;
}

.app-shell:not(.is-playing) > .main-content {
  flex: 1 0 auto;

  min-width: 0;
  min-height: 0;

  padding-bottom: 0;
}

@media (max-width: 899px) {
  .app-shell:not(.is-playing) {
    padding-bottom: calc(
      var(--party-navigation-height) +
      env(safe-area-inset-bottom, 0px)
    );
  }
}
</style>