<script setup lang="ts">
import {
  Lock,
  MessagesSquare,
  Play,
} from "lucide-vue-next"

import type { QuestionList } from "@/types"

import "../styles/pages/final-pages.css"


defineProps<{
  item: QuestionList
}>()
</script>


<template>
  <article class="df-list-card">

    <div class="df-list-heading">

      <div
        class="df-list-icon"
        aria-hidden="true"
      >
        <MessagesSquare :size="25" />
      </div>


      <div class="df-list-identity">

        <RouterLink
          class="df-list-title"
          :to="{
            name: 'list-detail',
            params: { id: item.id },
          }"
        >
          <h3>{{ item.name }}</h3>
        </RouterLink>

        <div class="df-list-meta">

          <span>
            {{ item.question_count }}

            question{{
              item.question_count !== 1
                ? "s"
                : ""
            }}
          </span>

          <span
            v-if="item.owner?.display_name"
            class="df-list-author"
          >

            Par

            <RouterLink
              :to="{
                name: 'user-profile',
                params: {
                  id: item.owner.id,
                },
              }"
            >
              {{ item.owner.display_name }}
            </RouterLink>

          </span>

        </div>

      </div>

    </div>


    <span
      v-if="item.visibility === 'private'"
      class="df-private-label"
    >
      <Lock
        :size="14"
        aria-hidden="true"
      />

      Privée
    </span>


    <p
      v-if="item.description"
      class="df-list-description"
    >
      {{ item.description }}
    </p>


    <div class="df-list-actions">

      <RouterLink
        class="button button-ghost"
        :to="{
          name: 'list-detail',
          params: { id: item.id },
        }"
      >
        Voir la liste
      </RouterLink>


      <RouterLink
        v-if="item.question_count > 0"
        class="button button-secondary"
        :to="{
          name: 'list-play',
          params: { id: item.id },
        }"
      >

        <Play
          :size="18"
          aria-hidden="true"
        />

        Jouer

      </RouterLink>


      <button
        v-else
        class="button button-secondary"
        type="button"
        disabled
      >
        Jouer
      </button>

    </div>

  </article>
</template>