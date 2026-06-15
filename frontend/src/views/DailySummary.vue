<template>
  <div>
    <PageHeader title="每日汇总" subtitle="每日会话统计数据" />
    <div class="stat-row"><StatCard label="Token 总和" :value="fmtNum(summary.total_tokens)" /><StatCard label="总费用" :value="'$'+(summary.total_cost_usd||0).toFixed(2)" /><StatCard label="会话数" :value="summary.total_sessions" /><StatCard label="平均缓存命中率" :value="((summary.avg_cache_hit_rate||0)*100).toFixed(1)+'%'" /></div>
    <div class="toolbar"><el-date-picker v-model="dateRange" type="daterange" range-separator="至" style="width:240px" @change="load" /><el-button @click="doExport">导出 Excel</el-button></div>
    <el-table :data="items" stripe v-loading="loading">
      <el-table-column prop="date" label="日期" width="120" />
      <el-table-column prop="session_count" label="会话数" width="70" />
      <el-table-column label="Token" width="110"><template #default="{row}">{{ fmtNum(row.total_tokens) }}</template></el-table-column>
      <el-table-column label="耗时" width="90"><template #default="{row}">{{ fmtDuration(row.total_duration_seconds) }}</template></el-table-column>
      <el-table-column label="费用" width="90"><template #default="{row}">${{ (row.total_cost_usd||0).toFixed(2) }}</template></el-table-column>
      <el-table-column label="缓存命中率" width="110"><template #default="{row}">{{ ((row.cache_hit_rate||0)*100).toFixed(1) }}%</template></el-table-column>
    </el-table>
    <el-empty v-if="!loading && !items.length" description="暂无数据" :image-size="120" />
    <el-pagination v-model:current-page="page" :total="total" :page-size="30" layout="prev,pager,next" @current-change="load" style="margin-top:16px;justify-content:center" />
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import api from "@/api/index";
import PageHeader from "@/components/layout/PageHeader.vue";
import StatCard from "@/components/common/StatCard.vue";

const items = ref([]); const loading = ref(false); const page = ref(1); const total = ref(0); const dateRange = ref([]);
const summary = ref({ total_tokens:0, total_cost_usd:0, total_sessions:0, avg_cache_hit_rate:0 });
onMounted(load);
async function load() { loading.value = true; try { const params = { page: page.value, size: 30 }; if (dateRange.value?.length===2) { params.date_from = dateRange.value[0].toISOString().slice(0,10); params.date_to = dateRange.value[1].toISOString().slice(0,10); } const r = await api.get("/stats/daily-summary", { params }); items.value = r.items; total.value = r.total; summary.value = r.summary; } finally { loading.value = false; } }
function fmtNum(n) { if (!n) return "0"; return n >= 1000000 ? (n/1000000).toFixed(1)+"M" : n >= 1000 ? (n/1000).toFixed(1)+"K" : String(n); }
function fmtDuration(s) { if (!s) return "-"; const m = Math.floor(s/60); return m ? `${m}分${s%60}秒` : `${s}秒`; }
function doExport() { window.open("/api/v1/stats/daily/export"); }
</script>
<style scoped>.stat-row { display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 16px; } .toolbar { display: flex; justify-content: space-between; margin-bottom: 16px; }</style>
