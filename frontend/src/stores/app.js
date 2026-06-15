import { defineStore } from "pinia";
import { ref } from "vue";

export const useAppStore = defineStore("app", () => {
  const theme = ref(localStorage.getItem("theme") || "light");
  const sidebarCollapsed = ref(false);

  function toggleTheme() {
    theme.value = theme.value === "light" ? "dark" : "light";
    localStorage.setItem("theme", theme.value);
    document.documentElement.className = theme.value;
  }

  function toggleSidebar() {
    sidebarCollapsed.value = !sidebarCollapsed.value;
  }

  // 初始化主题
  if (theme.value === "dark") document.documentElement.className = "dark";

  return { theme, sidebarCollapsed, toggleTheme, toggleSidebar };
});
