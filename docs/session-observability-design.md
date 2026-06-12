# 会话可观测数据记录系统

> 状态：需求分析 | 最后更新：2026-06-12
>
> 记录 Claude Code 每次对话的可观测指标（不记录对话内容），存储到 MySQL，
> 后续扩展为 Web 数据看板。

---

## 一、需求概述

### 1.1 目标

记录 Claude Code 每次对话的可观测指标（不记录对话内容），存入 MySQL，通过 Web 看板展示分析。

### 1.2 用户场景

```
我每天用 Claude Code 写代码，一天可能有 5~10 次对话。
我想知道：
  ├── 今天用了多少 token？花了多少钱？
  ├── 哪些对话效率高（少轮次、少 token）？
  ├── 报错打断了几次？
  ├── 本周 vs 上周，AI 使用时长是多了还是少了？
  ├── 模型切换到 Opus 后，token 消耗变化了没？
  └── 过去一个月，哪个项目用得最多？
```

### 1.3 系统架构

```
┌──────────────┐     Hook 采集      ┌──────────────┐     API 查询     ┌──────────────┐
│  Claude Code │ ─────────────────→ │   Python     │ ──────────────→ │    Web       │
│  (对话过程)   │                    │   Hook 脚本   │                │   看板       │
│              │  SessionStart/Stop │              │  MySQL 8.0    │   Vue 3         │
│  transcript  │  PostToolUse       │  数据采集+入库 │ ←─────────── │   ECharts    │
│  .jsonl      │                    │              │               │              │
└──────────────┘                    └──────────────┘               └──────────────┘
```

### 1.4 数据流向

```
SessionStart ──→ 检测项目 ──→ 写 session（status=pending）
     │
     ▼
  对话过程（PostToolUse 记工具日志，不阻塞）
     │
     ▼
   Stop ──→ 解析 transcript JSONL ──→ 统计 token/工具/Skill/事件
                                   ──→ UPDATE session（status=complete）
                                   ──→ INSERT turn/skill/event
     │
     ▼
   Web 看板 ←── API ←── MySQL ←── 已完成的 session 数据
```

### 1.5 用户旅程

```
打开看板首页
  │
  ├── 仪表盘：今日概览卡片
  │    看到 → 今日 6 次对话 | 32 万 token | $5.2 费用 | 缓存命中 45%
  │
  ├── 点击"会话列表"
  │    看到 → 历史会话分页列表，按类型/日期筛选
  │
  ├── 点击某条会话
  │    看到 → 标题、耗时、轮次时间线
  │         → 每轮用了什么工具（Write×3、Bash×1）
  │         → 调用了什么 Skill
  │         → 事件：第 3 轮被打断、第 5 轮权限驳回
  │
  ├── 点击"趋势分析"
  │    看到 → 近 30 天 token 消耗曲线
  │         → 近 30 天耗时变化
  │         → 缓存命中率趋势
  │
  └── 点击"效率报告"
       看到 → coding 类型平均效率 vs debug 类型
            → Opus vs Sonnet 的 token 效率对比
```

### 1.6 数据模型（ER 图）

```
project (项目)  1 ── N  session (会话)  1 ── N  turn (轮次)
                          │                   │
          ┌───────┬───────┼───────┬───────┐
          │       │       │       │       │
  session_skill  tags   files  events  metadata
  (Skill调用)   (标签) (变更) (事件) (扩展)
```

### 1.7 表清单

| 表 | 级别 | 说明 |
|----|------|------|
| `project` | 主表 | 项目/工作区信息 |
| `model_price` | 字典表 | 模型 token 单价 |
| `session` | 主表 | 一次对话会话 |
| `turn` | 子表 | 会话中每一轮模型响应 |
| `session_skill` | 子表 | 会话中 Skill 调用统计 |
| `session_event` | 子表 | 会话关键事件日志 |

---

## 二、数据模型（表结构）

### 2.1 project 项目表

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | BIGINT PK AUTO_INCREMENT | — |
| `project_path` | VARCHAR(500) UNIQUE NOT NULL | 项目根目录绝对路径 |
| `project_name` | VARCHAR(200) | 项目名称（从 README / git remote / 目录名提取） |
| `workspace_type` | VARCHAR(20) NOT NULL | 工作区类型（见§2.1.1） |
| `project_type` | VARCHAR(50) | 项目结构类型（仅 workspace_type=project 时填充，见§2.1.2） |
| `primary_language` | VARCHAR(50) | 主语言：Java / Python / JavaScript / Go |
| `build_tool` | VARCHAR(100) | 构建工具：Maven / Gradle / npm / pip |
| `framework` | VARCHAR(200) | 主框架：Spring Boot 2.x / Vue 3 / React 18 |
| `description` | VARCHAR(1000) | 项目描述（从 README 首段提取） |
| `git_remote` | VARCHAR(500) | 远程仓库 URL |
| `default_branch` | VARCHAR(200) | 默认分支 |
| `module_count` | INT | 子模块数量 |
| `modules_summary` | JSON | 模块清单：`[{"name":"api","path":"xxx","type":"backend"}]` |
| `total_files` | INT | 文件总数 |
| `code_files` | INT | 代码文件数（.java/.py/.ts 等） |
| `has_frontend` | TINYINT(1) | 是否含前端模块 |
| `has_backend` | TINYINT(1) | 是否含后端模块 |
| `init_at` | DATETIME | init 执行时间 |
| `last_session_at` | DATETIME | 最后一次会话时间（每次 Stop 更新） |
| `project_metadata` | JSON | 扩展字段（JDK 版本、Node 版本等） |
| `created_at` | DATETIME DEFAULT NOW() | — |
| `updated_at` | DATETIME ON UPDATE NOW() | — |

**索引**：`uk_project_path` UNIQUE (project_path)

#### 2.1.1 workspace_type 枚举

| 值 | 说明 | 判定依据 |
|----|------|---------|
| `project` | 工程项目 | 根目录有构建配置文件 + .git |
| `workspace` | 工作空间 | 自身无构建文件，子目录含项目；或仅有 AI 配置 |
| `folder` | 普通目录 | 无构建文件、无 .git、无子项目 |

