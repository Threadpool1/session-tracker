# API 接口文档

> 版本：v1 | 基础路径：`/api/v1` | 最后更新：2026-06-12
>
> 所有接口返回 JSON。GET 请求参数通过 query string 传递，POST/PUT 请求体为 JSON。

---

## 目录

- [1. 项目（Projects）](#1-项目projects)
- [2. 会话（Sessions）](#2-会话sessions)
- [3. 轮次（Turns）](#3-轮次turns)
  - [3.1 轮次列表](#31-轮次列表)
  - [3.2 会话 Skill 列表](#32-会话-skill-列表)
  - [3.3 会话事件列表](#33-会话事件列表)
  - [3.4 会话文件变更](#34-会话文件变更)
- [4. Skill](#4-skill)
- [5. 事件（Events）](#5-事件events)
- [6. 模型（Models）](#6-模型models)
- [7. 文件变更（Files）](#7-文件变更files)
- [8. 统计（Stats）](#8-统计stats)
- [附录：通用规范](#附录通用规范)

---

## 1. 项目（Projects）

### 1.1 项目列表

```
GET /api/v1/projects
```

**查询参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `page` | int | 否 | 1 | 页码 |
| `size` | int | 否 | 20 | 每页条数 |
| `keyword` | string | 否 | — | 项目名称搜索 |

**响应**：

```json
{
  "total": 5,
  "page": 1,
  "size": 20,
  "items": [
    {
      "id": 1,
      "project_name": "c-pur-purauto-extend",
      "project_path": "D:/YonYouProject/c-pur-purauto-extend",
      "workspace_type": "workspace",
      "project_type": null,
      "primary_language": "Java",
      "build_tool": "Maven",
      "framework": "Spring Boot 2.x",
      "tech_stack": ["Java", "Spring Boot", "Vue 3"],
      "last_session_at": "2026-06-12T15:30:00",
      "total_sessions": 156,
      "created_at": "2026-06-01T10:00:00"
    }
  ]
}
```

---

### 1.2 项目详情

```
GET /api/v1/projects/{id}
```

**响应**：

```json
{
  "id": 1,
  "project_name": "c-pur-purauto-extend",
  "project_path": "D:/YonYouProject/c-pur-purauto-extend",
  "workspace_type": "workspace",
  "project_type": null,
  "primary_language": "Java",
  "build_tool": "Maven",
  "framework": "Spring Boot 2.x",
  "description": "YonYou BIP 旗舰版扩展开发项目",
  "git_remote": "git@github.com:xxx/xxx.git",
  "default_branch": "dev",
  "module_count": 4,
  "modules_summary": [
    {"name": "api", "path": "xxx-api", "type": "backend"},
    {"name": "service", "path": "xxx-service", "type": "backend"}
  ],
  "total_files": 1250,
  "code_files": 980,
  "has_frontend": true,
  "has_backend": true,
  "tech_stack": ["Java", "Spring Boot", "Vue 3", "MySQL"],
  "stats": {
    "total_sessions": 156,
    "total_tokens": 12500000,
    "total_cost_usd": 45.80,
    "avg_cache_hit_rate": 0.52
  },
  "init_at": "2026-06-01T10:00:00",
  "last_session_at": "2026-06-12T15:30:00",
  "created_at": "2026-06-01T10:00:00",
  "updated_at": "2026-06-12T15:30:00"
}
```

---

### 1.3 新建项目

```
POST /api/v1/projects
```

**请求体**：

```json
{
  "project_name": "my-project",
  "project_path": "D:/Projects/my-project",
  "workspace_type": "project",
  "project_type": "single_module",
  "primary_language": "Java",
  "build_tool": "Maven",
  "framework": "Spring Boot 3.x",
  "description": "项目描述"
}
```

**响应**：`201 Created`，返回新建的项目对象（同 1.2 结构）。

---

### 1.4 编辑项目

```
PUT /api/v1/projects/{id}
```

**请求体**：同 1.3，字段均为可选，只传要更新的字段。

**响应**：`200 OK`，返回更新后的项目对象。

---

### 1.5 删除项目

```
DELETE /api/v1/projects/{id}
```

**响应**：`204 No Content`。

---

## 2. 会话（Sessions）

### 2.1 会话列表

```
GET /api/v1/sessions
```

**查询参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `page` | int | 否 | 1 | 页码 |
| `size` | int | 否 | 20 | 每页条数 |
| `type` | string | 否 | — | 会话类型：coding/debug/report/... |
| `model` | string | 否 | — | 模型：opus/sonnet/haiku |
| `date_from` | date | 否 | — | 开始日期 |
| `date_to` | date | 否 | — | 结束日期 |
| `keyword` | string | 否 | — | 标题搜索 |
| `project_id` | int | 否 | — | 项目筛选 |
| `tags` | string | 否 | — | 标签筛选，逗号分隔 |

**响应**：

```json
{
  "total": 156,
  "page": 1,
  "size": 20,
  "items": [
    {
      "id": 42,
      "session_id": "abc123-def456",
      "title": "帮我加一个校验接口",
      "session_type": "coding",
      "source": "startup",
      "model": "claude-sonnet-4-6",
      "start_time": "2026-06-12T10:00:00",
      "end_time": "2026-06-12T10:20:30",
      "duration_seconds": 1230,
      "turn_count": 8,
      "total_input_tokens": 45000,
      "total_output_tokens": 8200,
      "estimated_cost_usd": 0.85,
      "tags": ["model:sonnet", "type:coding", "scale:M", "cache:hit", "thinking:on", "interrupt:no", "cost:mid"],
      "status": "complete"
    }
  ]
}
```

---

### 2.2 会话详情

```
GET /api/v1/sessions/{id}
```

**响应**：

```json
{
  "id": 42,
  "session_id": "abc123-def456",
  "project_id": 1,
  "status": "complete",
  "title": "帮我加一个校验接口",
  "session_type": "coding",
  "source": "startup",
  "model": "claude-sonnet-4-6",
  "permission_mode": "default",
  "start_time": "2026-06-12T10:00:00",
  "end_time": "2026-06-12T10:20:30",
  "duration_seconds": 1230,
  "turn_count": 8,
  "user_message_count": 7,
  "total_input_tokens": 45000,
  "total_output_tokens": 8200,
  "cache_read_tokens": 12000,
  "cache_creation_tokens": 3000,
  "tool_calls_total": 24,
  "tool_calls_write": 5,
  "tool_calls_edit": 3,
  "tool_calls_bash": 8,
  "tool_calls_read": 6,
  "tool_calls_grep": 2,
  "tool_calls_glob": 0,
  "tool_calls_agent": 0,
  "tool_calls_other": 0,
  "compaction_count": 0,
  "interrupt_count": 1,
  "permission_deny_count": 0,
  "tool_error_count": 1,
  "files_created": 2,
  "files_modified": 3,
  "files_deleted": 0,
  "file_changes_detail": {"java": 3, "xml": 1, "md": 1},
  "tags": ["model:sonnet", "type:coding", "scale:M", "cache:hit", "thinking:on", "interrupt:yes", "cost:mid"],
  "estimated_cost_usd": 0.85,
  "transcript_path": "C:/Users/.../.claude/projects/xxx/abc123.jsonl",
  "created_at": "2026-06-12T10:20:31"
}
```

---

## 3. 轮次（Turns）

### 3.1 轮次列表

```
GET /api/v1/sessions/{id}/turns
```

**响应**：

```json
{
  "items": [
    {
      "id": 201,
      "turn_index": 1,
      "model": "claude-sonnet-4-6",
      "role": "assistant",
      "start_time": "2026-06-12T10:00:00",
      "end_time": "2026-06-12T10:00:12",
      "duration_ms": 12000,
      "input_tokens": 8000,
      "output_tokens": 1200,
      "cache_read_tokens": 6000,
      "cache_creation_tokens": 500,
      "cache_hit": true,
      "cache_hit_pct": 75.0,
      "context_depth_pct": 25.0,
      "thinking_enabled": true,
      "tool_calls_count": 5,
      "tool_write": 2,
      "tool_edit": 0,
      "tool_bash": 0,
      "tool_read": 3,
      "tools": [
        {"name": "Read", "count": 3, "files": ["src/UserService.java", "src/UserController.java", "pom.xml"]},
        {"name": "Write", "count": 2, "files": ["src/UserValidator.java", "test/UserValidatorTest.java"]}
      ],
      "user_prompt": "帮我加一个校验接口，要对 User 的 name 和 email 做非空校验"
    }
  ]
}
```

---
### 3.2 会话 Skill 列表

```
GET /api/v1/sessions/{id}/skills
```

**响应**：

```json
{
  "items": [
    {
      "skill_name": "iuap-c-report-sqlgen",
      "skill_description": "旗舰版报表 SQL 生成技能",
      "call_count": 3,
      "first_call_at": "2026-06-12T10:05:00",
      "last_call_at": "2026-06-12T10:15:00"
    }
  ]
}
```

---

### 3.3 会话事件列表

```
GET /api/v1/sessions/{id}/events
```

**响应**：

```json
{
  "items": [
    {
      "id": 501,
      "event_type": "interruption",
      "event_time": "2026-06-12T10:08:30",
      "turn_index": 3,
      "event_detail": "用户打断模型响应"
    }
  ]
}
```

---

### 3.4 会话文件变更

```
GET /api/v1/sessions/{id}/file-changes
```

**响应**：

```json
{
  "files_created": 2,
  "files_modified": 3,
  "files_deleted": 0,
  "file_types": [
    {"type": "java", "count": 3},
    {"type": "xml", "count": 1},
    {"type": "md", "count": 1}
  ]
}
```

---

## 4. Skill

### 4.1 Skill 列表

```
GET /api/v1/skills
```

**查询参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `page` | int | 否 | 1 | 页码 |
| `size` | int | 否 | 20 | 每页条数 |
| `keyword` | string | 否 | — | 名称搜索 |
| `date_from` | date | 否 | — | 时间范围筛选 |
| `date_to` | date | 否 | — | 时间范围筛选 |
| `project_id` | int | 否 | — | 项目筛选 |

**响应**：

```json
{
  "total": 6,
  "page": 1,
  "size": 20,
  "items": [
    {
      "skill_name": "iuap-c-report-sqlgen",
      "skill_description": "旗舰版报表 SQL 生成技能。根据业务对象元数据生成标准报表 SQL。",
      "total_calls": 48,
      "last_used_at": "2026-06-12T14:30:00"
    }
  ]
}
```

---

### 4.2 Skill 详情

```
GET /api/v1/skills/{name}
```

**响应**：

```json
{
  "skill_name": "iuap-c-report-sqlgen",
  "skill_description": "旗舰版报表 SQL 生成技能。根据业务对象元数据生成标准报表 SQL。",
  "total_calls": 48,
  "first_used_at": "2026-05-15T09:00:00",
  "last_used_at": "2026-06-12T14:30:00",
  "sessions_used": 32
}
```

---

### 4.3 Skill 趋势

```
GET /api/v1/skills/{name}/stats
```

**响应**：

```json
{
  "skill_name": "iuap-c-report-sqlgen",
  "daily": [
    {"date": "2026-06-06", "calls": 3, "avg_turns": 6},
    {"date": "2026-06-07", "calls": 5, "avg_turns": 4},
    "..."
  ],
  "peak": {"date": "2026-06-10", "calls": 8},
  "daily_avg": 3.2
}
```

---

## 5. 事件（Events）

### 5.1 事件列表

```
GET /api/v1/events
```

**查询参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `page` | int | 否 | 1 | 页码 |
| `size` | int | 否 | 20 | 每页条数 |
| `type` | string | 否 | — | 事件类型：compaction/tool_error/interruption/permission_deny |
| `date_from` | date | 否 | — | 开始日期 |
| `date_to` | date | 否 | — | 结束日期 |
| `project_id` | int | 否 | — | 项目筛选 |
| `session_id` | int | 否 | — | 会话筛选 |

**响应**：

```json
{
  "total": 1248,
  "page": 1,
  "size": 20,
  "items": [
    {
      "id": 501,
      "session_id": 42,
      "session_title": "帮我加一个校验接口",
      "event_type": "tool_error",
      "event_time": "2026-06-12T10:05:30",
      "turn_index": 3,
      "event_detail": "Bash: command not found: mvn"
    }
  ]
}
```

---

### 5.2 事件类型枚举

```
GET /api/v1/events/types
```

**响应**：

```json
{
  "types": [
    {"value": "compaction", "label": "上下文压缩", "color": "#8B5CF6"},
    {"value": "tool_error", "label": "工具执行失败", "color": "#EF4444"},
    {"value": "interruption", "label": "用户打断", "color": "#F59E0B"},
    {"value": "permission_deny", "label": "权限驳回", "color": "#EC4899"}
  ]
}
```

---

## 6. 模型（Models）

### 6.1 模型使用统计

```
GET /api/v1/models/stats
```

**查询参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `date_from` | date | 否 | — | 开始日期 |
| `date_to` | date | 否 | — | 结束日期 |
| `project_id` | int | 否 | — | 项目筛选 |

**响应**：

```json
{
  "items": [
    {
      "model_name": "claude-opus-4-8",
      "model_short": "opus",
      "total_sessions": 42,
      "total_calls": 1248,
      "total_input_tokens": 8500000,
      "total_output_tokens": 2100000,
      "avg_turns": 14.2,
      "avg_cost_usd": 0.45,
      "avg_cache_hit_rate": 0.62
    },
    {
      "model_name": "claude-sonnet-4-6",
      "model_short": "sonnet",
      "total_sessions": 128,
      "total_calls": 8932,
      "total_input_tokens": 42000000,
      "total_output_tokens": 9800000,
      "avg_turns": 6.8,
      "avg_cost_usd": 0.08,
      "avg_cache_hit_rate": 0.48
    }
  ]
}
```

---

### 6.2 导出模型使用统计

```
GET /api/v1/models/stats/export
```

**查询参数**：`date_from`, `date_to`, `project_id`（同 6.1）。

**响应**：直接下载 `.xlsx` 文件。

---

### 6.3 模型单价列表

```
GET /api/v1/models/prices
```

**响应**：

```json
{
  "items": [
    {
      "id": 1,
      "model_name": "claude-opus-4-8",
      "input_price_per_1m": 15.00,
      "output_price_per_1m": 75.00,
      "cache_read_price_per_1m": 1.50,
      "effective_from": "2026-06-01"
    },
    {
      "id": 2,
      "model_name": "claude-sonnet-4-6",
      "input_price_per_1m": 3.00,
      "output_price_per_1m": 15.00,
      "cache_read_price_per_1m": 0.30,
      "effective_from": "2026-06-01"
    }
  ]
}
```

---

### 6.4 新增模型单价

```
POST /api/v1/models/prices
```

**请求体**：

```json
{
  "model_name": "claude-haiku-4-5",
  "input_price_per_1m": 0.80,
  "output_price_per_1m": 4.00,
  "cache_read_price_per_1m": 0.08,
  "effective_from": "2026-06-12"
}
```

**响应**：`201 Created`，返回新建的单价对象。

---

### 6.5 编辑模型单价

```
PUT /api/v1/models/prices/{id}
```

**请求体**：同 6.3，所有字段可选。

**响应**：`200 OK`。

---

### 6.6 删除模型单价

```
DELETE /api/v1/models/prices/{id}
```

**响应**：`204 No Content`。

---

### 6.7 导入模型单价

```
POST /api/v1/models/prices/import
```

**请求**：`multipart/form-data`，字段 `file`（Excel `.xlsx` 文件）。

Excel 格式（第一行为列头）：

```
model_name,input_price_per_1m,output_price_per_1m,cache_read_price_per_1m,effective_from
claude-opus-4-8,15.00,75.00,1.50,2026-06-01
claude-sonnet-4-6,3.00,15.00,0.30,2026-06-01
```

**响应**：

```json
{
  "imported": 2,
  "skipped": 0,
  "errors": []
}
```

---

### 6.8 导出模型单价

```
GET /api/v1/models/prices/export
```

**响应**：`Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`，直接下载 `.xlsx` 文件。

---

## 7. 文件变更（Files）

### 7.1 文件变更汇总

```
GET /api/v1/files/summary
```

**查询参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `page` | int | 否 | 1 | 页码 |
| `size` | int | 否 | 20 | 每页条数 |
| `keyword` | string | 否 | — | 会话标题搜索 |
| `date_from` | date | 否 | — | 开始日期 |
| `date_to` | date | 否 | — | 结束日期 |
| `file_type` | string | 否 | — | 文件类型筛选：java/xml/md... |

**响应**：

```json
{
  "total": 42,
  "page": 1,
  "size": 20,
  "items": [
    {
      "session_id": 42,
      "session_title": "帮我加一个校验接口",
      "start_time": "2026-06-12T10:00:00",
      "files_created": 2,
      "files_modified": 3,
      "files_deleted": 0,
      "file_types": [
        {"type": "java", "count": 3, "color": "#3B82F6"},
        {"type": "xml", "count": 1, "color": "#F59E0B"},
        {"type": "md", "count": 1, "color": "#10B981"}
      ]
    }
  ]
}
```

---

### 7.2 导出文件变更

```
GET /api/v1/files/export
```

**查询参数**：`date_from`, `date_to`, `file_type`（同 7.1）。

**响应**：`Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`，直接下载。

---

## 8. 统计（Stats）

### 8.1 每日概览

```
GET /api/v1/stats/daily
```

**查询参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `date` | date | 是 | 今日 | 日期 |

**响应**：

```json
{
  "date": "2026-06-12",
  "session_count": 6,
  "total_duration_seconds": 5400,
  "total_input_tokens": 320000,
  "total_output_tokens": 65000,
  "total_cache_tokens": 120000,
  "total_cost_usd": 5.20,
  "cache_hit_rate": 0.45,
  "type_breakdown": {
    "coding": 3, "debug": 1, "inquiry": 2
  }
}
```

---

### 8.2 每日汇总表

```
GET /api/v1/stats/daily-summary
```

**查询参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `page` | int | 否 | 1 | 页码 |
| `size` | int | 否 | 30 | 每页条数 |
| `date_from` | date | 否 | 近 30 天 | 开始日期 |
| `date_to` | date | 否 | 今日 | 结束日期 |
| `project_id` | int | 否 | — | 项目筛选 |

**响应**：

```json
{
  "total": 30,
  "page": 1,
  "size": 30,
  "summary": {
    "total_tokens": 2450000,
    "total_tokens_change_pct": 12.4,
    "total_cost_usd": 34.20,
    "total_cost_change_pct": 8.1,
    "total_sessions": 892,
    "total_sessions_change_pct": 2.3,
    "avg_cache_hit_rate": 0.864,
    "avg_cache_hit_change_pct": 0.5
  },
  "items": [
    {
      "date": "2026-06-12",
      "session_count": 6,
      "total_tokens": 385000,
      "total_duration_seconds": 5400,
      "total_cost_usd": 5.20,
      "cache_hit_rate": 0.45,
      "model_distribution": {
        "opus": 0.15, "sonnet": 0.65, "haiku": 0.20
      },
      "type_distribution": {
        "coding": 3, "debug": 1, "inquiry": 2
      }
    }
  ]
}
```

---

### 8.3 导出每日汇总

```
GET /api/v1/stats/daily/export
```

**查询参数**：`date_from`, `date_to`, `project_id`。

**响应**：`Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`。

---

### 8.4 趋势数据

```
GET /api/v1/stats/trend
```

**查询参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `period` | string | 否 | 30d | 时间范围：7d/30d/90d |
| `metric` | string | 否 | tokens | 指标：tokens/sessions/cache/avg_turns/latency |
| `group_by` | string | 否 | — | 分组：model |
| `project_id` | int | 否 | — | 项目筛选 |

**响应**（metric=tokens, group_by=model）：

```json
{
  "period": "30d",
  "metric": "tokens",
  "group_by": "model",
  "data": {
    "opus": [
      {"date": "2026-05-14", "input": 45000, "output": 12000, "cache": 15000},
      {"date": "2026-05-15", "input": 52000, "output": 14000, "cache": 18000}
    ],
    "sonnet": [
      {"date": "2026-05-14", "input": 38000, "output": 9500, "cache": 11000},
      {"date": "2026-05-15", "input": 41000, "output": 10500, "cache": 13000}
    ]
  }
}
```

**响应**（metric=avg_turns）：

```json
{
  "period": "30d",
  "metric": "avg_turns",
  "data": [
    {"date": "2026-05-14", "value": 6.2},
    {"date": "2026-05-15", "value": 5.8}
  ]
}
```

**响应**（metric=latency）：

```json
{
  "period": "30d",
  "metric": "latency",
  "data": [
    {"date": "2026-05-14", "avg_ms": 12400, "p95_ms": 25000},
    {"date": "2026-05-15", "avg_ms": 10800, "p95_ms": 22000}
  ]
}
```

---

### 8.5 按类型统计

```
GET /api/v1/stats/by-type
```

**查询参数**：`date_from`, `date_to`, `project_id`

> **success_rate 定义**：`tool_error_count=0 AND interrupt_count=0 AND permission_deny_count=0 AND status='complete'` 的会话占比。

**响应**：

```json
{
  "items": [
    {
      "session_type": "coding",
      "total_sessions": 85,
      "total_calls": 3200,
      "avg_tokens": 8500,
      "avg_duration_seconds": 720,
      "success_rate": 0.94,
      "total_cost_usd": 28.50
    },
    {
      "session_type": "debug",
      "total_sessions": 32,
      "total_calls": 980,
      "avg_tokens": 12000,
      "avg_duration_seconds": 1100,
      "success_rate": 0.78,
      "total_cost_usd": 10.20
    }
  ]
}
```

---

### 8.6 按工具统计

```
GET /api/v1/stats/by-tool
```

**查询参数**：`date_from`, `date_to`, `project_id`

**响应**：

```json
{
  "items": [
    {"tool_name": "Write", "count": 1250, "pct": 0.40},
    {"tool_name": "Bash", "count": 780, "pct": 0.25},
    {"tool_name": "Edit", "count": 620, "pct": 0.20},
    {"tool_name": "Read", "count": 470, "pct": 0.15}
  ]
}
```

---

### 8.7 缓存对比

```
GET /api/v1/stats/cache-comparison
```

**查询参数**：`date_from`, `date_to`, `project_id`

**响应**：

```json
{
  "cached": {
    "avg_duration_ms": 124,
    "avg_tokens": 3200,
    "session_count": 85,
    "improvement_pct": 85.3
  },
  "uncached": {
    "avg_duration_ms": 845,
    "avg_tokens": 12800,
    "session_count": 53
  }
}
```

---

### 8.8 智能洞察

```
GET /api/v1/stats/insights
```

**查询参数**：`project_id`

**响应**：

```json
{
  "insights": [
    {
      "type": "model_shift",
      "title": "Sonnet 使用占比上升",
      "detail": "近 3 天 Sonnet 使用占比从 45% 升至 60%",
      "change_pct": 15,
      "severity": "info"
    },
    {
      "type": "cache_saving",
      "title": "缓存节省 Token",
      "detail": "本周缓存命中节省了约 24.5M token，相当于 $3.20",
      "tokens_saved": 24500000,
      "cost_saved_usd": 3.20,
      "severity": "positive"
    }
  ]
}
```

---

### 8.9 导出效率报告

```
GET /api/v1/stats/efficiency/export
```

**查询参数**：`date_from`, `date_to`, `project_id`

**响应**：`Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`。

---

## 附录：通用规范

### 响应格式

所有成功响应包含实际数据（无外层包装），错误响应格式：

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "会话不存在"
  }
}
```

### HTTP 状态码

| 状态码 | 说明 |
|--------|------|
| 200 | 成功 |
| 201 | 创建成功 |
| 204 | 删除成功（无响应体） |
| 400 | 请求参数错误 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

### 分页

支持分页的接口统一使用 `page`/`size` 参数，响应包含 `total`/`page`/`size`/`items` 四个字段。

### 日期格式

- 请求参数：`YYYY-MM-DD`（如 `2026-06-12`）
- 响应时间戳：ISO 8601（如 `2026-06-12T10:00:00`）

### Excel 导出

导出接口直接返回 `Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`，前端触发浏览器下载。`.xlsx` 第一行为列头。
