# Session Tracker 执行计划

> 基于 5 份设计文档生成 | 最后更新：2026-06-12

## 开发纪律（全程遵守）

1. 前端页面必须参照 `docs/ui-html/` 中的 HTML 原型开发，页面样式不要改动
2. 严格按计划执行，不扩散多余功能
3. `docs/session-observability-design.md` 是需求规格的唯一权威来源，有争议先提问
4. 修改数据模型时，同步更新 `api-reference.md` 和 `frontend-component-structure.md`

---

## Phase 1：基础设施

### 1.1 创建 `.env` 配置文件

- **文件**：`.env`、`.env.example`
- **内容**：`DB_HOST/PORT/USER/PASSWORD/NAME`，参考 `project-structure-design.md` §6.3

### 1.2 生成 `schema.sql`

- **文件**：`backend/schema.sql`
- **内容**：6 张表 DDL（project, model_price, session, turn, session_skill, session_event）
- **依据**：`session-observability-design.md` §二（表结构），含所有字段、索引、外键
- **注意**：
  - session 表初始不含 `tags` 字段（Phase 3 通过 Alembic 迁移新增）
  - 使用 InnoDB，CHARSET utf8mb4
  - `estimated_cost_usd` 公式使用修正后的版本（`input_tokens - cache_read_tokens`）

### 1.3 创建 `db_utils.py`

- **文件**：`hooks/db_utils.py`
- **函数**：`get_connection()`, `execute_with_fallback()`, `retry_fallback()`, `find_or_create_project()`, `parse_transcript()`
- **依据**：`session-observability-design.md` §五（数据采集流程）、§六（性能设计/异常降级）
- **要点**：DB 连接 3s 超时，失败写 `fallback.jsonl`

### 1.4 model_price 种子数据

- **文件**：`backend/seed_model_price.sql` 或 data migration
- **数据**：当前 Claude 模型价格（opus/sonnet/haiku 的 input/output/cache_read 价格）
- **依据**：`session-observability-design.md` §2.2

### 1.5 安装 Python 依赖

- `pip install pymysql python-dotenv`

**Phase 1 里程碑**：MySQL 可连接，6 张表就绪，种子数据可查询。

---

## Phase 2：数据采集

### 2.1 创建 `session-start.py`

- **文件**：`hooks/session-start.py`
- **逻辑**：
  1. 读取 stdin JSON（session_id, model, source, cwd, transcript_path）
  2. 查 project 表是否已注册（同步 < 50ms）
  3. 未注册 → Popen pythonw 异步执行 Init（扫描 Git/构建文件，2~10s）
  4. INSERT session（基础字段，status='pending'）
  5. 超时 5s
- **依据**：`session-observability-design.md` §5.2、§三（工作区分类）
- **注册 Hook**：在 `.claude/settings.json` 添加 SessionStart hook 配置

### 2.2 创建 `session-stop.py`

- **文件**：`hooks/session-stop.py`
- **逻辑**：
  1. 读取 stdin JSON（session_id, transcript_path, cwd, last_assistant_message）
  2. 调用 `db_utils.parse_transcript()` 解析 JSONL
  3. UPDATE session（status='complete' + token汇总 + 工具计数 + 文件变更汇总）
  4. INSERT turn（每轮一条）
  5. INSERT session_skill（按 skill_name 分组）
  6. INSERT session_event（interruption/tool_error/permission_deny）
  7. 调用 `generate_tags()` 生成 8 维标签
  8. UPDATE project.last_session_at
  9. 超时 10s
- **依据**：`session-observability-design.md` §5.3、§5.5（标签）
- **关键修复**：中断检测只对 `stop_sequence/max_tokens/refusal` 计数（不含 tool_use）
- **注册 Hook**：在 `.claude/settings.json` 添加 Stop hook 配置

### 2.3 异常降级

- 3s 内连不上 MySQL → 写 `fallback.jsonl`
- 下次 Hook 触发时检测 fallback → 重试写入 DB → 成功则删除
- **依据**：`session-observability-design.md` §6.7

### 2.4 集成测试

