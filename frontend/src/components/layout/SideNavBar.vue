<template>
  <aside class="sidebar">
    <div v-for="group in menuGroups" :key="group.key" class="menu-group">
      <div class="menu-group-label">{{ group.label }}</div>
      <router-link v-for="item in group.items" :key="item.path" :to="item.path" class="menu-item" :class="{ active: isActive(item.path) }">
        <span class="menu-icon">{{ item.icon }}</span>
        <span>{{ item.title }}</span>
      </router-link>
    </div>
  </aside>
</template>

<script setup>
import { useRoute } from "vue-router";
import { useI18n } from "vue-i18n";

const route = useRoute();
const { t } = useI18n();

const menuGroups = [
  { key: "home", label: "", items: [{ path: "/", title: t("menu.dashboard"), icon: "📊" }] },
  { key: "manage", label: t("menu.manage"), items: [
    { path: "/projects", title: t("menu.projects"), icon: "📁" },
    { path: "/sessions", title: t("menu.sessions"), icon: "💬" },
    { path: "/events", title: t("menu.events"), icon: "⚡" },
    { path: "/skills", title: t("menu.skills"), icon: "🛠" },
    { path: "/files", title: t("menu.fileChanges"), icon: "📄" },
  ]},
  { key: "models", label: t("menu.models"), items: [
    { path: "/models", title: t("menu.usageRecords"), icon: "🤖" },
    { path: "/models/prices", title: t("menu.pricing"), icon: "💲" },
  ]},
  { key: "data", label: t("menu.data"), items: [
    { path: "/trends", title: t("menu.trends"), icon: "📈" },
    { path: "/efficiency", title: t("menu.efficiency"), icon: "📊" },
    { path: "/daily-summary", title: t("menu.dailySummary"), icon: "📅" },
  ]},
];

function isActive(path) { return route.path === path; }
</script>

<style scoped>
.sidebar { width: 220px; background: #1F2937; color: #E5E7EB; display: flex; flex-direction: column; padding: 12px 0; flex-shrink: 0; }
.menu-group-label { padding: 8px 20px 4px; font-size: 11px; text-transform: uppercase; color: #6B7280; letter-spacing: 0.5px; }
.menu-item { display: flex; align-items: center; gap: 8px; padding: 10px 20px; color: #9CA3AF; text-decoration: none; font-size: 14px; transition: all 0.2s; }
.menu-item:hover { color: #fff; background: rgba(255,255,255,0.05); }
.menu-item.active { color: #60A5FA; background: rgba(96,165,250,0.1); }
.menu-icon { font-size: 16px; width: 20px; text-align: center; }
</style>
