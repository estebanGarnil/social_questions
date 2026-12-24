import {
  onMounted,
  onBeforeUnmount,
  watch,
  type Ref,
} from "vue"

export function useScreenWakeLock(
  enabled: Readonly<Ref<boolean>>,
): void {
  let wakeLock: WakeLockSentinel | null = null

  let mounted = false
  let pageActive = true
  let requesting = false
  let retryAfterRequest = false

  function shouldKeepScreenAwake(): boolean {
    return (
      mounted &&
      pageActive &&
      enabled.value &&
      document.visibilityState === "visible"
    )
  }

  async function releaseWakeLock(): Promise<void> {
    const currentLock = wakeLock

    wakeLock = null

    if (!currentLock || currentLock.released) {
      return
    }

    try {
      await currentLock.release()
    } catch {
      // Releasing the lock must never interrupt the game.
    }
  }

  async function requestWakeLock(): Promise<void> {
    if (
      !shouldKeepScreenAwake() ||
      !("wakeLock" in navigator)
    ) {
      return
    }

    if (wakeLock && !wakeLock.released) {
      return
    }

    if (requesting) {
      retryAfterRequest = true
      return
    }

    requesting = true
    retryAfterRequest = false

    try {
      const currentLock =
        await navigator.wakeLock.request("screen")

      // The player may have left the game while
      // the browser was processing the request.
      if (!shouldKeepScreenAwake()) {
        await currentLock.release()
        return
      }

      wakeLock = currentLock

      currentLock.addEventListener(
        "release",
        () => {
          if (wakeLock === currentLock) {
            wakeLock = null
          }
        },
        { once: true },
      )
    } catch {
      // Unsupported browser, low battery or denied request.
      // Dancefloor remains fully playable.
    } finally {
      requesting = false

      const shouldRetry = retryAfterRequest
      retryAfterRequest = false

      if (shouldRetry && shouldKeepScreenAwake()) {
        void requestWakeLock()
      }
    }
  }

  function synchronizeWakeLock(): void {
    if (shouldKeepScreenAwake()) {
      void requestWakeLock()
    } else {
      void releaseWakeLock()
    }
  }

  function handlePageHide(): void {
    pageActive = false
    synchronizeWakeLock()
  }

  function handlePageShow(): void {
    pageActive = true
    synchronizeWakeLock()
  }

  watch(enabled, synchronizeWakeLock)

  onMounted(() => {
    mounted = true

    document.addEventListener(
      "visibilitychange",
      synchronizeWakeLock,
    )

    window.addEventListener(
      "pagehide",
      handlePageHide,
    )

    window.addEventListener(
      "pageshow",
      handlePageShow,
    )

    synchronizeWakeLock()
  })

  onBeforeUnmount(() => {
    mounted = false

    document.removeEventListener(
      "visibilitychange",
      synchronizeWakeLock,
    )

    window.removeEventListener(
      "pagehide",
      handlePageHide,
    )

    window.removeEventListener(
      "pageshow",
      handlePageShow,
    )

    void releaseWakeLock()
  })
}