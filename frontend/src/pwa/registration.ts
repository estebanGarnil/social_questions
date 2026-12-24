import { ref } from "vue"

interface InstallPromptEvent extends Event {
  prompt(): Promise<void>
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>
}

export const updateAvailable = ref(false)
export const appShellReady = ref(false)
export const installed = ref(false)
export const installAvailable = ref(false)

let registration: ServiceWorkerRegistration | undefined
let installPrompt: InstallPromptEvent | undefined
let applyingUpdate = false
let started = false

const standalone = window.matchMedia("(display-mode: standalone)")
export const isiOS = /iPad|iPhone|iPod/.test(navigator.userAgent)
  || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1)

function syncInstalled() {
  installed.value = standalone.matches || Boolean(
    (navigator as Navigator & { standalone?: boolean }).standalone,
  )
}

export function startPwa() {
  if (started || !import.meta.env.PROD) return
  started = true
  syncInstalled()
  standalone.addEventListener("change", syncInstalled)
  window.addEventListener("beforeinstallprompt", (event) => {
    event.preventDefault()
    installPrompt = event as InstallPromptEvent
    installAvailable.value = true
  })
  window.addEventListener("appinstalled", () => {
    installPrompt = undefined
    installAvailable.value = false
    installed.value = true
  })
  if (!("serviceWorker" in navigator)) return

  navigator.serviceWorker.addEventListener("controllerchange", () => {
    appShellReady.value = Boolean(navigator.serviceWorker.controller)
    if (applyingUpdate) window.location.reload()
  })
  appShellReady.value = Boolean(navigator.serviceWorker.controller)

  void navigator.serviceWorker.register("/sw.js", { updateViaCache: "none" })
    .then((reg) => {
      registration = reg
      function inspect() {
        updateAvailable.value = Boolean(reg.waiting && navigator.serviceWorker.controller)
      }
      inspect()
      reg.addEventListener("updatefound", () => {
        reg.installing?.addEventListener("statechange", inspect)
      })
      // Also check when the user returns from a long background session.
      document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "visible" && navigator.onLine) {
          void reg.update().catch(() => undefined)
          inspect()
        }
      })
      void navigator.serviceWorker.ready.then(() => {
        appShellReady.value = Boolean(navigator.serviceWorker.controller)
        inspect()
      })
    }).catch(() => {
      // The site must work normally even when SW registration is unavailable.
    })
}

export async function promptInstall(): Promise<boolean> {
  const prompt = installPrompt
  if (!prompt) return false
  installPrompt = undefined
  installAvailable.value = false
  try {
    await prompt.prompt()
    return (await prompt.userChoice).outcome === "accepted"
  } catch {
    return false
  }
}

export function applyPwaUpdate() {
  if (!registration?.waiting) return
  applyingUpdate = true
  registration.waiting.postMessage({ type: "SKIP_WAITING" })
}