- 准备测试 transcript JSONL（覆盖 tool_use、tool_error、interruption、cache hit）
- `echo '...' | python hooks/session-start.py` → 验证 DB
- `echo '...' | python hooks/session-stop.py` → 验证 DB 数据完整
- 验证清单：`session-observability-design.md` §12.3（10 项）

**Phase 2 里程碑**：真实对话一次，数据库里完整的 session/turn/skill/event 数据。

---

## Phase 3：Web API（FastAPI 后端）

### 3.1 项目搭建

- **目录**：`backend/`
- 初始化 FastAPI 工程：`app/main.py`, `app/core/config.py`, `app/core/database.py`, `app/core/dependencies.py`
- 配置 Alembic：`alembic init`，生成初始迁移
- `requirements.txt`：fastapi, uvicorn, sqlalchemy, pymysql, alembic, pydantic, pydantic-settings, python-dotenv, openpyxl
- **依据**：`project-structure-design.md` §二

### 3.2 SQLAlchemy 模型（6 个文件）

- **文件**：`app/models/project.py`, `session.py`, `turn.py`, `session_skill.py`, `session_event.py`, `model_price.py`
- **依据**：`session-observability-design.md` §二（表结构）+ `project-structure-design.md` §2.1

### 3.3 Pydantic Schemas（8+ 文件）

- **文件**：`app/schemas/project.py`, `session.py`, `turn.py`, `skill.py`, `event.py`, `stats.py`, `model_price.py`, `common.py`
- **依据**：`api-reference.md` 各端点请求/响应 JSON 结构

### 3.4 API 路由（8 个模块，35 个端点）

按 `api-reference.md` 逐模块实现：

| 模块           | 文件                                          | 端点数 | 依据             |
| -------------- | --------------------------------------------- | ------ | ---------------- |
| Projects       | `app/api/projects.py`                         | 5      | api-ref §1       |
| Sessions       | `app/api/sessions.py`                         | 2      | api-ref §2       |
| Turns + 子资源 | `app/api/turns.py`                            | 4      | api-ref §3.1-3.4 |
| Skills         | `app/api/skills.py`                           | 3      | api-ref §4       |
| Events         | `app/api/events.py`                           | 2      | api-ref §5       |
| Models         | `app/api/models_stats.py` + `model_prices.py` | 8      | api-ref §6       |
| Files          | `app/api/files.py`                            | 2      | api-ref §7       |
| Stats          | `app/api/stats.py`                            | 9      | api-ref §8       |

**注意**：新增的 3 个端点（sessions/{id}/skills, /events, /file-changes）必须实现。

### 3.5 Services（4 个文件）

- **文件**：`app/services/project_service.py`, `session_service.py`, `stats_service.py`, `tag_service.py`
- tag_service.py 实现 8 维标签自动生成逻辑（`session-observability-design.md` §5.5）

### 3.6 主入口注册

- `app/main.py`：include_router 注册所有模块，CORS 配置，前缀 `/api/v1`
- Swagger 文档自动生成：`http://localhost:8000/docs`

### 3.7 Alembic 迁移

- 初始迁移：5 张表（不含 model_price 和 tags）
- 002 迁移：新增 model_price 表
- 003 迁移：session 加 tags 字段

**Phase 3 里程碑**：Swagger 文档可访问，Postman 调通全部 35 个端点。

---

## Phase 4：Web 前端（Vue 3）

### 4.1 项目搭建

- **目录**：`frontend/`
- `npm create vite@latest frontend -- --template vue`
- 安装依赖：vue-router, pinia, element-plus, echarts, vue-echarts, axios, dayjs, vue-i18n
- 配置 vite.config.js（proxy `/api` → `localhost:8000`）
- **依据**：`project-structure-design.md` §三

### 4.2 全局 Shell（8 个组件）

- `AppLayout.vue`, `TopNavBar.vue`, `SideNavBar.vue`, `SideMenuItem.vue`, `PageHeader.vue`, `ProjectSelector.vue`, `ThemeToggle.vue`, `LangToggle.vue`
- 深浅主题切换、中/English 切换
- **依据**：`frontend-component-structure.md` §一、`ui-design-requirements.md` §八/§九

