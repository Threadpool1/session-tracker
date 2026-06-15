<template>
  <div>
    <PageHeader title="项目管理" subtitle="管理所有追踪的项目" />
    <div class="toolbar">
      <el-input v-model="keyword" placeholder="搜索项目..." clearable style="width:240px" @input="load" />
      <el-button type="primary" @click="showDialog = true">+ 新建</el-button>
    </div>
    <el-table :data="items" stripe v-loading="loading" @row-click="(r) => $router.push(`/sessions?project_id=${r.id}`)" style="cursor:pointer">
      <el-table-column prop="project_name" label="项目名称" />
      <el-table-column prop="workspace_type" label="类型" width="100"><template #default="{row}"><el-tag size="small">{{ row.workspace_type }}</el-tag></template></el-table-column>
      <el-table-column label="技术栈" width="200"><template #default="{row}"><el-tag v-for="t in row.tech_stack" :key="t" size="small" style="margin:1px" type="info">{{ t }}</el-tag></template></el-table-column>
      <el-table-column label="最近会话" width="160"><template #default="{row}">{{ row.last_session_at?.slice(0,16) || '-' }}</template></el-table-column>
      <el-table-column prop="total_sessions" label="会话总数" width="80" />
      <el-table-column label="操作" width="80"><template #default="{row}"><el-button text type="danger" size="small" @click.stop="del(row.id)">删除</el-button></template></el-table-column>
    </el-table>
    <el-pagination v-model:current-page="page" :total="total" :page-size="20" layout="prev,pager,next" @current-change="load" style="margin-top:16px;justify-content:center" />
    <el-dialog v-model="showDialog" title="新建项目" width="500px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="名称"><el-input v-model="form.project_name" /></el-form-item>
        <el-form-item label="路径"><el-input v-model="form.project_path" /></el-form-item>
        <el-form-item label="类型"><el-select v-model="form.workspace_type"><el-option v-for="t in ['project','workspace','folder']" :key="t" :label="t" :value="t" /></el-select></el-form-item>
        <el-form-item label="描述"><el-input v-model="form.description" type="textarea" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="showDialog=false">取消</el-button><el-button type="primary" @click="create">创建</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import api from "@/api/index";
import PageHeader from "@/components/layout/PageHeader.vue";

const items = ref([]); const loading = ref(false); const page = ref(1); const total = ref(0); const keyword = ref("");
const showDialog = ref(false);
const form = ref({ project_name: "", project_path: "", workspace_type: "project", description: "" });

onMounted(load);
async function load() { loading.value = true; try { const r = await api.get("/projects", { params: { page: page.value, size: 20, keyword: keyword.value } }); items.value = r.items; total.value = r.total; } finally { loading.value = false; } }
async function create() { await api.post("/projects", form.value); showDialog.value = false; form.value = { project_name: "", project_path: "", workspace_type: "project", description: "" }; load(); }
async function del(id) { await api.delete(`/projects/${id}`); load(); }
</script>

<style scoped>.toolbar { display: flex; justify-content: space-between; margin-bottom: 16px; }</style>