#### 2.1.2 project_type 枚举（仅 workspace_type='project' 时适用）

| 值 | 说明 | 判定依据 |
|----|------|---------|
| `single_module` | 单模块 Maven/Gradle | 只有一个 pom.xml，无 `<module>` |
| `multi_module` | 多模块 Maven/Gradle | 父 pom 含 `<module>`，子模块有独立 pom |
| `monorepo_frontend` | 前端 monorepo | package.json workspaces |
| `separated_frontend_backend` | 前后端分离 | 根目录同时有前后端子目录 |
| `simple` | 简单项目 | 无构建工具，纯脚本/文件 |

---

### 2.2 model_price 模型单价表

> 字典表，记录各模型 token 单价。价格变更时新增行（保留历史），不修改旧数据。
> 通过 Web 看板的「模型单价管理」页面进行增删改查和 .xlsx 导入/导出。

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | BIGINT PK AUTO_INCREMENT | — |
| `model_name` | VARCHAR(100) NOT NULL | 模型名：claude-opus-4 / claude-sonnet-4 / claude-haiku-4 |
| `input_price_per_1m` | DECIMAL(10,6) NOT NULL | 每百万 token 输入价格（USD） |
| `output_price_per_1m` | DECIMAL(10,6) NOT NULL | 每百万 token 输出价格（USD） |
| `cache_read_price_per_1m` | DECIMAL(10,6) | 每百万 token 缓存命中价格（通常为输入的 10%） |
| `effective_from` | DATE NOT NULL | 价格生效日期 |
| `created_at` | DATETIME DEFAULT NOW() | — |

**索引**：`idx_model_effective` ON (model_name, effective_from DESC)

**费用计算公式**：

```
cost = (input_tokens / 1,000,000) × input_price_per_1m
     + (output_tokens / 1,000,000) × output_price_per_1m
     + (cache_read_tokens / 1,000,000) × cache_read_price_per_1m
```

**查询会话费用**：

```sql
SELECT s.id, s.title,
       ROUND((s.total_input_tokens / 1000000.0) * mp.input_price_per_1m
           + (s.total_output_tokens / 1000000.0) * mp.output_price_per_1m
           + (s.cache_read_tokens / 1000000.0) * mp.cache_read_price_per_1m, 6) AS cost_usd
FROM session s
JOIN model_price mp ON mp.model_name = s.model
  AND mp.effective_from <= DATE(s.start_time)
ORDER BY mp.effective_from DESC
LIMIT 1;
```

---

### 2.3 session 会话表（主表）

| 字段 | 类型 | 说明 | 数据来源 |
|------|------|------|---------|
| `id` | BIGINT PK AUTO_INCREMENT | 内部主键 | — |
| `session_id` | VARCHAR(64) UNIQUE NOT NULL | Claude 会话 ID | Stop.stdin.session_id |
| `project_id` | BIGINT FK | 关联项目 | project.id |
| `status` | VARCHAR(20) DEFAULT 'pending' | pending（采集中）/ complete（完整） | 两阶段写入 |
| `title` | VARCHAR(500) | 会话标题 | transcript 首条 user message 截断 |
| `session_type` | VARCHAR(50) | 会话类型（见§四） | 语义分析 |
| `source` | VARCHAR(20) | 启动来源 | SessionStart: startup / resume / compact |
| `model` | VARCHAR(100) | 模型 | SessionStart.model |
| `permission_mode` | VARCHAR(50) | 权限模式 | Stop.stdin.permission_mode |
| `start_time` | DATETIME | 会话开始 | SessionStart 触发时间 |
| `end_time` | DATETIME | 会话结束 | Stop 触发时间 |
| `duration_seconds` | INT | 总耗时（秒） | end - start |
| `turn_count` | INT | 总轮次 | transcript 中 assistant message 计数 |
| `user_message_count` | INT | 用户提问次数 | transcript 中 user message 计数 |
| `total_input_tokens` | INT | 总输入 token | transcript 累加 |
| `total_output_tokens` | INT | 总输出 token | transcript 累加 |
| `cache_read_tokens` | INT | 缓存命中 token | transcript 累加 |
| `cache_creation_tokens` | INT | 缓存写入 token | transcript 累加 |
| `total_cache_tokens` | INT GENERATED | 缓存总 token = read + creation | 计算列 |
| `tool_calls_total` | INT | 工具调用总次数 | transcript 统计 |
| `tool_calls_write` | INT | Write 次数 | transcript 统计 |
| `tool_calls_edit` | INT | Edit 次数 | — |
| `tool_calls_bash` | INT | Bash 次数 | — |
| `tool_calls_read` | INT | Read 次数 | — |
| `tool_calls_grep` | INT | Grep 次数 | — |
| `tool_calls_glob` | INT | Glob 次数 | — |
| `tool_calls_agent` | INT | Agent 次数 | — |
| `tool_calls_other` | INT | 其他工具次数 | — |
| `compaction_count` | INT DEFAULT 0 | 上下文压缩次数 | SessionStart source=compact 时 +1 |
| `interrupt_count` | INT DEFAULT 0 | 用户打断次数 | transcript 统计 |
| `permission_deny_count` | INT DEFAULT 0 | 权限驳回次数 | transcript 统计 |
| `tool_error_count` | INT DEFAULT 0 | 工具失败次数 | transcript 中 tool_response 含 error |
| `files_created` | INT DEFAULT 0 | 新建文件数 | 汇总 hook.log 当日 Write 操作 |
| `files_modified` | INT DEFAULT 0 | 修改文件数 | 汇总 hook.log 当日 Edit 操作 |
| `files_deleted` | INT DEFAULT 0 | 删除文件数 | 汇总 hook.log 当日 rm/del 操作 |
| `file_changes_detail` | JSON | 按文件类型拆分：`{"java":3,"xml":1}` | 汇总 hook.log |
| `tags` | JSON | 多维度自动标签 + 用户自定义标签（见§5.5） | 自动生成 + 用户补充 |
| `estimated_cost_usd` | DECIMAL(10,6) | 估算费用（USD） | token × 模型单价 |
| `transcript_path` | VARCHAR(500) | transcript 文件路径 | Stop.stdin.transcript_path |
| `session_metadata` | JSON | 扩展字段 | 预留 |
| `created_at` | DATETIME DEFAULT NOW() | — | — |

