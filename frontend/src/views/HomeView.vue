
<script setup lang="ts">
import { onMounted, ref } from "vue"
import { Plus } from "lucide-vue-next"

import { api } from "@/api/http"

import CatalogListCard from "@/components/CatalogListCard.vue"
import ErrorNotice from "@/components/ErrorNotice.vue"
import LoadingState from "@/components/LoadingState.vue"

import type { Catalog } from "@/types/catalog"

import { apiErrorMessage } from "@/utils/errors"

import "../styles/pages/home.css"

const catalog = ref<Catalog | null>(null)

const loading = ref(true)
const error = ref("")

async function loadCatalog() {
  loading.value = true
  error.value = ""

  try {
    const response = await api.get<Catalog>(
      "/discovery/catalog/",
    )

    catalog.value = response.data

  } catch (requestError) {
    error.value = apiErrorMessage(
      requestError,
      "Impossible de charger les listes pour le moment.",
    )

  } finally {
    loading.value = false
  }
}

onMounted(loadCatalog)
</script>

<template>
  <div class="container catalog-home">

    <h1 class="catalog-home-title">
      On joue à quoi ?
    </h1>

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

    <div class="catalog-create">
      <RouterLink
        class="button button-secondary button-large catalog-create-button"
        :to="{ name: 'list-create' }"
      >
        <Plus :size="22" aria-hidden="true" />
        Créer ma propre liste
      </RouterLink>
    </div>

  </div>
</template>
