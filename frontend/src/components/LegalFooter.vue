<script setup lang="ts">
const year = new Date().getFullYear()
</script>

<template>
  <footer class="df-legal-footer">
    <div class="container df-legal-footer-inner">
      <span class="df-legal-footer-brand">© {{ year }} Dancefloor · 18+</span>
      <nav aria-label="Informations légales">
        <RouterLink :to="{ name: 'legal-notice' }">Mentions légales</RouterLink>
        <RouterLink :to="{ name: 'terms' }">CGU</RouterLink>
        <RouterLink :to="{ name: 'privacy' }">Confidentialité</RouterLink>
        <RouterLink :to="{ name: 'contact' }">Contact</RouterLink>
      </nav>
    </div>
  </footer>
</template>

<style scoped>
.df-legal-footer {
  margin-top: var(--space-8);
  padding: var(--space-3) 0;
  border-top: 2px solid var(--color-ink);
  background: var(--color-surface);
  color: var(--color-muted);
  font-size: var(--text-small);
}
.df-legal-footer-inner {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-3);
}
.df-legal-footer-brand {
  font-weight: 700;
}
.df-legal-footer nav {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0 var(--space-3);
}
.df-legal-footer a {
  color: var(--color-muted);
  text-decoration: underline;
  text-underline-offset: 3px;
  display: inline-flex;
  align-items: center;
  min-height: var(--touch-target-small);
}
.df-legal-footer a:hover,
.df-legal-footer a.router-link-exact-active {
  color: var(--color-ink);
}
.df-legal-footer a:focus-visible {
  outline: 2px solid var(--color-ink);
  outline-offset: 3px;
}
@media (max-width: 600px) {
  .df-legal-footer-inner {
    justify-content: center;
    text-align: center;
  }
  .df-legal-footer nav {
    justify-content: center;
  }
}
</style>