**索引**：
- `idx_session_start_time` ON (start_time)
- `idx_session_type` ON (session_type)
- `idx_session_project` ON (project_id)
- `idx_session_status` ON (status)

---

### 2.4 turn 轮次表

| 字段 | 类型 | 说明 | 数据来源 |
|------|------|------|---------|
| `id` | BIGINT PK AUTO_INCREMENT | — | — |
| `session_id` | BIGINT FK NOT NULL | 关联会话 | session.id |
| `turn_index` | INT NOT NULL | 第几轮（从 1 开始） | 顺序计数 |
| `model` | VARCHAR(100) | 该轮模型 | transcript message.model |
| `role` | VARCHAR(20) | user / assistant | — |
| `start_time` | DATETIME | 该轮开始 | 上一轮结束时间 |
| `end_time` | DATETIME | 该轮结束 | 当前 message 时间 |
| `duration_ms` | INT | 响应耗时（毫秒） | end - start |
| `input_tokens` | INT | 输入 token | usage.input_tokens |
| `output_tokens` | INT | 输出 token | usage.output_tokens |
| `cache_read_tokens` | INT | 缓存命中 | usage.cache_read_input_tokens |
| `cache_creation_tokens` | INT | 缓存写入 | usage.cache_creation_input_tokens |
| `cache_hit` | TINYINT(1) | 是否命中缓存 | cache_read > 0 |
| `thinking_enabled` | TINYINT(1) | 是否启用 thinking | — |
| `tool_calls_count` | INT | 工具调用总数 | — |
| `tool_write` | INT DEFAULT 0 | Write 次数 | — |
| `tool_edit` | INT DEFAULT 0 | Edit 次数 | — |
| `tool_bash` | INT DEFAULT 0 | Bash 次数 | — |
| `tool_read` | INT DEFAULT 0 | Read / Grep / Glob / Agent 等 | — |
| `turn_metadata` | JSON | 扩展字段 | 预留 |
| `created_at` | DATETIME DEFAULT NOW() | — | — |

**索引**：`idx_turn_session` ON (session_id, turn_index)

---

### 2.5 session_skill Skill 调用记录表

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | BIGINT PK AUTO_INCREMENT | — |
| `session_id` | BIGINT FK NOT NULL | 关联会话 |
| `skill_name` | VARCHAR(100) | Skill 名称（如 `iuap-c-report-sqlgen`） |
| `skill_description` | VARCHAR(500) | Skill 功能描述（从 SKILL.md frontmatter 提取） |
| `call_count` | INT NOT NULL DEFAULT 1 | 调用次数 |
| `first_call_at` | DATETIME | 首次调用时间 |
| `last_call_at` | DATETIME | 最后调用时间 |
| `created_at` | DATETIME DEFAULT NOW() | — |

**索引**：`idx_skill_session` ON (session_id)，`idx_skill_name` ON (skill_name)

---

### 2.6 session_event 会话事件表

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | BIGINT PK AUTO_INCREMENT | — |
| `session_id` | BIGINT FK NOT NULL | 关联会话 |
| `event_type` | VARCHAR(30) | compaction / tool_error / interruption / permission_deny |
| `event_time` | DATETIME | 事件发生时间 |
| `turn_index` | INT | 发生在第几轮 |
| `event_detail` | VARCHAR(500) | 事件详情（compaction 原因、错误摘要、驳回的工具名） |
| `created_at` | DATETIME DEFAULT NOW() | — |

**索引**：`idx_event_session` ON (session_id)，`idx_event_type` ON (event_type)

| event_type | 说明 | 采集来源 |
|-----------|------|---------|
| `compaction` | 上下文压缩 | SessionStart source=compact |
| `tool_error` | 工具执行失败 | transcript 中 tool_response 含 error |
| `interruption` | 用户打断模型 | user message 紧跟未完成的 assistant 响应 |
| `permission_deny` | 用户拒绝工具调用 | transcript 中 PreToolUse 返回 deny |

---

## 三、工作区分类与 Init

### 3.1 分类模型

Init 的第一步是**判定当前工作区是什么**，不同分类走不同的初始化策略。

```
cwd 目录
├── 是否含 .git + 构建配置文件（pom.xml/package.json 等）？
│   ├── 是 → project（工程项目）
│   │       └── 深入扫描技术栈、模块、依赖
│   │
│   └── 否 → 是否含子目录且子目录中有构建配置文件？
│           ├── 是 → workspace（工作空间）
│           │       └── 列出子项目清单，轻量扫描
│           │
│           └── 否 → 是否有 CLAUDE.md / .claude/ 等 AI 配置？
│                   ├── 是 → workspace（AI 工作空间）
│                   │
│                   └── 否 → folder（普通目录 / 临时工作区）
│                           └── 仅记录路径和用途
```

### 3.2 分类判定规则

| workspace_type | 判定条件 | 典型示例 | init 深度 |
|---------------|---------|---------|----------|
| `project` | 根目录存在构建配置文件 + .git | `D:\project\my-app\`（有 pom.xml） | **全量**：技术栈、模块、依赖、文件统计 |
| `workspace` | 自身无构建文件，但子目录含项目；或仅有 AI 配置 | `D:\YonYouProject\`（根无 pom.xml，子目录有） | **中等**：发现子项目、记录工作空间结构 |
| `folder` | 无构建文件、无 .git、无子项目 | `D:\temp\test\` | **最小**：仅记录路径、用途、创建时间 |

### 3.3 判定流程

```
Step 1：检查 .git
  → git rev-parse --git-dir 2>/dev/null → 有则继续，无则降级权重

Step 2：检查构建文件（根目录）
  → pom.xml / build.gradle / package.json / go.mod / Makefile / CMakeLists.txt
  → 有任意一个 → workspace_type = 'project'

