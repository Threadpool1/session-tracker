<template>
  <div class="app-shell" :class="{ dark: isDark }">
    <TopNavBar />
    <div class="app-body">
      <SideNavBar />
      <main class="app-content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { useAppStore } from "@/stores/app";
import TopNavBar from "./TopNavBar.vue";
import SideNavBar from "./SideNavBar.vue";

const store = useAppStore();
const isDark = computed(() => store.theme === "dark");
</script>

<style scoped>
.app-shell { display: flex; flex-direction: column; height: 100vh; background: var(--bg-page); color: var(--text-primary); }
.app-shell.dark { --bg-page: #111827; --bg-card: #1F2937; --text-primary: #F9FAFB; --text-secondary: #9CA3AF; --border: #374151; }
.app-body { display: flex; flex: 1; overflow: hidden; }
.app-content { flex: 1; padding: 24px; overflow-y: auto; background: var(--bg-page); }
</style>
