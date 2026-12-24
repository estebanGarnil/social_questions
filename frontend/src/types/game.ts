
import type { CatalogColor } from "@/types/catalog"

export interface GameQuestion {
  id: string
  text: string
  answer: string
  choices: string[]
  has_timer: boolean
  time_limit_seconds: number | null
  effective_time_limit_seconds: number | null
  image: string | null
}

export interface GameData {
  id: string
  name: string
  description: string
  color: CatalogColor
  is_official: boolean
  questions: GameQuestion[]
}