Step 3：检查 AI 配置
  → CLAUDE.md / .claude/ / .cursor/ / .github/
  → 有 → 标记为 AI 相关

Step 4：检查子目录
  → 子目录中是否存在构建配置文件
  → 有 → workspace_type = 'workspace'

Step 5：以上都不满足 → workspace_type = 'folder'
```

### 3.4 各类型采集内容

**project**（全量）：
- 构建工具识别、技术栈推断、Git 信息、模块发现、文件统计、README → description、依赖清单

**workspace**（中等）：
- 子项目发现、各子项目名称和构建工具、AI 配置文件清单
- 不深入扫描子项目技术栈（每个子项目独立 init）

**folder**（最小）：
- 目录路径、用途描述
- 不做任何扫描

### 3.5 Init 触发时机

- SessionStart Hook 检测到当前 `cwd` 未注册时自动触发
- 或用户手动执行 `/project-init`

---

## 四、会话类型判定

优先级从高到低：

```
1. 触发 report-sqlgen skill       → session_type = 'report'
2. 触发 metadata-info skill       → session_type = 'metadata_query'
3. 触发 openapi-integration skill → session_type = 'api_integration'
4. 修改 .claude/ 配置文件          → session_type = 'config'
5. 首条消息含 bug/错误/异常/修复    → session_type = 'debug'
6. 首条消息含 实现/开发/新增/创建    → session_type = 'coding'
7. 首条消息含 查找/搜索/在哪/解释    → session_type = 'inquiry'
8. 默认                            → session_type = 'other'
```

---

## 五、数据采集流程

### 5.1 Transcript JSONL 解析规范

Stop Hook 的数据源是 transcript JSONL 文件（一行一条 JSON），核心提取以下信息：

**JSONL 单条消息结构**（关键字段）：

```json
{
  "message": {
    "id": "msg_xxx",
    "role": "user | assistant",
    "model": "claude-sonnet-4-6",
    "content": [
      {"type": "text", "text": "..."},
      {
        "type": "tool_use",
        "id": "toolu_xxx",
        "name": "Write",
        "input": {"file_path": "/path/to/file", "content": "..."}
      },
      {
        "type": "tool_result",
        "tool_use_id": "toolu_xxx",
        "content": [{"type": "text", "text": "File created successfully..."}]
      }
    ],
    "usage": {
      "input_tokens": 12000,
      "output_tokens": 350,
      "cache_read_input_tokens": 8000,
      "cache_creation_input_tokens": 2000
    },
    "stop_reason": "tool_use | end_turn | stop_sequence"
  },
  "timestamp": "2026-06-12T10:30:00Z"
}
```

**需要提取的信息**：

| 提取目标 | 来源路径 | 存入表 |
|---------|---------|--------|
| 每轮模型 | `message.model` | turn.model |
| 每轮耗时 | 当前 timestamp - 上一条 timestamp | turn.duration_ms |
| 每轮 input token | `message.usage.input_tokens` | turn.input_tokens |
| 每轮 output token | `message.usage.output_tokens` | turn.output_tokens |
| 缓存读取 | `message.usage.cache_read_input_tokens` | turn.cache_read_tokens |
| 缓存写入 | `message.usage.cache_creation_input_tokens` | turn.cache_creation_tokens |
| 是否缓存命中 | `cache_read_input_tokens > 0` | turn.cache_hit |
| 思考模式 | 检测 content 中是否有 thinking block | turn.thinking_enabled |
| 工具调用列表 | `content[].type == "tool_use"` | turn.tool_calls_count + 分类 |
| Skill 调用 | `tool_use.name == "Skill"` | session_skill |
| 中断事件 | user message 紧跟前一条 stop_reason != "end_turn" | session_event |
| 工具失败 | `tool_result.content` 含 error | session_event + session.tool_error_count |
| 会话标题 | 第一条 user message 的 text 截取前 500 字 | session.title |
| 会话类型 | 第一条 user message 关键词匹配 | session.session_type |

**解析伪代码**：

```python
import json

def parse_transcript(jsonl_path):
    messages = []
    with open(jsonl_path, encoding='utf-8') as f:
        for line in f:
            msg = json.loads(line)
            messages.append(msg)

    session_stats = {
        'total_input_tokens': 0,
        'total_output_tokens': 0,
        'cache_read_tokens': 0,
        'cache_creation_tokens': 0,
        'tool_calls': {'Write': 0, 'Edit': 0, 'Bash': 0, 'Read': 0, 'Grep': 0, 'Glob': 0, 'Agent': 0, 'other': 0},
        'skills': {},          # skill_name → count
        'events': [],           # [(event_type, turn_index, detail)]
        'interrupt_count': 0,
        'permission_deny_count': 0,
        'tool_error_count': 0,
    }

    turns = []
    prev_ts = None

    for i, msg in enumerate(messages):
        m = msg['message']
        ts = msg['timestamp']

        if m['role'] == 'assistant':
            turn = {
                'turn_index': len(turns) + 1,
                'model': m.get('model'),
                'duration_ms': (ts - prev_ts).total_seconds() * 1000 if prev_ts else 0,
                'input_tokens': m.get('usage', {}).get('input_tokens', 0),
                'output_tokens': m.get('usage', {}).get('output_tokens', 0),
                'cache_read_tokens': m.get('usage', {}).get('cache_read_input_tokens', 0),
                'cache_creation_tokens': m.get('usage', {}).get('cache_creation_input_tokens', 0),
                'tool_calls': {'write': 0, 'edit': 0, 'bash': 0, 'read': 0},
            }

            for block in m.get('content', []):
                if block['type'] == 'tool_use':
                    name = block['name']
                    turn['tool_calls_count'] = turn.get('tool_calls_count', 0) + 1
                    # 按类型计数
                    _count_tool(session_stats['tool_calls'], name)
                    _count_turn_tool(turn, name)
                    if name == 'Skill':
                        skill_name = block['input'].get('skill', 'unknown')
                        session_stats['skills'][skill_name] = session_stats['skills'].get(skill_name, 0) + 1

                elif block['type'] == 'tool_result':
                    if _is_error(block):
                        session_stats['tool_error_count'] += 1
                        session_stats['events'].append(('tool_error', len(turns)+1, _error_summary(block)))

                elif block['type'] == 'thinking':
                    turn['thinking_enabled'] = True

            # 累加 session 总 token
            session_stats['total_input_tokens'] += turn['input_tokens']
            session_stats['total_output_tokens'] += turn['output_tokens']
            session_stats['cache_read_tokens'] += turn['cache_read_tokens']
            session_stats['cache_creation_tokens'] += turn['cache_creation_tokens']

            # 检测未完成响应（中断）
            if m.get('stop_reason') not in ('end_turn', None):
                session_stats['interrupt_count'] += 1
                session_stats['events'].append(('interruption', len(turns), m.get('stop_reason', '')))

            turns.append(turn)

        prev_ts = ts

    return turns, session_stats
