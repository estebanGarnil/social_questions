export const DEFAULT_TIMER_SECONDS = 10
export const MAX_TIMER_SECONDS = 3600
export const MAX_CHOICE_LENGTH = 300

export interface QuestionOptionsDraft {
  hasChoices: boolean
  choiceCount: 2 | 4
  choiceC: string
  choiceD: string
  choiceA: string
  choiceB: string
  hasAnswer: boolean
  answer: string
  hasTimer: boolean
  duration: number | string
}

export interface QuestionOptionsPayload {
  answer: string
  choices: string[]
  has_timer: boolean
  time_limit_seconds: number | null
}

export function emptyQuestionOptions(): QuestionOptionsDraft {
  return { hasChoices: false, choiceCount: 2, choiceC: "", choiceD: "", choiceA: "", choiceB: "", hasAnswer: false, answer: "", hasTimer: false, duration: "" }
}

export function validDuration(value: unknown): value is number {
  return typeof value === "number" &&
    Number.isInteger(value) && value >= 1 && value <= MAX_TIMER_SECONDS
}

export function draftChoices(draft: QuestionOptionsDraft): string[] {
  return (draft.choiceCount === 4 ? [draft.choiceA, draft.choiceB, draft.choiceC, draft.choiceD] : [draft.choiceA, draft.choiceB]).map(value => value.trim())
}

export function validOptions(draft: QuestionOptionsDraft): boolean {
  const choices = draftChoices(draft)
  const comparable = choices.map(value => value.replace(/\s+/gu, " ").toLowerCase())
  const choicesValid = !draft.hasChoices || (choices.every(value => value.length > 0 && value.length <= MAX_CHOICE_LENGTH) && new Set(comparable).size === comparable.length)
  return choicesValid && (!draft.hasAnswer || (!!draft.answer.trim() && draft.answer.trim().length <= 4000)) &&
    (!draft.hasTimer || draft.duration === "" || validDuration(draft.duration))
}

export function questionOptionsPayload(draft: QuestionOptionsDraft): QuestionOptionsPayload {
  return {
    choices: draft.hasChoices ? draftChoices(draft) : [],
    answer: draft.hasAnswer ? draft.answer.trim() : "",
    has_timer: draft.hasTimer,
    time_limit_seconds: draft.hasTimer && validDuration(draft.duration) ? draft.duration : null,
  }
}

export function appendQuestionOptions(form: FormData, options: QuestionOptionsPayload): void {
  form.append("choices", JSON.stringify(options.choices))
  form.append("answer", options.answer)
  form.append("has_timer", String(options.has_timer))
  // DRF multipart accepts an empty value for a nullable integer.
  form.append("time_limit_seconds", options.time_limit_seconds === null ? "" : String(options.time_limit_seconds))
}

