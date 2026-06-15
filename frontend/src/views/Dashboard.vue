<template>
  <div class="dashboard">
    <!-- Header -->
    <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:16px">
      <h1 style="font-size:18px;font-weight:600;margin:0">仪表盘</h1>
      <span style="font-size:12px;color:var(--color-secondary);display:flex;align-items:center;gap:4px">
        &#x21bb; 最后更新: 刚刚
      </span>
    </div>

    <!-- Overview Cards -->
    <div class="stat-grid">
      <div class="card">
        <span class="label">今日会话数</span>
        <div class="card-body">
          <span class="metric">{{ stats.session_count }}</span>
        </div>
      </div>
      <div class="card">
        <span class="label">Token 消耗</span>
        <div class="card-body">
          <span class="metric">{{ formatNum((stats.total_input_tokens||0)+(stats.total_output_tokens||0)) }}</span>
        </div>
      </div>
      <div class="card">
        <span class="label">费用</span>
        <div class="card-body">
          <span class="metric">${{ (stats.total_cost_usd||0).toFixed(2) }}</span>
        </div>
      </div>
      <div class="card">
        <span class="label">缓存命中率</span>
        <div class="card-body">
          <span class="metric">{{ ((stats.cache_hit_rate||0)*100).toFixed(0) }}%</span>
        </div>
      </div>
    </div>

    <!-- Charts Row -->
    <div class="charts-grid">
      <!-- Token Trend -->
      <div class="card chart-card chart-trend">
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:16px">
          <h3 class="card-title">Token 消耗趋势 (近 7 天)</h3>
          <div class="legend">
            <span><i style="background:var(--color-primary)"></i>Input</span>
            <span><i style="background:var(--color-success)"></i>Output</span>
            <span><i style="background:var(--color-surface-variant)"></i>Cache</span>
          </div>
        </div>
        <div style="flex:1;min-height:0">
          <StackedBarChart :data="trendData" />
        </div>
      </div>

      <!-- Type Distribution -->
      <div class="card chart-card">
        <h3 class="card-title" style="margin-bottom:12px">会话类型分布</h3>
        <div style="display:flex;align-items:center;justify-content:center;height:180px">
          <PieChart :data="typeData" type="ring" />
        </div>
        <div class="pie-legend">
          <div v-for="t in typeData" :key="t.name" class="legend-row">
            <span><i :style="{background: typeColor(t.name)}"></i>{{ t.name }}</span>
            <span class="mono">{{ t.value }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Recent Sessions -->
    <div class="card table-card">
      <div class="table-header">
        <h3 class="card-title">最近会话</h3>
        <router-link to="/sessions" style="font-size:12px;color:var(--color-primary);text-decoration:none">查看全部</router-link>
      </div>
      <table class="sessions-table">
        <thead>
          <tr><th>标题</th><th>模型</th><th>时间</th><th style="text-align:right">费用</th></tr>
        </thead>
        <tbody>
          <tr v-for="s in recentSessions" :key="s.id" @click="$router.push(`/sessions/${s.id}`)">
            <td><span style="font-weight:500">{{ s.title }}</span></td>
            <td><span class="model-tag" :class="modelClass(s.model)">{{ modelShort(s.model) }}</span></td>
            <td class="time-cell">{{ relativeTime(s.start_time) }}</td>
            <td class="mono" style="text-align:right">${{ (s.estimated_cost_usd||0).toFixed(2) }}</td>
          </tr>
          <tr v-if="!recentSessions.length"><td colspan="4" style="text-align:center;padding:40px;color:var(--color-secondary)">暂无会话</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import api from "@/api/index";
import StackedBarChart from "@/components/charts/StackedBarChart.vue";
import PieChart from "@/components/charts/PieChart.vue";

const today = new Date().toISOString().slice(0, 10);
const stats = ref({ session_count:0,total_input_tokens:0,total_output_tokens:0,total_cost_usd:0,cache_hit_rate:0 });
const trendData = ref([]); const typeData = ref([]); const recentSessions = ref([]);

onMounted(async () => {
  try {
    const [daily, trend, byType, sessions] = await Promise.all([
      api.get("/stats/daily",{params:{date:today}}),
      api.get("/stats/trend",{params:{period:"7d",metric:"tokens"}}),
      api.get("/stats/by-type"),
      api.get("/sessions",{params:{size:5}}),
    ]);
    stats.value = daily;
    trendData.value = trend.data || [];
    typeData.value = (byType.items||[]).map(i=>({name:i.session_type,value:i.total_sessions}));
    recentSessions.value = sessions.items || [];
  } catch(e){}
});

function formatNum(n){ if(!n)return"0"; return n>=1000000?(n/1000000).toFixed(1)+"M":n>=1000?(n/1000).toFixed(1)+"K":String(n); }
function typeColor(t){ return {coding:"#3B82F6",debug:"#EF4444",report:"#F59E0B",inquiry:"#06B6D4",config:"#6B7280",metadata_query:"#6366F1",api_integration:"#EC4899"}[t]||"#9CA3AF"; }
function modelShort(m){ if(!m)return""; if(m.includes("opus"))return"Opus"; if(m.includes("sonnet"))return"Sonnet"; if(m.includes("haiku"))return"Haiku"; return m; }
function modelClass(m){ if(!m)return""; if(m.includes("opus"))return"opus"; if(m.includes("sonnet"))return"sonnet"; if(m.includes("haiku"))return"haiku"; return""; }
function relativeTime(t){ if(!t)return"-"; const diff=Date.now()-new Date(t).getTime(),min=Math.floor(diff/60000); if(min<60)return min<=1?"1分钟前":`${min}分钟前`; const hr=Math.floor(min/60); if(hr<24)return`${hr}小时前`; return`${Math.floor(hr/24)}天前`; }
</script>

<style scoped>
.dashboard { max-width: 1200px; }

/* Cards */
.card {
  background: var(--color-surface-lowest);
  border: 1px solid var(--color-outline-variant, #c2c6d6);
  border-radius: 12px;
  padding: 16px;
}
.stat-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: var(--space-card-gap); margin-bottom: 16px; }
@media (max-width: 1000px) { .stat-grid { grid-template-columns: repeat(2, 1fr); } }
.label { font-size: 13px; color: var(--color-secondary); }
.card-body { display: flex; align-items: flex-end; justify-content: space-between; margin-top: 8px; }
.metric { font-size: 32px; font-weight: 700; letter-spacing: -0.02em; font-family: var(--font-sans); }

/* Charts */
.charts-grid { display: grid; grid-template-columns: 2fr 1fr; gap: var(--space-card-gap); margin-bottom: 16px; }
@media (max-width: 1000px) { .charts-grid { grid-template-columns: 1fr; } }
.chart-card { height: 340px; display: flex; flex-direction: column; }
.chart-trend { }
.card-title { font-size: 14px; font-weight: 600; margin: 0; }

/* Legend */
.legend { display: flex; gap: 12px; font-size: 12px; color: var(--color-secondary); }
.legend i { display: inline-block; width: 8px; height: 8px; border-radius: 2px; margin-right: 4px; }
.pie-legend { margin-top: 8px; display: flex; flex-direction: column; gap: 4px; font-size: 12px; }
.legend-row { display: flex; align-items: center; justify-content: space-between; }
.legend-row i { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 6px; }
.mono { font-family: var(--font-mono); font-size: 13px; }

/* Table */
.table-card { border-radius: 12px; overflow: hidden; padding: 0; }
.table-header { display: flex; align-items: center; justify-content: space-between; padding: 12px 16px; border-bottom: 1px solid var(--color-surface-variant, #e1e2ec); }
.sessions-table { width: 100%; border-collapse: collapse; }
.sessions-table th { padding: 8px 16px; text-align: left; font-size: 12px; font-weight: 600; color: var(--color-secondary); background: var(--color-surface-bright, #f9f9ff); text-transform: uppercase; letter-spacing: 0.05em; border-bottom: 1px solid var(--color-surface-variant, #e1e2ec); }
.sessions-table td { padding: 10px 16px; border-bottom: 1px solid var(--color-surface-variant, #e1e2ec); font-size: 13px; }
.sessions-table tr:hover td { background: rgba(0,0,0,0.02); cursor: pointer; }
.time-cell { color: var(--color-secondary); font-family: var(--font-mono); font-size: 12px; }

/* Model Tags */
.model-tag { display: inline-block; padding: 2px 6px; border-radius: 4px; font-size: 10px; font-family: var(--font-mono); color: #fff; }
.model-tag.opus { background: var(--color-opus, #7C3AED); }
.model-tag.sonnet { background: var(--color-sonnet, #005ac2); }
.model-tag.haiku { background: var(--color-haiku, #10B981); }
</style>