```

### 5.2 SessionStart Hook

```
→ 检测 project 是否已注册
→ 未注册 → 触发 Init 流程（异步）→ INSERT INTO project
→ INSERT INTO session（基础字段，status='pending'）
```

### 5.3 Stop Hook

```
→ 解析 transcript_path JSONL
→ 累加 token 用量、统计 tool_calls
→ 分析 session_type（首条 user message）
→ 生成 title（首条 user message 截取）
→ UPDATE session SET ... status='complete'
→ UPDATE project SET last_session_at = NOW()
→ INSERT INTO turn（含 tool_write/edit/bash/read 计数）
→ INSERT INTO session_skill（Skill 调用累计）
→ INSERT INTO session_event（compaction/error/interrupt/deny）
```

**session_skill 采集逻辑**：

```
1. 遍历 transcript，找到 tool_name == "Skill" 的记录
2. 提取 tool_input.skill → skill_name
3. 按 skill_name 分组，统计 call_count
4. 从 SKILL.md frontmatter 读取 skill_description
5. 同步写入（数据量 < 10 条）
```

### 5.4 PostToolUse Hook

```
→ 已在 post-write-hello.py 中记录工具操作日志
→ 会话结束后由 Stop Hook 汇总到 session.files_* 和 file_changes_detail
```

### 5.5 会话标签自动生成

Stop Hook 写入 session 时自动生成多维度标签，存入 `session.tags` JSON 数组。

**自动标签规则**：

| 维度 | 前缀 | 标签值 | 中文含义 | 生成规则 |
|------|------|--------|---------|---------|
| 模型 | `model:` | `opus` / `sonnet` / `haiku` | 模型：Opus / Sonnet / Haiku | 从 session.model 提取短名 |
| 来源 | `source:` | `startup` / `compact` / `resume` | 启动方式：新会话 / 上下文压缩 / 恢复会话 | 直接从 session.source |
| 类型 | `type:` | `coding` / `debug` / `report` / `metadata_query` / `api_integration` / `config` / `inquiry` / `other` | 会话类型：代码开发 / 调试修复 / 报表开发 / 元数据查询 / 接口集成 / 配置运维 / 代码查询 / 其他 | 直接从 session.session_type |
| 思考 | `thinking:` | `on` / `off` | 深度思考：开启 / 关闭 | turn 中任一轮 thinking_enabled=true |
| 缓存 | `cache:` | `hit` / `miss` | 缓存：命中 / 未命中 | cache_read_tokens > 0 |
| 中断 | `interrupt:` | `yes` / `no` | 用户打断：有 / 无 | interrupt_count > 0 |
| 规模 | `scale:` | `S` / `M` / `L` | 对话规模：小型(1-3轮) / 中型(4-10轮) / 大型(11+轮) | 按 turn_count |
| 费用 | `cost:` | `low` / `mid` / `high` | 费用：低(<$0.5) / 中($0.5-3) / 高(>$3) | 按 estimated_cost_usd |

**生成示例**：

```python
def generate_tags(session, turns):
    tags = []

    # 模型
    model_short = session.model.split('-')[1] if '-' in session.model else session.model
    tags.append(f"model:{model_short}")

    # 来源
    tags.append(f"source:{session.source or 'startup'}")

    # 类型
    tags.append(f"type:{session.session_type}")

    # 思考模式
    has_thinking = any(t.thinking_enabled for t in turns)
    tags.append(f"thinking:{'on' if has_thinking else 'off'}")

    # 缓存
    tags.append(f"cache:{'hit' if session.cache_read_tokens > 0 else 'miss'}")

    # 中断
    tags.append(f"interrupt:{'yes' if session.interrupt_count > 0 else 'no'}")

    # 规模 (S/M/L)
    tc = session.turn_count
    scale = 'S' if tc <= 3 else ('M' if tc <= 10 else 'L')
    tags.append(f"scale:{scale}")

    # 费用
    cost = session.estimated_cost_usd
    cost_level = 'low' if cost < 0.5 else ('mid' if cost <= 3 else 'high')
    tags.append(f"cost:{cost_level}")

    return tags
```

**存储格式**：

```json
["model:sonnet","source:startup","type:coding","thinking:on","cache:hit","interrupt:no","scale:M","cost:low"]
```

**Web 看板筛选**：前端按标签前缀分组展示，支持多选筛选。

---

## 六、Hook 性能设计（同步/异步/超时）

### 6.1 核心原则

> **Hook 阻塞 Claude 响应 → 同步操作必须轻量（< 2s），重操作必须异步解耦。**

### 6.2 耗时分析与策略

| Hook | 操作 | 预估耗时 | 策略 | 超时 |
|------|------|---------|------|------|
| SessionStart | 查 DB 检测 project | < 50ms | 同步 | 5s |
| SessionStart | project-init 扫描 | 2~10s | **异步** | — |
| SessionStart | INSERT session | < 50ms | 同步 | 5s |
| Stop | 解析 transcript JSONL | 0.5~5s | **异步** | — |
| Stop | 统计 + 写库 | < 500ms | 同步 | 10s |
| PostToolUse | 文件操作日志 | < 50ms | 同步 | 5s |

### 6.3 异步执行方案

```python
# 同步（阻塞）
subprocess.run(["python", "script.py"])

