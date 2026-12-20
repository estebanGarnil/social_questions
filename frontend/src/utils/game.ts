
import type { GameQuestion } from "@/types/game"

export const QUESTIONS_PER_SERIES = 20

const STORAGE_PREFIX = "social-questions:progress:v1:"


function getStorageKey(listId: string): string {
  return `${STORAGE_PREFIX}${listId}`
}


/**
 * Shuffle an array using Fisher-Yates.
 * Does not modify the original array.
 */
export function shuffle<T>(items: readonly T[]): T[] {
  const shuffled = [...items]

  for (let i = shuffled.length - 1; i > 0; i--) {
    const j = Math.floor(
      Math.random() * (i + 1),
    )

    const temporary = shuffled[i]!

    shuffled[i] = shuffled[j]!
    shuffled[j] = temporary
  }

  return shuffled
}


/**
 * Retrieve previously discovered question IDs.
 * Ignore questions that no longer exist.
 */
export function loadSeenQuestions(
  listId: string,
  questions: readonly GameQuestion[],
): Set<string> {
  const validIds = new Set(
    questions.map((question) => question.id),
  )

  try {
    const raw = localStorage.getItem(
      getStorageKey(listId),
    )

    if (!raw) {
      return new Set<string>()
    }

    const parsed: unknown = JSON.parse(raw)

    if (!Array.isArray(parsed)) {
      return new Set<string>()
    }

    return new Set(
      parsed.filter(
        (id): id is string =>
          typeof id === "string" &&
          validIds.has(id),
      ),
    )

  } catch {
    return new Set<string>()
  }
}


/**
 * Save discovered question IDs.
 *
 * The game remains playable if browser storage
 * is unavailable.
 */
export function saveSeenQuestions(
  listId: string,
  seenQuestions: ReadonlySet<string>,
): void {
  try {
    localStorage.setItem(
      getStorageKey(listId),
      JSON.stringify([...seenQuestions]),
    )
  } catch {
    // Storage may be disabled or unavailable.
  }
}


/**
 * Reset progression for a single list.
 */
export function clearSeenQuestions(
  listId: string,
): void {
  try {
    localStorage.removeItem(
      getStorageKey(listId),
    )
  } catch {
    // Storage may be disabled or unavailable.
  }
}


/**
 * Build a random series of previously unseen questions.
 */
export function createSeries(
  questions: readonly GameQuestion[],
  seenQuestions: ReadonlySet<string>,
): GameQuestion[] {
  const remaining = questions.filter(
    (question) =>
      !seenQuestions.has(question.id),
  )

  return shuffle(remaining).slice(
    0,
    QUESTIONS_PER_SERIES,
  )
}
