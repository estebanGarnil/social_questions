import axios from "axios"
import { ref } from "vue"

import type { Catalog, CatalogQuestionList } from "@/types/catalog"
import type { GameData, GameQuestion } from "@/types/game"

const CACHE_NAME = "dancefloor-official-pack-v1"
const PACK_URL = "/api/discovery/offline/"

interface OfflinePack {
  version: 1
  catalog: Catalog
  games: GameData[]
}

export const packState = ref<"idle" | "downloading" | "ready" | "unavailable">("idle")
export const downloadedLists = ref(0)
let pending: Promise<void> | null = null

function enabled() {
  return import.meta.env.PROD && window.isSecureContext && "caches" in window
    && "serviceWorker" in navigator
}

function validQuestion(q: GameQuestion): boolean {
  return Boolean(q && typeof q.id === "string" && typeof q.text === "string"
    && typeof q.answer === "string" && Array.isArray(q.choices)
    && q.choices.every((choice) => typeof choice === "string")
    && typeof q.has_timer === "boolean" && q.image === null
    && (q.effective_time_limit_seconds === null
      || (Number.isFinite(q.effective_time_limit_seconds) && q.effective_time_limit_seconds > 0)))
}

function validPack(raw: unknown): raw is OfflinePack {
  if (!raw || typeof raw !== "object") return false
  const pack = raw as OfflinePack
  if (pack.version !== 1 || !Array.isArray(pack.games)
    || !Array.isArray(pack.catalog?.official_lists)
    || !Array.isArray(pack.catalog?.community_lists)
    || pack.catalog.community_lists.length !== 0
    || pack.games.length !== pack.catalog.official_lists.length) return false

  const ids = new Set<string>()
  const games = new Map<string, GameData>()
  for (const game of pack.games) {
    if (!game || typeof game.id !== "string" || ids.has(game.id)
      || game.is_official !== true || typeof game.name !== "string"
      || typeof game.description !== "string" || typeof game.color !== "string"
      || !Array.isArray(game.questions) || !game.questions.length
      || !game.questions.every(validQuestion)) return false
    ids.add(game.id)
    games.set(game.id, game)
  }
  const catalogIds = new Set<string>()
  return pack.catalog.official_lists.every((item: CatalogQuestionList) => {
    if (!item || typeof item.id !== "string" || !games.has(item.id)
      || typeof item.question_count !== "number"
      || item.is_official !== true || item.visibility !== "public"
      || item.owner !== null || item.current_user_role !== null || item.progress !== null
      || item.is_subscribed !== false || catalogIds.has(item.id)
      || games.get(item.id)?.questions.length !== item.question_count) return false
    catalogIds.add(item.id)
    return true
  })
}

async function readPack(): Promise<OfflinePack | null> {
  if (!enabled()) return null
  try {
    const cache = await caches.open(CACHE_NAME)
    const response = await cache.match(PACK_URL)
    if (!response) return null
    const raw: unknown = await response.json()
    return validPack(raw) ? raw : null
  } catch {
    return null
  }
}

export async function loadOfflineCatalog(): Promise<Catalog | null> {
  const pack = await readPack()
  if (!pack) return null
  downloadedLists.value = pack.games.length
  packState.value = "ready"
  return pack.catalog
}

export async function loadOfflineGame(id: string): Promise<GameData | null> {
  const pack = await readPack()
  return pack?.games.find((game) => game.id === id) ?? null
}

export function refreshOfflinePack(): Promise<void> {
  if (!enabled()) return Promise.resolve()
  if (pending) return pending
  pending = (async () => {
    const saved = await readPack()
    downloadedLists.value = saved?.games.length ?? 0
    if (!navigator.onLine) {
      packState.value = saved ? "ready" : "unavailable"
      return
    }

    packState.value = "downloading"
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 20_000)
    try {
      // Anonymous by construction; never use the authenticated Axios client.
      const response = await fetch(PACK_URL, {
        credentials: "omit",
        cache: "no-store",
        signal: controller.signal,
        headers: { Accept: "application/json" },
      })
      if (!response.ok) throw new Error("Offline pack download failed")
      const raw: unknown = await response.json()
      if (!validPack(raw)) throw new Error("Invalid offline pack")
      const cache = await caches.open(CACHE_NAME)
      // One replacement, only after full validation. No partially updated pack.
      await cache.put(PACK_URL, new Response(JSON.stringify(raw), {
        headers: { "Content-Type": "application/json" },
      }))
      downloadedLists.value = raw.games.length
      packState.value = "ready"
    } catch {
      packState.value = saved ? "ready" : "unavailable"
    } finally {
      window.clearTimeout(timeout)
    }
  })().finally(() => { pending = null })
  return pending
}

// Only network failures permit a fallback. A 401/403/404 is authoritative.
export function isNetworkFailure(error: unknown): boolean {
  return axios.isAxiosError(error) && !error.response && !axios.isCancel(error)
    && ["ERR_NETWORK", "ECONNABORTED", "ETIMEDOUT"].includes(error.code ?? "")
}
