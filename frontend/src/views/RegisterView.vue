<script setup lang="ts">
import {
  computed,
  reactive,
  ref,
} from "vue"

import {
  useRoute,
  useRouter,
} from "vue-router"

import {
  ArrowLeft,
  Eye,
  EyeOff,
} from "lucide-vue-next"

import ErrorNotice from "@/components/ErrorNotice.vue"

import { useAuthStore } from "@/stores/auth"

import { apiErrorMessage } from "@/utils/errors"

import "../styles/pages/final-pages.css"


const auth = useAuthStore()
const route = useRoute()
const router = useRouter()


const form = reactive({
  display_name: "",
  email: "",
  password: "",
  password_confirm: "",
})

const showPassword = ref(false)

const loading = ref(false)
const error = ref("")


const redirectTo = computed(() => {
  const target = route.query.redirect

  if (
    typeof target === "string" &&
    target.startsWith("/") &&
    !target.startsWith("//") &&
    !target.includes("\\")
  ) {
    return target
  }

  return "/profil"
})


async function submit() {
  if (loading.value) return

  error.value = ""

  if (!form.display_name.trim()) {
    error.value =
      "Ton nom ne peut pas être vide."

    return
  }

  if (
    form.password !== form.password_confirm
  ) {
    error.value =
      "Les deux mots de passe ne correspondent pas."

    return
  }

  loading.value = true

  try {
    await auth.register({
      display_name: form.display_name.trim(),
      email: form.email.trim(),
      password: form.password,
      password_confirm: form.password_confirm,
    })

    await router.replace(
      redirectTo.value,
    )

  } catch (requestError) {
    error.value = apiErrorMessage(
      requestError,
      "Impossible de créer le compte.",
    )

  } finally {
    loading.value = false
  }
}
</script>


<template>
  <div class="container df-auth-page">

    <section class="df-auth-card">

      <!-- Heading -->

      <header class="df-auth-heading">

        <img
          class="df-auth-logo"
          src="/dancefloor.svg"
          alt=""
          width="72"
          height="72"
        />

        <h1>Créer un compte</h1>

      </header>


      <ErrorNotice
        v-if="error"
        :message="error"
      />


      <p class="registration-legal-notice">
        Réservé aux personnes majeures (18 ans et plus).
        Avant de créer ton compte, consulte nos
        <RouterLink :to="{ name: 'terms' }" target="_blank" rel="noopener">CGU</RouterLink>
        et notre
        <RouterLink :to="{ name: 'privacy' }" target="_blank" rel="noopener">politique de confidentialité</RouterLink>.
      </p>

      <!-- Form -->

      <form
        class="df-auth-form"
        @submit.prevent="submit"
      >

        <label class="df-auth-field">

          Nom affiché

          <input
            v-model="form.display_name"
            type="text"
            autocomplete="nickname"
            placeholder="Ton prénom ou ton pseudo"
            maxlength="150"
            required
            :disabled="loading"
          />

        </label>


        <label class="df-auth-field">

          Adresse e-mail

          <input
            v-model="form.email"
            type="email"
            autocomplete="email"
            placeholder="toi@exemple.fr"
            required
            :disabled="loading"
          />

        </label>


        <label class="df-auth-field">

          Mot de passe

          <span class="df-password-field">

            <input
              v-model="form.password"
              :type="showPassword ? 'text' : 'password'"
              autocomplete="new-password"
              placeholder="Ton mot de passe"
              required
              :disabled="loading"
            />

            <button
              type="button"
              class="df-password-toggle"
              :aria-label="
                showPassword
                  ? 'Masquer les mots de passe'
                  : 'Afficher les mots de passe'
              "
              :aria-pressed="showPassword"
              @click="showPassword = !showPassword"
            >

              <EyeOff
                v-if="showPassword"
                :size="20"
                aria-hidden="true"
              />

              <Eye
                v-else
                :size="20"
                aria-hidden="true"
              />

            </button>

          </span>

        </label>


        <label class="df-auth-field">

          Confirmer le mot de passe

          <input
            v-model="form.password_confirm"
            :type="showPassword ? 'text' : 'password'"
            autocomplete="new-password"
            placeholder="Répète ton mot de passe"
            required
            :disabled="loading"
          />

        </label>


        <button
          type="submit"
          class="button button-secondary button-full"
          :disabled="loading"
        >
          {{
            loading
              ? "Création…"
              : "Créer mon compte"
          }}
        </button>

      </form>


      <!-- Login -->

      <div class="df-auth-switch">

        <p>Déjà un compte ?</p>

        <RouterLink
          class="button button-ghost button-full"
          :to="{
            name: 'login',
            query: {
              redirect: redirectTo,
            },
          }"
        >
          Se connecter
        </RouterLink>

      </div>


      <!-- Guest -->

      <RouterLink
        class="df-auth-guest"
        :to="{ name: 'home' }"
      >

        <ArrowLeft
          :size="17"
          aria-hidden="true"
        />

        Jouer sans compte

      </RouterLink>

    </section>

  </div>
</template>

<style scoped>
.registration-legal-notice {
  color: var(--color-muted);
  font-size: 0.88rem;
  line-height: 1.55;
  margin: 0;
}
.registration-legal-notice a {
  color: var(--color-blue-dark);
  text-decoration: underline;
  text-underline-offset: 3px;
  font-weight: 700;
}
</style>

