
import type { CatalogColor } from "@/types/catalog"

export interface GameQuestion {
  id: string
  text: string
  image: string | null
}

export interface GameData {
  id: string
  name: string
  color: CatalogColor
  is_official: boolean
  questions: GameQuestion[]
}