# 异步（不阻塞 Hook 返回）
subprocess.Popen(
    ["pythonw", "script.py"],
    creationflags=subprocess.CREATE_NO_WINDOW
)
```

### 6.4 两阶段写入

```
Phase 1（同步，< 2s）：
  → INSERT session（基础字段，status='pending'）

Phase 2（异步，Stop 后）：
  → 解析 transcript → 补全 → UPDATE status='complete'
```

### 6.5 settings.json 超时配置

```json
{
  "hooks": {
    "SessionStart": [{
      "matcher": "",
      "hooks": [{
        "type": "command",
        "command": "python $CLAUDE_PROJECT_DIR/.claude/hooks/session-start.py",
        "timeout": 5
      }]
    }],
    "Stop": [{
      "matcher": "",
      "hooks": [{
        "type": "command",
        "command": "python $CLAUDE_PROJECT_DIR/.claude/hooks/session-stop.py",
        "timeout": 10
      }]
    }]
  }
}
```

---

### 6.6 数据库配置

数据库连接信息放在项目根目录 `.env`：

```ini
# MySQL
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=claude_sessions
```

Hook 脚本通过 `python-dotenv` 加载：

```python
from dotenv import load_dotenv
load_dotenv(os.path.join(CLAUDE_PROJECT_DIR, ".env"))
db_host = os.getenv("DB_HOST", "127.0.0.1")
```

### 6.7 异常降级策略

数据库不可用时，Hook 绝不能阻塞 Claude 响应。三级降级：

```
Level 1：正常
  → 连接 DB → 写入成功 → 正常返回

Level 2：DB 异常（超时/断连）
  → 3 秒内连不上 → 放弃写 DB
  → 数据写入本地 JSONL fallback：.claude/sessions/fallback.jsonl
  → Hook 正常返回（不阻塞 Claude）

Level 3：事后恢复
  → 下次 Hook 触发时检测 fallback.jsonl 是否存在
  → 有 → 重试写入 DB → 成功则删除 fallback 数据
  → 失败 → 继续保留，下次再试
