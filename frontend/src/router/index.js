import { createRouter, createWebHistory } from "vue-router";

const routes = [
  { path: "/", name: "Dashboard", component: () => import("@/views/Dashboard.vue"), meta: { title: "仪表盘", icon: "DataBoard", menu: "home" } },
  { path: "/projects", name: "Projects", component: () => import("@/views/ProjectList.vue"), meta: { title: "项目管理", icon: "Folder", menu: "manage" } },
  { path: "/sessions", name: "Sessions", component: () => import("@/views/session/SessionList.vue"), meta: { title: "会话管理", icon: "ChatLineSquare", menu: "sessions" } },
  { path: "/sessions/:id", name: "SessionDetail", component: () => import("@/views/session/SessionDetail.vue"), meta: { title: "会话详情", icon: "", menu: "" } },
  { path: "/skills", name: "Skills", component: () => import("@/views/SkillList.vue"), meta: { title: "Skill 管理", icon: "MagicStick", menu: "skills" } },
  { path: "/events", name: "Events", component: () => import("@/views/EventLog.vue"), meta: { title: "事件日志", icon: "Warning", menu: "sessions" } },
  { path: "/models", name: "ModelRecord", component: () => import("@/views/ModelRecord.vue"), meta: { title: "模型使用记录", icon: "Cpu", menu: "models" } },
  { path: "/models/prices", name: "ModelPriceManage", component: () => import("@/views/ModelPriceManage.vue"), meta: { title: "模型单价管理", icon: "Money", menu: "models" } },
  { path: "/files", name: "FileChanges", component: () => import("@/views/FileChanges.vue"), meta: { title: "文件变更记录", icon: "Document", menu: "files" } },
  { path: "/trends", name: "TrendAnalysis", component: () => import("@/views/TrendAnalysis.vue"), meta: { title: "趋势分析", icon: "TrendCharts", menu: "data" } },
  { path: "/efficiency", name: "EfficiencyReport", component: () => import("@/views/EfficiencyReport.vue"), meta: { title: "效率报告", icon: "DataAnalysis", menu: "data" } },
  { path: "/daily-summary", name: "DailySummary", component: () => import("@/views/DailySummary.vue"), meta: { title: "每日汇总", icon: "Calendar", menu: "data" } },
];

const router = createRouter({ history: createWebHistory(), routes });
export default router;
