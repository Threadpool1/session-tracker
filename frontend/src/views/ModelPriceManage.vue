<template>
  <div>
    <PageHeader title="模型单价管理" subtitle="管理各模型 token 单价，价格变更时新增行保留历史" />
    <div class="toolbar">
      <div><el-button type="primary" @click="openAdd">+ 新增</el-button><el-button @click="importDialog=true">导入 Excel</el-button><el-button @click="doExport">导出 Excel</el-button></div>
    </div>
    <el-table :data="items" stripe v-loading="loading">
      <el-table-column prop="model_name" label="模型名" />
      <el-table-column prop="input_price_per_1m" label="输入价($/1M)" width="140" />
      <el-table-column prop="output_price_per_1m" label="输出价($/1M)" width="140" />
      <el-table-column prop="cache_read_price_per_1m" label="缓存价($/1M)" width="140" />
      <el-table-column prop="effective_from" label="生效日期" width="120" />
      <el-table-column label="操作" width="140"><template #default="{row}"><el-button text size="small" @click="openEdit(row)">编辑</el-button><el-button text size="small" type="danger" @click="del(row.id)">删除</el-button></template></el-table-column>
    </el-table>
    <el-dialog v-model="dialog" :title="editing.id?'编辑':'新增'" width="450px">
      <el-form :model="form" label-width="120px"><el-form-item label="模型名"><el-input v-model="form.model_name" /></el-form-item><el-form-item label="输入价格"><el-input-number v-model="form.input_price_per_1m" :precision="6" :step="1" /></el-form-item><el-form-item label="输出价格"><el-input-number v-model="form.output_price_per_1m" :precision="6" :step="1" /></el-form-item><el-form-item label="缓存价格"><el-input-number v-model="form.cache_read_price_per_1m" :precision="6" :step="0.1" /></el-form-item><el-form-item label="生效日期"><el-date-picker v-model="form.effective_from" type="date" value-format="YYYY-MM-DD" /></el-form-item></el-form>
      <template #footer><el-button @click="dialog=false">取消</el-button><el-button type="primary" @click="save">保存</el-button></template>
    </el-dialog>
    <el-dialog v-model="importDialog" title="导入 Excel" width="400px"><el-upload :action="'/api/v1/models/prices/import'" :on-success="onImport" accept=".xlsx"><el-button type="primary">选择文件上传</el-button></el-upload></el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import api from "@/api/index";
import PageHeader from "@/components/layout/PageHeader.vue";

const items = ref([]); const loading = ref(false); const dialog = ref(false); const importDialog = ref(false);
const editing = ref({}); const form = ref({ model_name:"", input_price_per_1m:0, output_price_per_1m:0, cache_read_price_per_1m:0, effective_from:"" });

onMounted(load);
async function load() { loading.value = true; try { const r = await api.get("/models/prices"); items.value = r.items; } finally { loading.value = false; } }
function openAdd() { editing.value = {}; form.value = { model_name:"", input_price_per_1m:0, output_price_per_1m:0, cache_read_price_per_1m:0, effective_from:"" }; dialog.value = true; }
function openEdit(row) { editing.value = row; form.value = { ...row }; dialog.value = true; }
async function save() { if (editing.value.id) { await api.put(`/models/prices/${editing.value.id}`, form.value); } else { await api.post("/models/prices", form.value); } dialog.value = false; load(); }
async function del(id) { await api.delete(`/models/prices/${id}`); load(); }
async function doExport() { window.open("/api/v1/models/prices/export"); }
function onImport() { importDialog.value = false; load(); }
</script>
<style scoped>.toolbar { display: flex; justify-content: space-between; margin-bottom: 16px; }</style>
