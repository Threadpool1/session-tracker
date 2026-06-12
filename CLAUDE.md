# CLAUDE.md — Session Tracker 项目指南

> 会话可观测数据记录系统：记录 Claude Code 每次对话的可观测指标，MySQL 存储，Web 看板展示。
> 后续新开 Claude Code 窗口时，以此文件为项目上下文入口。

---

## 一、项目概述

**目标**：采集 Claude Code 对话的可观测数据（token、耗时、工具调用、Skill、事件），存入 MySQL，通过独立 Web 看板做数据分析和可视化。

**当前阶段**：需求分析与设计已完成，待开发。

**设计文档**（均在 `docs/`）：

| 文档                              | 内容                                                      |
| --------------------------------- | --------------------------------------------------------- |
| `session-observability-design.md` | 需求文档：数据模型、6 张表、Hook 流程、标签规则、API 设计 |
| `project-structure-design.md`     | 工程结构：后端 FastAPI、前端 Vue 3、Hook 脚本、Git 规范   |
| `ui-design-requirements.md`       | UI 需求：12 页布局、中英切换、深浅主题、颜色系统          |
| `api-reference.md`                | API 参考：31 个端点，含请求/响应示例                      |
| `frontend-component-structure.md` | 组件结构：37 个 Vue 组件，含树形嵌套和 Props              |
| `ui-html/`                        | UI 原型：12 个页面的 HTML 设计稿                          |

---

## 二、技术栈（已确认）

| 层       | 选型                                                   |
| -------- | ------------------------------------------------------ |
| 数据采集 | Python 3 + pymysql（Hook 脚本）                        |
| 数据库   | MySQL 8.0                                              |
| 后端 API | Python FastAPI + SQLAlchemy + Pydantic + Alembic       |
| 前端     | Vue 3 + Vite + Element Plus + ECharts + vue-i18n       |
| 项目仓库 | 独立 Git 仓库 `session-tracker/`（不放在 Java 工程里） |
| 项目管理 | Git Flow：master → dev → feat/fix/refactor             |

---

## 三、数据模型（6 张表）

```
project ──1:N── session ──1:N── turn
                │
      ┌─────────┼─────────┐
      │         │         │
session_skill   tags    session_event
```

- **project**：项目信息 + 工作区分类（project/workspace/folder）
- **model_price**：模型 token 单价字典表（价格变更新增行，保留历史）
- **session**：对话会话主表，含 token 汇总、工具统计、标签、文件变更、事件计数
- **turn**：每轮模型响应，含 token、缓存命中、工具类型计数
- **session_skill**：Skill 调用次数统计
- **session_event**：关键事件日志（compaction/tool_error/interruption/permission_deny）

---

## 四、已有 Hook 脚本

以下 Hook 已部署在 `.claude/hooks/`：

| 脚本                         | 类型        | 功能                                                 |
| ---------------------------- | ----------- | ---------------------------------------------------- |
| `pre-block-dangerous-cmd.py` | PreToolUse  | 拦截危险 Bash 命令                                   |
| `post-auto-format.py`        | PostToolUse | 写入/编辑后自动格式化（Java/prettier、Python/black） |
| `post-write-hello.py`        | PostToolUse | 记录所有文件操作到 `.claude/hooks/logs/` 按日日志    |
| `notify.py`                  | 通用工具    | Windows 11 系统通知（气球弹窗），供其他 Hook 调用    |

**settings.json 已配置**：

- PreToolUse: Bash → `pre-block-dangerous-cmd.py`（timeout: 5s）
- PostToolUse: Write|Edit → `post-auto-format.py`
- PostToolUse: Write|Edit|NotebookEdit|Bash → `post-write-hello.py`

---

## 五、待开发：数据采集 Hook（Phase 2）

需要新建 3 个文件：

### 5.1 `db_utils.py`（数据库公共模块）

```python
# 提供：
get_connection()           # MySQL 连接（从 .env 读配置，3s 超时）
execute_with_fallback()    # 执行 SQL，失败写 fallback.jsonl
retry_fallback()           # 下次触发时重试恢复
find_or_create_project()   # 检测项目是否存在，不存在则异步 init
parse_transcript()         # 解析 JSONL → 结构化数据
```

### 5.2 `session-start.py`（SessionStart Hook）

```
stdin: {session_id, model, source, cwd, transcript_path, ...}
→ 检测 project（同步 < 50ms）
→ 未注册 → 异步 Init（扫描目录/Git/构建文件，2~10s）
→ INSERT session（status='pending'）
→ 超时 5s
```

### 5.3 `session-stop.py`（Stop Hook）

```
stdin: {session_id, transcript_path, cwd, last_assistant_message, ...}
→ 解析 transcript JSONL → token 统计、工具计数、Skill、事件
→ UPDATE session（status='complete' + 所有汇总字段）
→ INSERT turn（每轮一条，含 tool_write/edit/bash/read 计数）
→ INSERT session_skill（按 skill_name 分组）
→ INSERT session_event（compaction/error/interrupt/deny）
→ 自动生成 8 维标签 → session.tags
→ 超时 10s
```

---

## 六、8 维自动标签

Stop Hook 写入 session 时自动生成：

```
model:opus|sonnet|haiku    source:startup|compact|resume
type:coding|debug|report|metadata_query|api_integration|config|inquiry|other
thinking:on|off    cache:hit|miss    interrupt:yes|no
scale:S(1-3轮)|M(4-10轮)|L(11+轮)    cost:low(<$0.5)|mid($0.5-3)|high(>$3)
```

