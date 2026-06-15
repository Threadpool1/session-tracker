<template>
  <header class="topbar">
    <span class="logo">Session Tracker</span>
    <div class="topbar-right">
      <el-switch v-model="isDark" inline-prompt active-text="🌙" inactive-text="☀️" />
      <el-button text @click="toggleLang">{{ locale === 'zh-CN' ? 'EN' : '中文' }}</el-button>
    </div>
  </header>
</template>

<script setup>
import { ref, watch } from "vue";
import { useAppStore } from "@/stores/app";
import { useI18n } from "vue-i18n";

const store = useAppStore();
const { locale } = useI18n();
const isDark = ref(store.theme === "dark");

watch(isDark, (v) => store.theme = v ? "dark" : "light");
function toggleLang() {
  const next = locale.value === "zh-CN" ? "en" : "zh-CN";
  locale.value = next;
  localStorage.setItem("lang", next);
}
</script>

<style scoped>
.topbar { height: 56px; display: flex; align-items: center; justify-content: space-between; padding: 0 20px; background: var(--bg-card); border-bottom: 1px solid var(--border); }
.logo { font-size: 18px; font-weight: 700; }
.topbar-right { display: flex; align-items: center; gap: 12px; }
</style>
