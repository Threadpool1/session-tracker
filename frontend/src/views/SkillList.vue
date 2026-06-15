<template>
  <div>
    <PageHeader title="Skill 列表" subtitle="查看所有使用过的 Skill" />
    <div class="toolbar"><el-input v-model="keyword" placeholder="搜索 Skill..." clearable style="width:240px" @input="load" /></div>
    <el-table :data="items" stripe v-loading="loading" @expand-change="onExpand">
      <el-table-column type="expand"><template #default="{row}"><div v-if="row._stats" style="padding:16px"><LineChart :data="row._stats.daily.map(d=>({date:d.date,value:d.calls}))" :title="'近30天调用趋势'" /></div></template></el-table-column>
      <el-table-column prop="skill_name" label="Skill 名称" />
      <el-table-column prop="skill_description" label="描述" show-overflow-tooltip />
      <el-table-column prop="total_calls" label="调用次数" width="100" sortable />
      <el-table-column label="最近使用" width="160"><template #default="{row}">{{ row.last_used_at?.slice(0,16) || '-' }}</template></el-table-column>
    </el-table>
    <el-empty v-if="!loading && !items.length" description="暂无 Skill 数据" :image-size="120" />
    <el-pagination v-model:current-page="page" :total="total" :page-size="20" layout="prev,pager,next" @current-change="load" style="margin-top:16px;justify-content:center" />
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import api from "@/api/index";
import PageHeader from "@/components/layout/PageHeader.vue";
import LineChart from "@/components/charts/LineChart.vue";

const items = ref([]); const loading = ref(false); const page = ref(1); const total = ref(0); const keyword = ref("");
onMounted(load);
async function load() { loading.value = true; try { const r = await api.get("/skills", { params: { page: page.value, size: 20, keyword: keyword.value } }); items.value = r.items; total.value = r.total; } finally { loading.value = false; } }
async function onExpand(row, expanded) { if (expanded.length && !row._stats) { try { row._stats = await api.get(`/skills/${encodeURIComponent(row.skill_name)}/stats`); } catch(e){} } }
</script>
<style scoped>.toolbar { margin-bottom: 16px; }</style>
