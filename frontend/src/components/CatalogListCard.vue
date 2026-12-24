
<script setup lang="ts">
import { computed, type Component } from "vue"

import {
  ArrowUpRight,
  ListOrdered,
  Ruler,
  Flag,
  Link,
  TrendingUp,
  MessageCircleX,
  ArrowDownUp,
  Brain,
  ChevronRight,
  Flame,
  Gamepad2,
  Hand,
  HeartHandshake,
  MessageCircle,
  MessagesSquare,
  Sparkles,
  Split,
  Users,
} from "lucide-vue-next"

import type {
  CatalogIcon,
  CatalogQuestionList,
} from "@/types/catalog"

import "../styles/components/catalog-card.css"

const props = defineProps<{
  item: CatalogQuestionList
}>()

const icons: Record<CatalogIcon, Component> = {
  "gamepad-2": Gamepad2,
  split: Split,
  hand: Hand,
  users: Users,
  flame: Flame,
  "messages-square": MessagesSquare,
  "heart-handshake": HeartHandshake,
  "message-circle": MessageCircle,
  brain: Brain,
  sparkles: Sparkles,
  "list-ordered": ListOrdered,
  "ruler": Ruler,
  "flag": Flag,
  "link": Link,
  "trending-up": TrendingUp,
  "message-circle-x": MessageCircleX,
  "arrow-down-up": ArrowDownUp,
}

const listIcon = computed(() => {
  return icons[props.item.icon] ?? Gamepad2
})

const questionLabel = computed(() => {
  const count = props.item.question_count

  return `${count} question${count > 1 ? "s" : ""}`
})

const authorName = computed(() => {
  return props.item.owner?.display_name?.trim() || ""
})
</script>

<template>
  <RouterLink
    class="catalog-card"
    :class="{
      'catalog-card-official': item.is_official,
      'catalog-card-community': !item.is_official,
    }"
    :data-color="item.color"
    :to="{
      name: 'list-play',
      params: { id: item.id },
    }"
  >

    <!-- Official list -->

    <template v-if="item.is_official">

      <div class="catalog-card-top">

        <component
          :is="listIcon"
          class="catalog-card-icon"
          aria-hidden="true"
        />

        <ArrowUpRight
          class="catalog-card-arrow"
          aria-hidden="true"
        />

      </div>

      <div class="catalog-card-info">

        <h3 class="catalog-card-title">
          {{ item.name }}
        </h3>

        <span class="catalog-card-count">
          {{ questionLabel }}
        </span>

      </div>

    </template>

    <!-- Community list -->

    <template v-else>

      <div class="catalog-card-icon-box">

        <component
          :is="listIcon"
          class="catalog-card-icon"
          aria-hidden="true"
        />

      </div>

      <div class="catalog-card-info">

        <h3 class="catalog-card-title">
          {{ item.name }}
        </h3>

        <div class="catalog-card-meta">

          <span v-if="authorName">
            Par {{ authorName }}
          </span>

          <span
            v-if="authorName"
            aria-hidden="true"
          >
            ·
          </span>

          <span>
            {{ questionLabel }}
          </span>

        </div>

      </div>

      <ChevronRight
        class="catalog-card-arrow"
        aria-hidden="true"
      />

    </template>

  </RouterLink>
</template>
