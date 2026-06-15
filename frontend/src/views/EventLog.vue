<template>
  <div>
    <PageHeader title="事件日志" subtitle="查看所有会话中的关键事件" />
    <div class="toolbar">
      <el-select v-model="filterType" placeholder="事件类型" clearable style="width:160px" @change="load">
        <el-option v-for="t in eventTypes" :key="t.value" :label="t.label" :value="t.value" />
      </el-select>
      <el-date-picker v-model="dateRange" type="daterange" range-separator="至" style="width:240px" @change="load" />
    </div>
    <el-table :data="items" stripe v-loading="loading">
      <el-table-column label="时间" width="160"><template #default="{row}">{{ row.event_time?.slice(0,16) }}</template></el-table-column>
      <el-table-column prop="session_title" label="会话" show-overflow-tooltip />
      <el-table-column label="类型" width="120"><template #default="{row}"><el-tag size="small" :color="eventColor(row.event_type)" effect="dark">{{ row.event_type }}</el-tag></template></el-table-column>
      <el-table-column prop="turn_index" label="轮次" width="60" />
      <el-table-column prop="event_detail" label="详情" show-overflow-tooltip />
    </el-table>
    <el-empty v-if="!loading && !items.length" description="暂无事件" :image-size="120" />
    <el-pagination v-model:current-page="page" :total="total" :page-size="20" layout="prev,pager,next" @current-change="load" style="margin-top:16px;justify-content:center" />
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import api from "@/api/index";
import PageHeader from "@/components/layout/PageHeader.vue";

const items = ref([]); const loading = ref(false); const page = ref(1); const total = ref(0); const filterType = ref(""); const dateRange = ref([]);
const eventTypes = [{ value: "compaction", label: "上下文压缩" },{ value: "tool_error", label: "工具执行失败" },{ value: "interruption", label: "用户打断" },{ value: "permission_deny", label: "权限驳回" }];

onMounted(load);
async function load() { loading.value = true; try { const params = { page: page.value, size: 20 }; if (filterType.value) params.type = filterType.value; if (dateRange.value?.length===2) { params.date_from = dateRange.value[0].toISOString().slice(0,10); params.date_to = dateRange.value[1].toISOString().slice(0,10); } const r = await api.get("/events", { params }); items.value = r.items; total.value = r.total; } finally { loading.value = false; } }
function eventColor(t) { return { compaction: "#8B5CF6", tool_error: "#EF4444", interruption: "#F59E0B", permission_deny: "#EC4899" }[t] || "#6B7280"; }
</script>
<style scoped>.toolbar { display: flex; gap: 8px; margin-bottom: 16px; }</style>
