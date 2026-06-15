<template>
  <div>
    <PageHeader title="趋势分析" subtitle="多维度时间序列分析" />
    <el-radio-group v-model="period" @change="load" style="margin-bottom:16px"><el-radio-button value="7d">7天</el-radio-button><el-radio-button value="30d">30天</el-radio-button><el-radio-button value="90d">90天</el-radio-button></el-radio-group>
    <div class="chart-grid">
      <el-card><StackedBarChart :data="tokenTrend" title="Token 消耗" /></el-card>
      <el-card><LineChart :data="sessionTrend" title="每日会话数" /></el-card>
      <el-card><LineChart :data="cacheTrend" title="缓存命中率(%)" /></el-card>
      <el-card><LineChart :data="turnTrend" title="平均轮次" /></el-card>
    </div>
    <el-card v-if="insights.length" style="margin-top:16px"><template #header>智能洞察</template><div v-for="i in insights" :key="i.title" class="insight"><el-tag :type="i.severity==='positive'?'success':'info'" size="small">{{ i.type }}</el-tag> <strong>{{ i.title }}</strong> · {{ i.detail }}</div></el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import api from "@/api/index";
import PageHeader from "@/components/layout/PageHeader.vue";
import StackedBarChart from "@/components/charts/StackedBarChart.vue";
import LineChart from "@/components/charts/LineChart.vue";

const period = ref("30d"); const tokenTrend = ref([]); const sessionTrend = ref([]); const cacheTrend = ref([]); const turnTrend = ref([]); const insights = ref([]);

onMounted(load);
async function load() {
  try {
    const [tokens, sessions, cache, turns, ins] = await Promise.all([
      api.get("/stats/trend", { params: { period: period.value, metric: "tokens" } }),
      api.get("/stats/trend", { params: { period: period.value, metric: "sessions" } }),
      api.get("/stats/trend", { params: { period: period.value, metric: "cache" } }),
      api.get("/stats/trend", { params: { period: period.value, metric: "avg_turns" } }),
      api.get("/stats/insights"),
    ]);
    tokenTrend.value = tokens.data || []; sessionTrend.value = sessions.data || []; cacheTrend.value = cache.data || []; turnTrend.value = turns.data || []; insights.value = ins.insights || [];
  } catch(e) {}
}
</script>
<style scoped>.chart-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; } @media (max-width: 900px) { .chart-grid { grid-template-columns: 1fr; } } .insight { padding: 8px 0; border-bottom: 1px solid var(--border,#E5E7EB); }</style>
