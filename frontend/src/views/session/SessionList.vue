<template>
  <div>
    <PageHeader title="会话列表" subtitle="浏览、搜索、筛选所有历史会话" />
    <div class="toolbar">
      <div class="filters">
        <el-date-picker v-model="dateRange" type="daterange" range-separator="至" start-placeholder="开始" end-placeholder="结束" size="small" style="width:240px" @change="load" />
        <el-select v-model="filterType" placeholder="类型" clearable size="small" style="width:120px" @change="load">
          <el-option v-for="t in types" :key="t" :label="t" :value="t" />
        </el-select>
        <el-input v-model="keyword" placeholder="搜索标题..." clearable size="small" style="width:200px" @input="load" />
      </div>
    </div>
    <el-table :data="sessions" stripe v-loading="loading" @row-click="(r) => $router.push(`/sessions/${r.id}`)" style="cursor:pointer">
      <el-table-column prop="title" label="标题" show-overflow-tooltip />
      <el-table-column prop="model" label="模型" width="170" />
      <el-table-column label="类型" width="100"><template #default="{row}"><el-tag size="small" :type="typeColor(row.session_type)">{{ row.session_type }}</el-tag></template></el-table-column>
      <el-table-column prop="turn_count" label="轮次" width="60" />
      <el-table-column label="Token" width="110"><template #default="{row}">{{ fmtNum(row.total_input_tokens + row.total_output_tokens) }}</template></el-table-column>
      <el-table-column label="耗时" width="90"><template #default="{row}">{{ fmtDuration(row.duration_seconds) }}</template></el-table-column>
      <el-table-column label="费用" width="80"><template #default="{row}">${{ (row.estimated_cost_usd||0).toFixed(4) }}</template></el-table-column>
      <el-table-column label="时间" width="160"><template #default="{row}">{{ row.start_time?.slice(0,16) }}</template></el-table-column>
    </el-table>
    <el-empty v-if="!loading && !sessions.length" description="暂无会话数据" :image-size="120" />
    <el-pagination v-model:current-page="page" :total="total" :page-size="20" layout="prev,pager,next" @current-change="load" style="margin-top:16px;justify-content:center" />
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import api from "@/api/index";
import PageHeader from "@/components/layout/PageHeader.vue";

const sessions = ref([]); const loading = ref(false); const page = ref(1); const total = ref(0);
const keyword = ref(""); const filterType = ref(""); const dateRange = ref([]);
const types = ["coding","debug","report","metadata_query","api_integration","config","inquiry","other"];

onMounted(load);
async function load() {
  loading.value = true;
  try {
    const params = { page: page.value, size: 20 };
    if (keyword.value) params.keyword = keyword.value;
    if (filterType.value) params.type = filterType.value;
    if (dateRange.value?.length === 2) { params.date_from = dateRange.value[0].toISOString().slice(0,10); params.date_to = dateRange.value[1].toISOString().slice(0,10); }
    const r = await api.get("/sessions", { params });
    sessions.value = r.items; total.value = r.total;
  } finally { loading.value = false; }
}
function fmtNum(n) { if (!n) return "0"; return n >= 1000000 ? (n/1000000).toFixed(1)+"M" : n >= 1000 ? (n/1000).toFixed(1)+"K" : String(n); }
function fmtDuration(s) { if (!s) return "-"; const m = Math.floor(s/60); return m ? `${m}分${s%60}秒` : `${s}秒`; }
function typeColor(t) { return { debug:'danger', report:'warning', config:'info' }[t] || ''; }
</script>

<style scoped>.toolbar { margin-bottom: 16px; } .filters { display: flex; gap: 8px; flex-wrap: wrap; }</style>