---

## 七、会话类型判定（优先级从高到低）

```
1. 触发 report-sqlgen skill       → report
2. 触发 metadata-info skill       → metadata_query
3. 触发 openapi-integration skill → api_integration
4. 修改 .claude/ 配置文件          → config
5. 首条消息含 bug/错误/异常/修复    → debug
6. 首条消息含 实现/开发/新增/创建    → coding
7. 首条消息含 查找/搜索/在哪/解释    → inquiry
8. 默认                            → other
```

---

## 八、关键设计决策

| 决策         | 选择             | 原因                                       |
| ------------ | ---------------- | ------------------------------------------ |
| 后端语言     | Python FastAPI   | 与 Hook 同语言，共享工具模块               |
| 前端框架     | Vue 3            | 现有经验，不用新学                         |
| 数据采集方式 | Hook 直连 MySQL  | 频率低、操作简单，不需要 MCP Server        |
| 工具明细粒度 | turn 表聚合计数  | 不记录每次调用详情，只要概况               |
| 异步策略     | Popen pythonw    | 耗时操作不阻塞 Claude 响应                 |
| 数据一致性   | 两阶段写入       | SessionStart 设 pending，Stop 设 complete  |
| 异常降级     | 三级 fallback    | DB 不可用 → 写本地 JSONL → 事后恢复        |
| 缓存策略     | 项目 Init 走异步 | 扫描 2~10s 不能同步卡 Hook                 |
| UI 语言      | 中/English 切换  | vue-i18n，localStorage 持久化              |
| UI 主题      | 浅色/深色切换    | Element Plus CSS 变量，localStorage 持久化 |
| 导入导出     | Excel .xlsx      | openpyxl 库                                |
| 数据保留     | 按年归档         | 看板默认展示当年                           |

---

## 九、文件结构速查

```
session-tracker/                    ← 独立 Git 仓库
├── backend/                        ← FastAPI
│   ├── app/
│   │   ├── api/                    ← 路由（projects/sessions/turns/skills/events/models/files/stats）
│   │   ├── models/                 ← SQLAlchemy ORM
│   │   ├── schemas/                ← Pydantic
│   │   ├── services/               ← 业务逻辑 + 标签生成
│   │   └── core/                   ← config/database/dependencies
│   ├── migrations/                 ← Alembic
│   └── requirements.txt
│
├── frontend/                       ← Vue 3
│   ├── src/
│   │   ├── views/                  ← 12 个页面
│   │   ├── components/             ← common/charts/session/layout
│   │   ├── api/                    ← Axios 封装
│   │   ├── router/                 ← 路由（菜单自动生成）
│   │   ├── stores/                 ← Pinia
│   │   ├── locales/                ← zh-CN.json + en.json
│   │   └── styles/                 ← light.css + dark.css
│   └── vite.config.js
│
├── hooks/                          ← Hook 脚本源文件（部署到 .claude/hooks/）
│   ├── session-start.py            ← 待开发
│   ├── session-stop.py             ← 待开发
│   ├── db_utils.py                 ← 待开发
│   └── test_all.py                 ← 集成测试
│
├── .claude/                        ← Claude Code 运行时配置
│   ├── hooks/                      ← 已部署的 Hook 脚本
│   │   ├── pre-block-dangerous-cmd.py
│   │   ├── post-auto-format.py
│   │   ├── post-write-hello.py
│   │   └── notify.py
│   ├── settings.json
│   └── settings.local.json
│
└── docs/                           ← 设计文档（5 份 + UI 原型）
```

---

## 十、开发分期

| Phase | 内容                                                             | 状态   |
| ----- | ---------------------------------------------------------------- | ------ |
| 1     | 基础设施：schema.sql + .env + db_utils.py + model_price 种子数据 | 待开发 |
| 2     | 数据采集：session-start.py + session-stop.py + 异常降级          | 待开发 |
| 3     | Web API：FastAPI 31 个端点 + Swagger                             | 待开发 |
| 4     | Web 前端：Vue 3 12 页 + 37 组件                                  | 待开发 |
| 5     | 增强：数据归档 + 标签扩展 + 多项目支持                           | 后期   |

---

## 十一、开发约定

### Git 提交规范

```
feat(api): 描述    fix(hook): 描述    refactor(hook): 描述
docs: 描述         chore: 描述         test: 描述

scope: hook / api / web / db / docs
```

### 分支策略

```
master → dev → feat/xxx / fix/xxx / refactor/xxx
```

### 数据库变更

```bash
# 修改 SQLAlchemy 模型后
alembic revision --autogenerate -m "描述变更"
# 人工审核生成 SQL → 确认无误后
alembic upgrade head
```

### 新增页面流程

```
后端：models/ → schemas/ → services/ → api/ → main.py 注册路由
前端：api/ 加接口 → views/ 加页面 → router/ 加路由 → SideMenu 自动渲染
```

---

## 十二、待办（下次开发时优先处理）

1. 生成 `schema.sql`（6 张表 DDL）
2. 创建 `db_utils.py`
3. 创建 `session-start.py`
4. 创建 `session-stop.py`（需准备测试 transcript JSONL）
5. 配置 `.env`
6. 初始化 FastAPI 项目
7. 初始化 Vue 3 项目
8. 补充 model_price 种子数据
