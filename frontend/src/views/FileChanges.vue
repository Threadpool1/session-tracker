<template>
  <div>
    <PageHeader title="文件变更记录" subtitle="按会话维度查看文件改动" />
    <div class="toolbar"><el-input v-model="keyword" placeholder="搜索会话标题..." clearable style="width:240px" @input="load" /><el-button @click="doExport">导出 Excel</el-button></div>
    <el-table :data="items" stripe v-loading="loading" @row-click="(r) => $router.push(`/sessions/${r.session_id}`)" style="cursor:pointer">
      <el-table-column prop="session_title" label="会话" show-overflow-tooltip />
      <el-table-column label="时间" width="160"><template #default="{row}">{{ row.start_time?.slice(0,16) }}</template></el-table-column>
      <el-table-column prop="files_created" label="新建" width="60" />
      <el-table-column prop="files_modified" label="修改" width="60" />
      <el-table-column prop="files_deleted" label="删除" width="60" />
      <el-table-column label="文件类型" width="250"><template #default="{row}"><el-tag v-for="ft in row.file_types" :key="ft.type" size="small" style="margin:1px">{{ ft.type }}:{{ ft.count }}</el-tag></template></el-table-column>
    </el-table>
    <el-empty v-if="!loading && !items.length" description="暂无文件变更数据" :image-size="120" />
    <el-pagination v-model:current-page="page" :total="total" :page-size="20" layout="prev,pager,next" @current-change="load" style="margin-top:16px;justify-content:center" />
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import api from "@/api/index";
import PageHeader from "@/components/layout/PageHeader.vue";

const items = ref([]); const loading = ref(false); const page = ref(1); const total = ref(0); const keyword = ref("");
onMounted(load);
async function load() { loading.value = true; try { const r = await api.get("/files/summary", { params: { page: page.value, size: 20, keyword: keyword.value } }); items.value = r.items; total.value = r.total; } finally { loading.value = false; } }
function doExport() { window.open("/api/v1/files/export"); }
</script>
<style scoped>.toolbar { display: flex; justify-content: space-between; margin-bottom: 16px; }</style>
