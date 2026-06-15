<template>
  <div>
    <PageHeader title="效率报告" subtitle="工具使用分布、缓存效果、类型效率对比" />
    <div class="toolbar"><el-button @click="doExport">导出 Excel</el-button></div>
    <div class="chart-row">
      <el-card><PieChart :data="toolData" title="工具调用分布" /></el-card>
      <el-card>
        <h4 style="text-align:center;margin:0 0 12px">缓存对比</h4>
        <div class="cache-compare"><div class="cache-item"><strong>缓存命中</strong><div class="big">{{ cache.cached?.avg_duration_ms?.toFixed(0) || 0 }}ms</div><div>平均 {{ (cache.cached?.avg_tokens||0).toFixed(0) }} token</div></div><div class="cache-item"><strong>未缓存</strong><div class="big">{{ cache.uncached?.avg_duration_ms?.toFixed(0) || 0 }}ms</div><div>平均 {{ (cache.uncached?.avg_tokens||0).toFixed(0) }} token</div></div></div>
        <div v-if="cache.cached?.improvement_pct" style="text-align:center;color:#10B981;margin-top:8px">提升 {{ cache.cached.improvement_pct }}%</div>
      </el-card>
    </div>
    <el-card style="margin-top:16px"><template #header>按类型分析</template>
      <el-table :data="typeItems" stripe size="small">
        <el-table-column prop="session_type" label="类型" width="120" />
        <el-table-column prop="total_sessions" label="会话数" width="80" />
        <el-table-column prop="avg_tokens" label="平均Token" width="100" />
        <el-table-column prop="avg_duration_seconds" label="平均耗时(秒)" width="120" />
        <el-table-column label="成功率" width="100"><template #default="{row}">{{ (row.success_rate*100).toFixed(1) }}%</template></el-table-column>
        <el-table-column label="费用" width="80"><template #default="{row}">${{ (row.total_cost_usd||0).toFixed(2) }}</template></el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import api from "@/api/index";
import PageHeader from "@/components/layout/PageHeader.vue";
import PieChart from "@/components/charts/PieChart.vue";

const toolData = ref([]); const cache = ref({ cached:{}, uncached:{} }); const typeItems = ref([]);

onMounted(async () => {
  try {
    const [tools, cmp, types] = await Promise.all([api.get("/stats/by-tool"), api.get("/stats/cache-comparison"), api.get("/stats/by-type")]);
    toolData.value = (tools.items||[]).map(i=>({ name:i.tool_name, value:i.count }));
    cache.value = cmp;
    typeItems.value = types.items||[];
  } catch(e) {}
});
function doExport() { window.open("/api/v1/stats/efficiency/export"); }
</script>
<style scoped>.toolbar { display: flex; justify-content: flex-end; margin-bottom: 16px; } .chart-row { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; } @media (max-width: 900px) { .chart-row { grid-template-columns: 1fr; } } .cache-compare { display: flex; justify-content: space-around; text-align: center; } .cache-item { flex: 1; } .big { font-size: 28px; font-weight: 700; }</style>
