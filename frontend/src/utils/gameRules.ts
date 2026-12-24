export const RULES_STORAGE_PREFIX = "social-questions:rules:v1:"

/** Only remember whether the player has acknowledged the introduction. */
export function hasReadRules(listId: string): boolean {
  try {
    return localStorage.getItem(RULES_STORAGE_PREFIX + listId) === "1"
  } catch {
    return false
  }
}

export function markRulesRead(listId: string): void {
  try {
    localStorage.setItem(RULES_STORAGE_PREFIX + listId, "1")
  } catch {
    // The game is still playable without local storage.
  }
}
