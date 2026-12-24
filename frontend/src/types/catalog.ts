
import type { QuestionList } from "@/types"

export type CatalogColor =
  | "blue"
  | "green"
  | "yellow"
  | "red"
  | "scarlet"
  | "purple"
  | "orange"
  | "turquoise"
  | "indigo"
  | "pink"
  | "lemon"
  | "pistachio"
  | "tangerine"
  | "mauve"
  | "slate"
  | "sand"

export type CatalogIcon =
  | "gamepad-2"
  | "split"
  | "hand"
  | "users"
  | "flame"
  | "messages-square"
  | "heart-handshake"
  | "message-circle"
  | "brain"
  | "sparkles"
  | "list-ordered"
  | "ruler"
  | "flag"
  | "link"
  | "trending-up"
  | "message-circle-x"
  | "arrow-down-up"

export interface CatalogQuestionList extends QuestionList {
  is_official: boolean
  color: CatalogColor
  icon: CatalogIcon
  display_order: number
}

export interface Catalog {
  official_lists: CatalogQuestionList[]
  community_lists: CatalogQuestionList[]
}
