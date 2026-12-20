<script setup lang="ts">
import {
  computed,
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


const email = ref("")
const password = ref("")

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

  loading.value = true
  error.value = ""

  try {
    await auth.login(
      email.value.trim(),
      password.value,
    )

    await router.replace(
      redirectTo.value,
    )

  } catch (requestError) {
    error.value = apiErrorMessage(
      requestError,
      "Adresse e-mail ou mot de passe incorrect.",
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

        <h1>Connexion</h1>

      </header>


      <ErrorNotice
        v-if="error"
        :message="error"
      />


      <!-- Form -->

      <form
        class="df-auth-form"
        @submit.prevent="submit"
      >

        <label class="df-auth-field">

          Adresse e-mail

          <input
            v-model="email"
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
              v-model="password"
              :type="showPassword ? 'text' : 'password'"
              autocomplete="current-password"
              placeholder="Ton mot de passe"
              required
              :disabled="loading"
            />

            <button
              type="button"
              class="df-password-toggle"
              :aria-label="
                showPassword
                  ? 'Masquer le mot de passe'
                  : 'Afficher le mot de passe'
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


        <button
          type="submit"
          class="button button-primary button-full"
          :disabled="loading"
        >
          {{
            loading
              ? "Connexion…"
              : "Se connecter"
          }}
        </button>

      </form>


      <!-- Register -->

      <div class="df-auth-switch">

        <p>Pas encore de compte ?</p>

        <RouterLink
          class="button button-ghost button-full"
          :to="{
            name: 'register',
            query: {
              redirect: redirectTo,
            },
          }"
        >
          Créer un compte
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