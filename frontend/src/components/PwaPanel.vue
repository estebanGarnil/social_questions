<script setup lang="ts">
import { computed, ref } from "vue"
import {
  appShellReady,
  applyPwaUpdate,
  installed,
  installAvailable,
  isiOS,
  promptInstall,
  updateAvailable,
} from "@/pwa/registration"
import { downloadedLists, packState, refreshOfflinePack } from "@/pwa/offline"

const props = defineProps<{ offline: boolean }>()
const instructions = ref(false)
const isProduction = import.meta.env.PROD
const canInstall = computed(() => !installed.value && (installAvailable.value || isiOS))
const ready = computed(() => appShellReady.value && downloadedLists.value > 0)

async function install() {
  if (installAvailable.value) {
    await promptInstall()
  } else {
    instructions.value = !instructions.value
  }
}
</script>

<template>
  <section v-if="isProduction && (canInstall || updateAvailable || packState !== 'idle')" class="pwa-panel" aria-label="Application Dancefloor">
    <div v-if="canInstall" class="pwa-panel-install">
      <img src="/icons/icon-192.png" alt="" width="50" height="50" />
      <div>
        <h2>Dancefloor dans ta poche</h2>
        <p>Retrouve tes jeux directement sur ton écran d’accueil.</p>
      </div>
      <button
        type="button"
        class="button button-secondary pwa-panel-install-button"
        :aria-expanded="isiOS && !installAvailable ? instructions : undefined"
        @click="install"
      >Installer Dancefloor</button>
    </div>

    <ol v-if="canInstall && instructions" class="pwa-panel-instructions">
      <li>Ouvre Dancefloor dans Safari.</li>
      <li>Dans le menu de partage, choisis « Sur l’écran d’accueil ».</li>
      <li>Active « Ouvrir comme app web » si proposé, puis touche « Ajouter ».</li>
    </ol>

    <div v-if="packState !== 'idle'" class="pwa-panel-status" aria-live="polite">
      <span v-if="packState === 'downloading'">Préparation des jeux hors connexion…</span>
      <span v-else-if="ready" class="pwa-panel-ready">
        <span aria-hidden="true">✓</span> {{ downloadedLists }} jeux disponibles hors connexion
      </span>
      <span v-else-if="packState === 'ready' && !downloadedLists">Aucun classique hors connexion disponible.</span>
      <span v-else>Jeux hors connexion non disponibles pour le moment.</span>
      <button
        v-if="!props.offline && packState === 'unavailable'"
        type="button"
        class="button button-ghost pwa-panel-retry"
        @click="refreshOfflinePack"
      >Réessayer</button>
    </div>

    <div v-if="updateAvailable && !props.offline" class="pwa-panel-update">
      <span>Une nouvelle version est disponible.</span>
      <button type="button" class="button button-secondary" @click="applyPwaUpdate">Mettre à jour</button>
    </div>
  </section>
</template>

<style scoped>
.pwa-panel {
  margin: var(--space-8) auto 0;
  max-width: 520px;
  padding: 16px;
  display: grid;
  gap: 12px;
  background: var(--color-surface);
  border: var(--border-default);
  border-radius: var(--radius-md);
}

.pwa-panel-install {
  display: grid;
  grid-template-columns: 50px minmax(0, 1fr);
  gap: 10px 12px;
  align-items: center;
}

.pwa-panel-install img {
  border-radius: 12px;
}

.pwa-panel-install h2 {
  margin: 0 0 4px;
  font: 600 1.15rem/1.15 var(--font-heading);
}

.pwa-panel-install p {
  margin: 0;
  color: var(--color-muted);
  font-size: .9rem;
}

.pwa-panel-install-button {
  grid-column: 1 / -1;
  width: 100%;
}

.pwa-panel-instructions {
  margin: 0;
  padding-left: 1.35rem;
  font-size: .9rem;
  line-height: 1.6;
}

.pwa-panel-status,
.pwa-panel-update {
  font-size: .85rem;
  color: var(--color-muted);
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
}

.pwa-panel-ready {
  font-weight: 700;
}

.pwa-panel-ready > span {
  color: #267343;
}

.pwa-panel-retry {
  font-size: .85rem;
}
</style>
