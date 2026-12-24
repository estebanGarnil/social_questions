<script setup lang="ts">
import { ref } from "vue"
import { useRouter } from "vue-router"
import { Download, Trash2 } from "lucide-vue-next"
import { api, clearTokens } from "@/api/http"
import { useAuthStore } from "@/stores/auth"
import { apiErrorMessage } from "@/utils/errors"
import ErrorNotice from "@/components/ErrorNotice.vue"

const auth = useAuthStore()
const router = useRouter()
const exporting = ref(false)
const deleting = ref(false)
const confirming = ref(false)
const confirmed = ref(false)
const password = ref("")
const error = ref("")
const status = ref("")

async function exportData() {
  if (exporting.value || deleting.value) return
  exporting.value = true
  error.value = ""
  status.value = ""
  try {
    const response = await api.get<Blob>("/auth/me/export/", { responseType: "blob" })
    const url = URL.createObjectURL(response.data)
    const link = document.createElement("a")
    link.href = url
    link.download = "dancefloor-mes-donnees.json"
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    status.value = "Ton export est prêt. Garde ce fichier dans un endroit privé."
  } catch (requestError) {
    error.value = apiErrorMessage(requestError, "Impossible de télécharger tes données.")
  } finally {
    exporting.value = false
  }
}

function cancelDeletion() {
  if (deleting.value) return
  confirming.value = false
  confirmed.value = false
  password.value = ""
  error.value = ""
}

async function deleteAccount() {
  if (deleting.value || exporting.value || !confirming.value || !confirmed.value || !password.value) return
  deleting.value = true
  error.value = ""
  status.value = ""
  try {
    await api.delete("/auth/me/", { data: { password: password.value, confirm: true } })
    clearTokens()
    auth.user = null
    await router.replace({ name: "home" })
  } catch (requestError) {
    error.value = apiErrorMessage(requestError, "Impossible de supprimer ton compte. Vérifie ton mot de passe ou contacte Dancefloor.")
  } finally {
    password.value = ""
    deleting.value = false
  }
}
</script>

<template>
  <div class="account-settings-panel account-privacy">
    <h2>Mes données personnelles</h2>
    <p>Récupère une copie des données de ton compte au format JSON.</p>
    <button type="button" class="button button-primary" :disabled="exporting || deleting" @click="exportData">
      <Download :size="19" aria-hidden="true" />
      {{ exporting ? "Export en cours…" : "Télécharger mes données" }}
    </button>
    <p class="account-privacy-small">Le fichier ne contient ni mot de passe, ni jeton de connexion. Pour demander une copie des images ou des données non incluses, <RouterLink :to="{ name: 'contact' }">contacte Dancefloor</RouterLink>.</p>
    <p v-if="status" role="status" class="account-privacy-status">{{ status }}</p>

    <div class="account-privacy-danger">
      <h3>Supprimer mon compte</h3>
      <p>Cette action est irréversible. Tes listes publiques et tes contributions conservées ne seront plus associées à ton compte. Tes listes privées seront supprimées, y compris les questions que d’autres personnes y ont ajoutées.</p>
      <p>Les listes publiques restent accessibles. Si un contenu conservé contient des informations permettant de t’identifier, tu peux demander son retrait. Télécharge tes données avant de supprimer ton compte si tu souhaites en conserver une copie.</p>
      <button v-if="!confirming" type="button" class="button button-danger" :disabled="exporting" @click="confirming = true; error = ''; status = ''">
        <Trash2 :size="18" aria-hidden="true" />
        Supprimer mon compte
      </button>
      <form v-else class="account-delete-form" @submit.prevent="deleteAccount">
        <label for="delete-account-password">Confirme ton mot de passe</label>
        <input id="delete-account-password" v-model="password" type="password" autocomplete="current-password" required maxlength="4096" :disabled="deleting" />
        <label class="account-delete-confirm">
          <input v-model="confirmed" type="checkbox" required :disabled="deleting" />
          <span>Je comprends les conséquences et confirme la suppression définitive de mon compte.</span>
        </label>
        <div class="account-delete-actions">
          <button type="button" class="button button-ghost" :disabled="deleting" @click="cancelDeletion">Annuler</button>
          <button type="submit" class="button button-danger" :disabled="deleting || exporting || !confirmed || !password">
            {{ deleting ? "Suppression…" : "Supprimer définitivement" }}
          </button>
        </div>
      </form>
    </div>
    <ErrorNotice v-if="error" :message="error" />
    <RouterLink class="account-privacy-link" :to="{ name: 'privacy' }">Politique de confidentialité et progression locale</RouterLink>
  </div>
</template>

<style scoped>
.account-privacy {
  display: grid;
  gap: var(--space-3);
}
.account-privacy p {
  margin: 0;
  line-height: 1.55;
}
.account-privacy-small {
  font-size: .86rem;
  color: var(--color-muted);
}
.account-privacy a {
  text-decoration: underline;
  text-underline-offset: 3px;
  color: var(--color-blue-dark);
}
.account-privacy-danger {
  border-top: 2px solid var(--color-divider);
  padding-top: var(--space-5);
  margin-top: var(--space-2);
  display: grid;
  gap: var(--space-3);
}
.account-privacy-danger h3 {
  color: var(--color-red-dark);
  font-size: var(--text-section);
  margin: 0;
}
.account-privacy-danger p {
  font-size: .9rem;
}
.account-privacy-status {
  color: var(--color-green-dark);
}
.account-delete-form {
  display: grid;
  gap: var(--space-3);
}
.account-delete-confirm {
  display: flex;
  flex-direction: row;
  min-height: var(--touch-target-small);
  gap: var(--space-3);
  align-items: flex-start;
  font-size: .9rem;
}
.account-delete-confirm input {
  width: 20px;
  height: 20px;
  min-height: 0;
  flex: 0 0 20px;
  margin-top: 2px;
  accent-color: var(--color-blue-dark);
}
.account-delete-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
}
.account-privacy .button {
  white-space: normal;
  max-width: 100%;
}
.account-privacy-link {
  font-size: .85rem;
}
@media (max-width: 600px) {
  .account-delete-actions .button {
    flex: 1 1 100%;
  }
}
</style>
