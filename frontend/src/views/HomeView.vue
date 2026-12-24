
<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from "vue"
import { Plus } from "lucide-vue-next"

import { api } from "@/api/http"

import CatalogListCard from "@/components/CatalogListCard.vue"
import ErrorNotice from "@/components/ErrorNotice.vue"
import LoadingState from "@/components/LoadingState.vue"
import PwaPanel from "@/components/PwaPanel.vue"
import { isNetworkFailure, loadOfflineCatalog, refreshOfflinePack } from "@/pwa/offline"

import type { Catalog } from "@/types/catalog"

import { apiErrorMessage } from "@/utils/errors"

import "../styles/pages/home.css"

const catalog = ref<Catalog | null>(null)

const loading = ref(true)
const error = ref("")
const offline = ref(false)

let currentLoad = 0

async function loadCatalog() {
  const version = ++currentLoad
  loading.value = true
  error.value = ""
  offline.value = false

  try {
    let result: Catalog | null = null
    if (navigator.onLine) {
      try {
        const response = await api.get<Catalog>("/discovery/catalog/", { timeout: 5_000 })
        result = response.data
      } catch (requestError) {
        if (!isNetworkFailure(requestError)) throw requestError
      }
    }

    if (version !== currentLoad) return

    if (result) {
      catalog.value = result
      // Refresh atomically without blocking the ordinary home screen.
      void refreshOfflinePack()
    } else {
      const downloaded = await loadOfflineCatalog()
      if (version !== currentLoad) return
      offline.value = true
      catalog.value = downloaded
      if (!downloaded) error.value = "Connecte-toi à Internet une première fois pour télécharger les jeux."
    }
  } catch (requestError) {
    if (version !== currentLoad) return
    error.value = apiErrorMessage(requestError, "Impossible de charger les listes pour le moment.")
  } finally {
    if (version === currentLoad) loading.value = false
  }
}

function handleOnline() { void loadCatalog() }
function handleOffline() { void loadCatalog() }

onMounted(() => {
  void loadCatalog()
  window.addEventListener("online", handleOnline)
  window.addEventListener("offline", handleOffline)
})
onBeforeUnmount(() => {
  currentLoad++
  window.removeEventListener("online", handleOnline)
  window.removeEventListener("offline", handleOffline)
})
</script>

<template>
  <div class="container catalog-home">

    <h1 class="catalog-home-title">
      On joue à quoi ?
    </h1>

    <p v-if="offline && !loading && catalog" class="catalog-offline-notice" role="status">
      Hors connexion · Jeux téléchargés
    </p>

    <!-- Loading -->

    <LoadingState v-if="loading" />

    <!-- Error -->

    <div
      v-else-if="error"
      class="catalog-error"
    >
      <ErrorNotice :message="error" />

      <button
        type="button"
        class="button button-primary"
        @click="loadCatalog"
      >
        Réessayer
      </button>
    </div>

    <!-- Catalog -->

    <div
      v-else-if="catalog"
      class="catalog-sections"
    >

      <!-- Official lists -->

      <section
        v-if="catalog.official_lists.length"
        class="catalog-section"
        aria-labelledby="official-lists-heading"
      >

        <h2
          id="official-lists-heading"
          class="catalog-section-title"
        >
          Les classiques
        </h2>

        <div class="catalog-official-grid">

          <CatalogListCard
            v-for="item in catalog.official_lists"
            :key="item.id"
            :item="item"
          />

        </div>

      </section>

      <!-- Community lists -->

      <section
        v-if="catalog.community_lists.length"
        class="catalog-section"
        aria-labelledby="community-lists-heading"
      >

        <h2
          id="community-lists-heading"
          class="catalog-section-title"
        >
          Créées par la communauté
        </h2>

        <div class="catalog-community-grid">

          <CatalogListCard
            v-for="item in catalog.community_lists"
            :key="item.id"
            :item="item"
          />

        </div>

      </section>

      <!-- Empty catalog -->

      <div
        v-if="
          !catalog.official_lists.length &&
          !catalog.community_lists.length
        "
        class="catalog-empty"
      >
        Aucune liste disponible pour le moment.
      </div>

    </div>

    <!-- Create a personal list -->

    <div v-if="!offline" class="catalog-create">
      <RouterLink
        class="button button-secondary button-large catalog-create-button"
        :to="{ name: 'list-create' }"
      >
        <Plus :size="22" aria-hidden="true" />
        Créer ma propre liste
      </RouterLink>
    </div>

    <PwaPanel :offline="offline" />

  </div>
</template>

<style scoped>
.catalog-offline-notice {
  margin: 0 0 16px;
  font-size: .9rem;
  font-weight: 700;
  color: var(--color-muted);
}
</style>