```

**关键约束**：
- DB 连接超时 ≤ 3 秒，绝不可更久
- fallback 写本地文件，不能丢数据
- 恢复时按时间顺序重放

---

## 七、数据保留策略

- 数据按**年**归档
- 每年创建一个归档表或导出为备份文件
- Web 看板默认展示当年数据，历史年份可切换
- 保留方式后续定（分区表 / 年度归档表 / 数据导出）

---

## 八、Web 看板预想

### 8.1 页面规划

**概览视图**：

| 页面 | 功能 | 说明 |
|------|------|------|
| 仪表盘 | 今日概览卡片 + 核心图表 | 首页，一眼看完今天用了多少 |
| 趋势分析 | 近 7/30 天 token/耗时/会话数/缓存命中率曲线 | 时间序列图表页 |
| 效率报告 | 按类型/模型看 token 效率对比 | 横向对比分析 |

**管理列表**：

| 页面 | 功能 | 说明 |
|------|------|------|
| 项目列表 | 所有被追踪的项目，含基本信息、最近会话时间、会话总数 | 管理多个项目 |
| 会话列表 | 分页、按类型/日期/标签筛选、搜索标题 | 已有，增强筛选 |
| 会话详情 | 轮次时间线 + 各轮工具概况 + 事件 + Skill + 文件变更 | 已有，增强内容 |

**明细列表**：

| 页面 | 功能 | 说明 |
|------|------|------|
| Skill 列表 | 所有使用过的 Skill，按使用次数排序 | 看哪些 Skill 用得最多 |
| 事件日志 | 全局事件列表（错误、中断、压缩），按时间/类型/会话筛选 | 排查问题用 |
| 模型记录 | 各模型的使用次数、总 token、平均效率 | 模型选型参考 |
| 文件变更记录 | 按会话维度看改动了哪些文件类型 | 了解代码改动模式 |
| 每日汇总 | 每日一行：会话数、token、费用、类型分布 | 日报表视图 |
| 模型单价管理 | 模型 token 单价的增删改查 + 导入/导出（.xlsx） | 价格变动时维护 |

**页面导航结构**：

```
首页（仪表盘）
├── 项目管理
├── 会话管理
│   ├── 会话列表 → 会话详情
│   └── 事件日志
├── Skill 管理
│   └── Skill 列表
├── 数据分析
│   ├── 趋势分析
│   ├── 效率报告
│   └── 每日汇总
├── 模型管理
│   ├── 模型使用记录
│   └── 模型单价管理
└── 文件变更记录
```

### 8.2 核心图表

- 每日 token 消耗柱状图（input / output / cache 堆叠）
- 会话类型饼图
- 平均轮次耗时折线图
- 缓存命中率趋势
- 工具调用分布（Write / Edit / Bash 占比）

### 8.3 API 端点设计

所有接口以 `/api/v1` 为前缀，返回 JSON。

**项目相关**：

| 方法 | 路径 | 说明 | 查询参数 |
|------|------|------|---------|
| GET | `/api/v1/projects` | 项目列表（分页） | `page`, `size`, `keyword` |
| GET | `/api/v1/projects/{id}` | 项目详情（含统计） | — |
| POST | `/api/v1/projects` | 新建项目 | — |
| PUT | `/api/v1/projects/{id}` | 编辑项目 | — |
| DELETE | `/api/v1/projects/{id}` | 删除项目 | — |

**会话相关**：

| 方法 | 路径 | 说明 | 查询参数 |
|------|------|------|---------|
| GET | `/api/v1/sessions` | 会话列表（分页） | `page`, `size`, `type`, `model`, `date_from`, `date_to`, `keyword`, `project_id`, `tags` |
| GET | `/api/v1/sessions/{id}` | 会话详情 | — |
| GET | `/api/v1/sessions/{id}/turns` | 该会话轮次列表 | — |
| GET | `/api/v1/sessions/{id}/skills` | 该会话 Skill 使用 | — |
| GET | `/api/v1/sessions/{id}/events` | 该会话事件列表 | — |
| GET | `/api/v1/sessions/{id}/file-changes` | 该会话文件变更详情 | — |

**Skill 相关**：

| 方法 | 路径 | 说明 | 查询参数 |
|------|------|------|---------|
| GET | `/api/v1/skills` | Skill 列表（分页） | `page`, `size`, `keyword`, `date_from`, `date_to`, `project_id` |
| GET | `/api/v1/skills/{name}` | 某 Skill 使用详情 | `date_from`, `date_to` |
| GET | `/api/v1/skills/{name}/stats` | 某 Skill 近 30 天每日调用趋势 | — |

**事件相关**：

| 方法 | 路径 | 说明 | 查询参数 |
|------|------|------|---------|
| GET | `/api/v1/events` | 全局事件列表（分页） | `page`, `size`, `type`, `date_from`, `date_to`, `project_id`, `session_id` |
| GET | `/api/v1/events/types` | 事件类型枚举列表 | — |

**模型相关**：

| 方法 | 路径 | 说明 | 查询参数 |
|------|------|------|---------|
| GET | `/api/v1/models/stats` | 各模型使用统计 | `date_from`, `date_to`, `project_id` |
| GET | `/api/v1/models/stats/export` | 导出模型统计 .xlsx | `date_from`, `date_to`, `project_id` |
| GET | `/api/v1/models/prices` | 模型单价列表 | — |
| POST | `/api/v1/models/prices` | 新增模型单价 | — |
| PUT | `/api/v1/models/prices/{id}` | 编辑模型单价 | — |
| DELETE | `/api/v1/models/prices/{id}` | 删除模型单价 | — |
| POST | `/api/v1/models/prices/import` | 批量导入（.xlsx） | — |
| GET | `/api/v1/models/prices/export` | 导出为 .xlsx | — |

**文件变更相关**：

| 方法 | 路径 | 说明 | 查询参数 |
|------|------|------|---------|
| GET | `/api/v1/files/summary` | 文件变更汇总（分页） | `page`, `size`, `keyword`, `date_from`, `date_to`, `file_type` |
| GET | `/api/v1/files/export` | 导出文件变更 .xlsx | `date_from`, `date_to`, `file_type` |

**统计相关**：

| 方法 | 路径 | 说明 | 查询参数 |
|------|------|------|---------|
| GET | `/api/v1/stats/daily` | 每日概览 | `date` |
| GET | `/api/v1/stats/daily-summary` | 每日汇总表（分页） | `page`, `size`, `date_from`, `date_to`, `project_id` |
| GET | `/api/v1/stats/daily/export` | 导出每日汇总 .xlsx | `date_from`, `date_to`, `project_id` |
| GET | `/api/v1/stats/trend` | 趋势数据 | `period`（7d/30d/90d）, `metric`（tokens/sessions/cache/avg_turns）, `group_by`（model）, `project_id` |
| GET | `/api/v1/stats/by-type` | 按会话类型统计（含成功率） | `date_from`, `date_to`, `project_id` |
| GET | `/api/v1/stats/by-tool` | 按工具类型统计 | `date_from`, `date_to`, `project_id` |
| GET | `/api/v1/stats/cache-comparison` | 缓存命中 vs 未命中响应对比 | `date_from`, `date_to`, `project_id` |
| GET | `/api/v1/stats/insights` | 智能洞察（模型切换、缓存节省等） | `project_id` |
| GET | `/api/v1/stats/efficiency/export` | 导出效率报告 .xlsx | `date_from`, `date_to`, `project_id` |

**响应示例**：

```json
// GET /api/v1/sessions?page=1&size=20&type=coding
{
  "total": 156,
  "page": 1,
  "size": 20,
  "items": [
    {
      "id": 42,
      "session_id": "abc123...",
      "title": "帮我加一个校验接口",
      "session_type": "coding",
      "model": "claude-opus-4-8",
      "start_time": "2026-06-12T10:00:00",
      "duration_seconds": 1245,
      "turn_count": 8,
      "total_input_tokens": 45000,
      "total_output_tokens": 8200,
      "estimated_cost_usd": 0.85,
      "tags": ["重要"]
    }
  ]
}