### 4.3 公共组件（10 个）

- `StatCard`, `DataTable`, `Pagination`, `DateRangePicker`, `TagFilter`, `SearchInput`, `TagBadge`, `EmptyState`, `ConfirmDialog`, `Skeleton`
- **依据**：`frontend-component-structure.md` §二

### 4.4 图表组件（4 个）

- `StackedBarChart`, `PieChart`, `LineChart`, `ProgressBar`
- 封装 ECharts 配置
- **依据**：`frontend-component-structure.md` §二、`ui-design-requirements.md` §五

### 4.5 12 个页面开发

**开发顺序按优先级**（`ui-design-requirements.md` §七）：

**P0（核心旅程）**：
| # | 页面 | 文件 | UI 原型 |
|---|------|------|---------|
| 1 | 仪表盘 | `views/Dashboard.vue` | `ui-html/2、仪表盘/code.html` |
| 2 | 会话列表 | `views/session/SessionList.vue` | `ui-html/3、会话列表/code.html` |
| 3 | 会话详情 | `views/session/SessionDetail.vue` | `ui-html/4、会话详情/code.html` |

**P1（数据分析）**：
| 4 | 趋势分析 | `views/TrendAnalysis.vue` | `ui-html/11、趋势分析/code.html` |
| 5 | 效率报告 | `views/EfficiencyReport.vue` | `ui-html/12、效率报告/code.html` |
| 6 | 每日汇总 | `views/DailySummary.vue` | `ui-html/9、每日汇总/code.html` |

**P2（管理功能）**：
| 7 | 项目列表 | `views/ProjectList.vue` | `ui-html/1、项目列表/code.html` |
| 8 | 模型使用记录 | `views/ModelRecord.vue` | `ui-html/7、模型使用记录/code.html` |
| 9 | 模型单价管理 | `views/ModelPriceManage.vue` | `ui-html/10、模型单价管理/code.html` |

**P3（辅助查询）**：
| 10 | Skill 列表 | `views/SkillList.vue` | `ui-html/5、skills列表/code.html` |
| 11 | 事件日志 | `views/EventLog.vue` | `ui-html/6、事件日志/code.html` |
| 12 | 文件变更 | `views/FileChanges.vue` | `ui-html/8、文件变更记录/code.html` |

**每页开发流程**：

1. 打开 `docs/ui-html/` 对应目录的 `code.html` 和 `screen.png` 作为视觉参考
2. 按 `frontend-component-structure.md` 对应页面的组件树拆分子组件
3. 按 `api-reference.md` 对应端点接入数据
4. 页面样式与 UI 原型保持一致，不要自由发挥

### 4.6 路由 + 菜单

- `router/index.js`：12 条路由，meta 含 title/icon/menu 分组
- SideNavBar 自动从 routes 提取渲染菜单
- **依据**：`frontend-component-structure.md` §六

### 4.7 API 封装（7 个文件）

- `api/index.js`（Axios 实例 + 拦截器）
- `api/projects.js`, `sessions.js`, `skills.js`, `events.js`, `models.js`, `files.js`, `stats.js`

### 4.8 国际化 + 主题

- `locales/zh-CN.json` + `en.json`（文案对照表见 `ui-design-requirements.md` §八）
- `styles/light.css` + `dark.css`（色板见 `ui-design-requirements.md` §九）

**Phase 4 里程碑**：`npm run dev` → 全部 12 页可访问、可交互。

---

## Phase 5：增强（后期，暂不实施）

- 数据按年归档
- 用户手动追加标签
- 多项目看板支持
- 大日期范围查询性能优化

---

## 验证方式

- **Phase 1**：`mysql -e "SHOW TABLES"` → 6 张表，`SELECT * FROM model_price` 有数据
- **Phase 2**：`python hooks/test_all.py` → 10 项验证全部通过
- **Phase 3**：`curl http://localhost:8000/docs` → Swagger 可访问，35 个端点逐个调通
- **Phase 4**：浏览器访问 `localhost:5173` → 与 `docs/ui-html/screen.png` 截图对比，布局样式一致
