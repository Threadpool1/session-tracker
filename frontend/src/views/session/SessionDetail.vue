<template>
  <div>
    <PageHeader :title="session.title || '会话详情'" showBack @back="$router.push('/sessions')" />
    <div v-if="session.id" v-loading="loading">
      <div class="meta-row">
        <el-descriptions :column="4" border size="small">
          <el-descriptions-item label="模型">{{ session.model }}</el-descriptions-item>
          <el-descriptions-item label="类型"><el-tag size="small">{{ session.session_type }}</el-tag></el-descriptions-item>
          <el-descriptions-item label="轮次">{{ session.turn_count }}</el-descriptions-item>
          <el-descriptions-item label="耗时">{{ fmtDuration(session.duration_seconds) }}</el-descriptions-item>
          <el-descriptions-item label="Token">{{ fmtNum(session.total_input_tokens) }} / {{ fmtNum(session.total_output_tokens) }}</el-descriptions-item>
          <el-descriptions-item label="缓存">{{ fmtNum(session.cache_read_tokens) }}</el-descriptions-item>
          <el-descriptions-item label="费用">${{ (session.estimated_cost_usd||0).toFixed(4) }}</el-descriptions-item>
          <el-descriptions-item label="时间">{{ session.start_time?.slice(0,16) }}</el-descriptions-item>
        </el-descriptions>
        <div style="margin-top:8px"><el-tag v-for="t in (session.tags||[])" :key="t" size="small" style="margin:2px">{{ t }}</el-tag></div>
      </div>
      <el-tabs v-model="activeTab" style="margin-top:16px">
        <el-tab-pane label="轮次时间线" name="turns">
          <div v-for="t in turns" :key="t.id" class="turn-card">
            <div class="turn-head"><strong>第 {{ t.turn_index }} 轮</strong> · {{ t.duration_ms }}ms · <span v-if="t.cache_hit" style="color:#10B981">缓存命中 {{ t.cache_hit_pct }}%</span></div>
            <div v-if="t.user_prompt" class="turn-prompt">{{ t.user_prompt?.slice(0,300) }}</div>
            <div class="turn-tools"><el-tag v-for="tk in (t.tools||[])" :key="tk.name" size="small" type="info" style="margin:2px">{{ tk.name }}×{{ tk.count }}</el-tag></div>
            <div class="turn-stats">Input: {{ fmtNum(t.input_tokens) }} · Output: {{ fmtNum(t.output_tokens) }} · Cache: {{ fmtNum(t.cache_read_tokens) }}</div>
          </div>
          <el-empty v-if="!turns.length" description="暂无轮次数据" :image-size="60" />
        </el-tab-pane>
        <el-tab-pane label="Skill 使用" name="skills">
          <el-table :data="skills" stripe size="small"><el-table-column prop="skill_name" label="Skill" /><el-table-column prop="skill_description" label="描述" show-overflow-tooltip /><el-table-column prop="call_count" label="调用次数" width="80" /></el-table>
          <el-empty v-if="!skills.length" description="未使用 Skill" :image-size="60" />
        </el-tab-pane>
        <el-tab-pane label="事件记录" name="events">
          <el-table :data="events" stripe size="small"><el-table-column prop="event_type" label="类型" width="120" /><el-table-column prop="turn_index" label="轮次" width="60" /><el-table-column prop="event_detail" label="详情" show-overflow-tooltip /><el-table-column prop="event_time" label="时间" width="160" /></el-table>
          <el-empty v-if="!events.length" description="无事件" :image-size="60" />
        </el-tab-pane>
        <el-tab-pane label="文件变更" name="files">
          <div class="file-stats"><el-statistic title="新建" :value="changes.files_created||0" /><el-statistic title="修改" :value="changes.files_modified||0" /><el-statistic title="删除" :value="changes.files_deleted||0" /></div>
          <el-tag v-for="ft in (changes.file_types||[])" :key="ft.type" size="small" style="margin:2px">{{ ft.type }}: {{ ft.count }}</el-tag>
          <el-empty v-if="!(changes.files_created||changes.files_modified||changes.files_deleted)" description="无文件变更" :image-size="60" />
        </el-tab-pane>
      </el-tabs>
    </div>
    <el-empty v-else-if="!loading" description="会话不存在" :image-size="120" />
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRoute } from "vue-router";
import api from "@/api/index";
import PageHeader from "@/components/layout/PageHeader.vue";

const route = useRoute(); const activeTab = ref("turns"); const loading = ref(true);
const session = ref({}); const turns = ref([]); const skills = ref([]); const events = ref([]);
const changes = ref({ files_created: 0, files_modified: 0, files_deleted: 0, file_types: [] });

onMounted(async () => {
  const id = route.params.id;
  try {
    session.value = await api.get(`/sessions/${id}`);
    const [t, s, e, f] = await Promise.all([api.get(`/sessions/${id}/turns`), api.get(`/sessions/${id}/skills`), api.get(`/sessions/${id}/events`), api.get(`/sessions/${id}/file-changes`)]);
    turns.value = t.items || []; skills.value = s.items || []; events.value = e.items || []; changes.value = f;
  } catch (e) { /* */ } finally { loading.value = false; }
});
function fmtNum(n) { if (!n) return "0"; return n >= 1000 ? (n/1000).toFixed(1)+"K" : String(n); }
function fmtDuration(s) { if (!s) return "-"; const m = Math.floor(s/60); return m ? `${m}分${s%60}秒` : `${s}秒`; }
</script>

<style scoped>
.meta-row { margin-bottom: 8px; }
.turn-card { background: var(--bg-card,#fff); border: 1px solid var(--border,#E5E7EB); border-radius: 8px; padding: 16px; margin-bottom: 12px; }
.turn-head { margin-bottom: 6px; }
.turn-prompt { font-size: 13px; color: var(--text-secondary,#6B7280); margin-bottom: 6px; padding: 8px; background: #F9FAFB; border-radius: 4px; }
.turn-tools { margin-bottom: 4px; }
.turn-stats { font-size: 12px; color: var(--text-secondary,#6B7280); }
.file-stats { display: flex; gap: 40px; margin-bottom: 16px; }
</style>
