
import { createPinia } from "pinia"
import { createApp } from "vue"

import App from "./App.vue"
import router from "./router"
import { useAuthStore } from "./stores/auth"
import { startPwa } from "./pwa/registration"

import "@fontsource-variable/fredoka"
import "@fontsource-variable/nunito"

import "./styles/main.css"
import "./styles/design-system.css"

startPwa()

async function bootstrap() {
  const app = createApp(App)
  const pinia = createPinia()

  app.use(pinia)

  const auth = useAuthStore(pinia)
  await auth.initialize()
  window.addEventListener("online", () => { void auth.initialize() })

  app.use(router)
  app.mount("#app")
}

void bootstrap()

