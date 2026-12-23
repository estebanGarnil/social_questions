export const DEFAULT_TIMER_SECONDS = 10
export const MAX_TIMER_SECONDS = 3600

export interface QuestionOptionsDraft {
  hasAnswer: boolean
  answer: string
  hasTimer: boolean
  duration: number | string
}

export interface QuestionOptionsPayload {
  answer: string
  has_timer: boolean
  time_limit_seconds: number | null
}

export function emptyQuestionOptions(): QuestionOptionsDraft {
  return { hasAnswer: false, answer: "", hasTimer: false, duration: "" }
}

export function validDuration(value: unknown): value is number {
  return typeof value === "number" &&
    Number.isInteger(value) && value >= 1 && value <= MAX_TIMER_SECONDS
}

export function validOptions(draft: QuestionOptionsDraft): boolean {
  return (!draft.hasAnswer || (!!draft.answer.trim() && draft.answer.trim().length <= 4000)) &&
    (!draft.hasTimer || draft.duration === "" || validDuration(draft.duration))
}

export function questionOptionsPayload(draft: QuestionOptionsDraft): QuestionOptionsPayload {
  return {
    answer: draft.hasAnswer ? draft.answer.trim() : "",
    has_timer: draft.hasTimer,
    time_limit_seconds: draft.hasTimer && validDuration(draft.duration) ? draft.duration : null,
  }
}

export function appendQuestionOptions(form: FormData, options: QuestionOptionsPayload): void {
  form.append("answer", options.answer)
  form.append("has_timer", String(options.has_timer))
  // DRF multipart accepts an empty value for a nullable integer.
  form.append("time_limit_seconds", options.time_limit_seconds === null ? "" : String(options.time_limit_seconds))
}
