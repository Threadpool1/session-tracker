<template>
  <div>
    <PageHeader title="模型使用记录" subtitle="各模型的使用统计对比" />
    <div class="model-cards"><el-card v-for="m in models" :key="m.model_name" class="model-card"><h3>{{ m.model_name }}</h3><p>会话 {{ m.total_sessions }} 次 · 平均 {{ m.avg_turns }} 轮/次 · 平均 ${{ (m.avg_cost_usd||0).toFixed(4) }}/次</p><div class="model-nums"><div><strong>{{ m.total_calls }}</strong><br/>总调用</div><div><strong>{{ fmtNum(m.total_input_tokens) }}</strong><br/>输入 Token</div><div><strong>{{ fmtNum(m.total_output_tokens) }}</strong><br/>输出 Token</div></div></el-card></div>
    <el-card style="margin-top:16px"><template #header>Token 效率对比（近 30 天）</template><StackedBarChart :data="trendData" /></el-card>
    <el-empty v-if="!models.length" description="暂无模型使用数据" :image-size="120" />
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import api from "@/api/index";
import PageHeader from "@/components/layout/PageHeader.vue";
import StackedBarChart from "@/components/charts/StackedBarChart.vue";

const models = ref([]); const trendData = ref([]);
onMounted(async () => {
  try {
    const [s, t] = await Promise.all([api.get("/models/stats"), api.get("/stats/trend", { params: { period: "30d", metric: "tokens", group_by: "model" } })]);
    models.value = s.items || [];
    const flat = []; const d = t.data || {}; for (const m of Object.keys(d)) for (const p of d[m]) flat.push({ ...p, date: p.date+"("+m+")" }); trendData.value = flat;
  } catch(e) {}
});
function fmtNum(n) { if (!n) return "0"; return n >= 1000000 ? (n/1000000).toFixed(1)+"M" : n >= 1000 ? (n/1000).toFixed(1)+"K" : String(n); }
</script>
<style scoped>.model-cards { display: grid; grid-template-columns: repeat(auto-fill,minmax(300px,1fr)); gap:16px; } .model-card h3 { margin: 0 0 8px; } .model-card p { color: var(--text-secondary,#6B7280); font-size:13px; } .model-nums { display:flex; gap:24px; margin-top:12px; }</style>