// GET /api/v1/stats/daily?date=2026-06-12
{
  "date": "2026-06-12",
  "session_count": 6,
  "total_duration_seconds": 5400,
  "total_input_tokens": 320000,
  "total_output_tokens": 65000,
  "total_cost_usd": 5.20,
  "cache_hit_rate": 0.45,
  "type_breakdown": {
    "coding": 3, "debug": 1, "inquiry": 2
  }
}
```

---

## 九、技术选型

| 层 | 选型 | 说明 |
|----|------|------|
| 数据采集 | Python Hook（SessionStart + Stop） | — |
| 数据库 | MySQL 8.0 | — |
| 后端 API | Python FastAPI + SQLAlchemy + Pydantic | 与 Hook 同语言，复用工具模块 |
| 前端 | Vue 3 + Vite + Element Plus + ECharts | 独立新建项目 |

---

## 十、待确认事项

- [x] project 表需要，单项目设计
- [x] project-init 流程，大模型扫描项目结构自动入库
- [x] Skill 调用记录（session_skill 表）
- [x] 异常/错误追踪（session_event + session 汇总）
- [x] Compaction 事件记录（session_event）
- [x] 会话标签（session.tags JSON）
- [x] 文件变更汇总（session.files_* + file_changes_detail）
- [x] 中断/驳回统计（session_event + session 汇总）
- [x] turn 表记录工具概况（不细化到每次调用）
- [x] transcript_path：仅存路径，不存对话内容
- [x] model_price 字典表（模型单价）
- [x] 后端技术栈选择：Java（现有）还是 Python FastAPI？
- [x] Web 看板：不复用现有前端，独立新建（React 或 Vue 3，待定）
- [x] Hook 超时时间是否需要调整？

---

## 十一、开发分期计划

### Phase 1：基础设施

| 任务 | 产出 |
|------|------|
| MySQL 建库建表 | `schema.sql`（7 张表） |
| `.env` 配置文件 | `DB_HOST/PORT/USER/PASSWORD/NAME` |
| Python 依赖安装 | `pymysql`、`python-dotenv` |
| `db_utils.py` 公共模块 | 连接/查询/插入 封装 |
| `model_price` 种子数据 | 当前模型价格 INSERT SQL |

**里程碑**：MySQL 可连接，表结构就绪。

### Phase 2：数据采集（核心）

| 任务 | 产出 |
|------|------|
| `session-start.py` Hook | 项目检测 + 写 session(pending) + 异步 init |
| `session-stop.py` Hook | 解析 transcript + 写 turn/skill/event + 汇总 + 标签 |
| 异常降级 | DB 超时 → fallback.jsonl → 重试恢复 |
| 集成测试 | 完整跑一遍对话，验证 DB 数据正确 |

**里程碑**：一次对话结束，数据库里能看到完整的 session/turn/skill/event。

### Phase 3：Web API

| 任务 | 产出 |
|------|------|
| 后端项目搭建 | FastAPI 工程 + SQLAlchemy + Pydantic |
| 基础 CRUD API | 项目/会话/turn/skill/event 的查询接口 |
| 统计聚合 API | 每日概览 + 每日汇总 + 趋势 + 按类型/模型/工具统计 |
| 明细列表 API | Skill 列表 + 事件日志 + 模型记录 + 文件变更 |
| Swagger 文档 | FastAPI 自动生成 |

**里程碑**：Postman 能调通所有 REST 接口。

### Phase 4：Web 前端

| 任务 | 产出 |
|------|------|
| 项目搭建 | Vue 3 + Vite + Element Plus + ECharts |
| 仪表盘 | 今日概览卡片 + 核心图表 |
| 项目管理 + 会话管理 | 项目列表 + 会话列表(分页/筛选) + 会话详情(轮次/Skill/事件) |
| 明细列表页面 | Skill 列表 + 事件日志 + 模型记录 + 文件变更记录 |
| 数据分析页面 | 趋势分析 + 效率报告 + 每日汇总 |
| 筛选与交互 | 按标签筛选、日期范围选择、导航路由 |

**里程碑**：看板可访问，数据可交互。

### Phase 5：增强（后期）

| 任务 | 说明 |
|------|------|
| 数据归档 | 按年归档，历史数据查询 |
| 标签扩展 | 用户手动追加标签，Web 端编辑 |
| 多项目支持 | 扩展为多项目看板 |
| 性能优化 | 大日期范围查询优化、索引调优 |

---

## 十二、Hook 脚本测试策略

### 12.1 本地单元测试

不需要启动 Claude Code，直接 pipe JSON 到脚本模拟 Hook 输入：

```bash
# 测试 SessionStart Hook
echo '{
  "session_id": "test-session-001",
  "model": "claude-sonnet-4-6",
  "source": "startup",
  "cwd": "D:/YonYouProject/c-pur-purauto-extend",
  "hook_event_name": "SessionStart",
  "permission_mode": "default",
  "transcript_path": "/tmp/test.jsonl"
}' | python .claude/hooks/session-start.py

# 测试 Stop Hook
echo '{
  "session_id": "test-session-001",
  "transcript_path": ".claude/sessions/test_transcript.jsonl",
  "cwd": "D:/YonYouProject/c-pur-purauto-extend",
  "hook_event_name": "Stop",
  "permission_mode": "default",
  "last_assistant_message": "已完成",
  "stop_hook_active": false
}' | python .claude/hooks/session-stop.py
```

### 12.2 测试 transcript 准备

准备一个最小 JSONL 测试文件（3~4 轮对话），覆盖：

- 普通 assistant 消息（含 usage 数据）
- 工具调用（Write / Bash / Skill）
- 工具失败（tool_result 含 error）
- 缓存命中的消息（cache_read > 0）
- 未完成的消息（stop_reason != end_turn，模拟打断）

### 12.3 验证清单

| 序号 | 验证项 | 预期结果 | 验证方式 |
|------|--------|---------|---------|
| 1 | 项目检测 | 已注册项目 → 跳过 init；新项目 → 插入 project | 查 project 表 |
| 2 | session 写入 | status=pending → Stop 后 → status=complete | 查 session 表 |
| 3 | token 统计 | total_input/output/cache 与 JSONL 累加一致 | 手动计算对比 |
| 4 | turn 写入 | 每轮一线，duration_ms/tokens 正确 | 对 JSONL 逐条校对 |
| 5 | 工具统计 | turn.tool_write/edit/bash 计数正确 | 对比 JSONL 中 tool_use |
| 6 | Skill 统计 | session_skill 中 name + count 正确 | 查表 |
| 7 | 事件记录 | 打断/失败/驳回 写入 session_event | 查表 |
| 8 | 标签生成 | tags 8 个维度自动生成 | 查 session.tags |
| 9 | 文件变更 | files_created/modified/deleted 汇总正确 | 对比 hook.log |
| 10 | 异常降级 | 关掉 MySQL → 写到 fallback.jsonl → 开 MySQL → 下次自动恢复 | 检查 fallback 文件 + DB 数据 |

### 12.4 异常场景测试

```bash
# 测试 DB 不可用
# 1. 停掉 MySQL 或改错 .env 密码
# 2. 执行 Hook → 预期：3 秒超时后写 fallback.jsonl，Hook 正常退出
# 3. 恢复 MySQL
# 4. 再次执行 Hook → 预期：检测到 fallback → 重试写 DB → 删除 fallback

# 测试大 transcript
# 用 50+ 轮次的真实 JSONL 测试解析性能和超时
```

### 12.5 集成测试

1. 真实对话一次（从启动到结束）
2. 检查 DB：session/turn/skill/event 数据完整
3. 检查日志：`.claude/hooks/logs/` 中无异常
4. 检查通知：notify.py 正常弹出

```bash
# 一键验证脚本
python .claude/hooks/test_all.py  # 跑完输出 ❌/✅ 清单
```
