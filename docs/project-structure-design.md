# 项目结构设计

> 状态：设计 | 最后更新：2026-06-12
>
> 会话可观测数据记录系统的代码组织结构，区分前端、后端、Hook 采集三层。

---

## 一、总览

```
session-tracker/                     ← 新项目根目录（独立于现有 Java 工程）
│
├── backend/                         ← Python FastAPI 后端
│   ├── app/
│   │   ├── api/                     ← 路由层
│   │   ├── models/                  ← SQLAlchemy 模型
│   │   ├── schemas/                 ← Pydantic 请求/响应模型
│   │   ├── services/                ← 业务逻辑
│   │   ├── core/                    ← 配置、数据库连接、依赖注入
│   │   └── main.py                  ← 应用入口
│   ├── migrations/                  ← Alembic 数据库迁移
│   ├── tests/
│   ├── requirements.txt
│   └── .env
│
├── frontend/                        ← Vue 3 前端
│   ├── src/
│   │   ├── views/                   ← 页面
│   │   ├── components/              ← 公共组件
│   │   ├── api/                     ← Axios 请求封装
│   │   ├── router/                  ← Vue Router
│   │   ├── stores/                  ← Pinia 状态管理
│   │   ├── utils/                   ← 工具函数
│   │   ├── App.vue
│   │   └── main.js
│   ├── public/
│   ├── package.json
│   └── vite.config.js
│
├── hooks/                           ← 数据采集 Hook 脚本（与 .claude/hooks/ 对应）
│   ├── session-start.py
│   ├── session-stop.py
│   ├── db_utils.py                  ← 数据库公共模块（复用）
│   ├── notify.py
│   └── test_all.py
│
├── docs/                            ← 项目文档
│   └── session-observability-design.md
│
├── .env                             ← 全局环境变量
└── README.md
```

---

## 二、后端结构（Python FastAPI）

### 2.1 目录说明

```
backend/
├── app/
│   ├── main.py                      ← FastAPI 实例 + 路由注册 + 中间件
│   │
│   ├── core/
│   │   ├── config.py                ← Settings 类（读取 .env）
│   │   ├── database.py              ← SQLAlchemy engine + SessionLocal
│   │   └── dependencies.py          ← get_db() 等依赖注入
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── projects.py              ← /api/v1/projects
│   │   ├── sessions.py              ← /api/v1/sessions
│   │   ├── turns.py                 ← /api/v1/sessions/{id}/turns
│   │   ├── skills.py               ← /api/v1/skills
│   │   ├── events.py               ← /api/v1/events
│   │   ├── models_stats.py          ← /api/v1/models/stats
│   │   ├── model_prices.py           ← /api/v1/models/prices CRUD + import/export
│   │   ├── files.py                 ← /api/v1/files/summary
│   │   └── stats.py                ← /api/v1/stats/*
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── project.py               ← Project ORM
│   │   ├── session.py               ← Session ORM
│   │   ├── turn.py                  ← Turn ORM
│   │   ├── session_skill.py         ← SessionSkill ORM
│   │   ├── session_event.py         ← SessionEvent ORM
│   │   └── model_price.py           ← ModelPrice ORM
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── project.py               ← ProjectCreate/Read/Update
│   │   ├── session.py               ← SessionRead/List/SearchParams
│   │   ├── turn.py                  ← TurnRead
│   │   ├── skill.py                 ← SkillSummary
│   │   ├── event.py                 ← EventRead
│   │   ├── stats.py                ← DailyStats/TrendPoint/TypeBreakdown
│   │   ├── model_price.py           ← ModelPriceCreate/Read/Update/Import
│   │   ├── common.py               ← Pagination/Response wrapper
│   │
│   └── services/
│       ├── __init__.py
│       ├── project_service.py
│       ├── session_service.py
│       ├── stats_service.py
│       └── tag_service.py           ← 标签自动生成逻辑
│
├── migrations/                      ← Alembic 自动生成
│   ├── versions/
│   ├── env.py
│   └── alembic.ini
│
├── tests/
│   ├── test_api_sessions.py
│   ├── test_api_stats.py
│   └── conftest.py                  ← 测试 DB fixture
│
├── requirements.txt
├── .env.example
└── README.md
```

### 2.2 关键依赖

```
fastapi>=0.110
uvicorn[standard]>=0.29
sqlalchemy>=2.0
pymysql>=1.1
alembic>=1.13
pydantic>=2.0
pydantic-settings>=2.0
python-dotenv>=1.0
openpyxl>=3.1
```

### 2.3 启动方式

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Swagger 文档：http://localhost:8000/docs
```

---

## 三、前端结构（Vue 3）

### 3.1 目录说明

```
frontend/
├── src/
│   ├── main.js                      ← 应用入口，注册插件
│   ├── App.vue                      ← 根组件 + 布局壳
│   │
│   ├── router/
│   │   └── index.js                 ← 路由定义
│   │       /                        → Dashboard
│   │       /projects                → 项目列表
│   │       /sessions                → 会话列表
│   │       /sessions/:id            → 会话详情
│   │       /skills                  → Skill 列表
│   │       /events                  → 事件日志
│   │       /models                  → 模型记录
│   │       /models/prices            → 模型单价管理
│   │       /files                   → 文件变更记录
│   │       /trends                  → 趋势分析
│   │       /efficiency              → 效率报告
│   │       /daily-summary           → 每日汇总
│   │
│   ├── views/
│   │   ├── Dashboard.vue            ← 仪表盘（今日概览 + 核心图表）
│   │   ├── ProjectList.vue          ← 项目管理
│   │   ├── session/
│   │   │   ├── SessionList.vue      ← 会话列表（分页/筛选）
│   │   │   └── SessionDetail.vue    ← 会话详情（轮次/Skill/事件）
│   │   ├── SkillList.vue            ← Skill 使用统计
│   │   ├── EventLog.vue             ← 全局事件日志
│   │   ├── ModelRecord.vue          ← 模型使用记录
│   │   ├── ModelPriceManage.vue     ← 模型单价管理（表格+增删改+导入导出）
│   │   ├── FileChanges.vue          ← 文件变更汇总
│   │   ├── DailySummary.vue         ← 每日汇总表
│   │   ├── TrendAnalysis.vue        ← 趋势分析
│   │   └── EfficiencyReport.vue     ← 效率报告
│   │
│   ├── components/
│   │   ├── layout/
│   │   │   ├── AppLayout.vue        ← 主布局（侧边栏 + 顶栏 + 内容区）
│   │   │   ├── SideMenu.vue         ← 侧边导航菜单
│   │   │   └── PageHeader.vue       ← 页面标题栏
│   │   ├── common/
│   │   │   ├── Pagination.vue       ← 分页组件
│   │   │   ├── DateRangePicker.vue  ← 日期范围选择
│   │   │   ├── TagFilter.vue        ← 标签筛选器
│   │   │   ├── StatCard.vue         ← 统计卡片
│   │   │   └── DataTable.vue        ← 通用数据表格
│   │   ├── charts/
│   │   │   ├── TokenBarChart.vue    ← Token 消耗柱状图
│   │   │   ├── TypePieChart.vue     ← 会话类型饼图
│   │   │   ├── TrendLineChart.vue   ← 趋势折线图
│   │   │   └── ToolDistChart.vue    ← 工具调用分布图
│   │   └── session/
│   │       ├── TurnTimeline.vue     ← 轮次时间线
│   │       ├── SkillTagList.vue     ← Skill 标签列表
│   │       └── EventList.vue        ← 事件列表
│   │
│   ├── api/
│   │   ├── index.js                 ← Axios 实例 + 拦截器
│   │   ├── projects.js             ← 项目相关接口
│   │   ├── sessions.js             ← 会话相关接口
│   │   ├── skills.js               ← Skill 相关接口
│   │   ├── events.js               ← 事件相关接口
│   │   ├── models.js               ← 模型统计 + 单价管理接口
│   │   ├── files.js                ← 文件变更接口
│   │   └── stats.js                ← 统计相关接口
│   │
│   ├── stores/
│   │   ├── app.js                   ← 全局状态（侧边栏折叠、加载状态）
│   │   └── filter.js               ← 筛选条件状态（跨页面保持）
│   │
│   └── utils/
│       ├── format.js                ← 日期/数字格式化
│       ├── tag.js                   ← 标签解析（前缀拆分为分组）
│       └── constants.js             ← session_type 中文映射等常量

├── locales/                     ← 国际化翻译文件
│   ├── zh-CN.json
│   └── en.json
│
├── styles/                       ← 主题样式变量
│   ├── light.css
│   └── dark.css
│
├── public/
│   └── favicon.ico
│
├── index.html
├── vite.config.js                   ← 代理 /api → localhost:8000
├── package.json
└── .env
```

### 3.2 关键依赖

```json
{
  "dependencies": {
    "vue": "^3.4",
    "vue-router": "^4.3",
    "pinia": "^2.1",
    "element-plus": "^2.7",
    "echarts": "^5.5",
    "vue-echarts": "^6.7",
    "axios": "^1.7",
    "dayjs": "^1.11"
  },
  "devDependencies": {
    "vite": "^5.4",
    "@vitejs/plugin-vue": "^5.0"
  }
}
```

### 3.3 启动方式

```bash
cd frontend
npm install
npm run dev

# 开发服务器：http://localhost:5173
# 构建：npm run build → dist/
```

### 3.4 核心布局

```
┌─────────────────────────────────────────────────┐
│  TopBar：Logo + 项目名称                         │
├──────────┬──────────────────────────────────────┤
│          │                                      │
│  Sidebar │  Content Area（Router View）          │
│          │                                      │
│  仪表盘   │  ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐   │
│  项目管理  │  │卡片1 │ │卡片2 │ │卡片3 │ │卡片4 │   │
│  会话管理  │  └─────┘ └─────┘ └─────┘ └─────┘   │
│  Skill    │  ┌──────────────┐ ┌──────────────┐  │
│  事件日志  │  │   图表区域    │ │   图表区域    │  │
│  模型记录  │  └──────────────┘ └──────────────┘  │
│  文件变更  │                                      │
│  趋势分析  │                                      │
│  效率报告  │                                      │
│  每日汇总  │                                      │
│          │                                      │
└──────────┴──────────────────────────────────────┘
```

---

## 四、Hook 脚本结构

Hook 脚本部署在 `{项目根目录}/.claude/hooks/`，与数据采集相关的三个核心脚本：

```
.claude/hooks/
├── session-start.py     ← SessionStart Hook（Phase 1 写入）
├── session-stop.py      ← Stop Hook（Phase 2 补全）
├── db_utils.py          ← 数据库公共模块（连接、查询、fallback）
├── notify.py            ← 系统通知（已实现）
├── post-write-hello.py  ← 文件操作日志（已实现，可复用）
└── test_all.py          ← 集成测试脚本
```

`db_utils.py` 公共模块职责：
- `get_connection()` — 创建 MySQL 连接（从 .env 读取配置）
- `execute_with_fallback(sql, params)` — 执行 SQL，失败时走 fallback
- `retry_fallback()` — 重试恢复 fallback 数据
- `find_or_create_project(cwd)` — 项目检测 + 创建
- `parse_transcript(jsonl_path)` — 解析 JSONL 返回结构化数据

---

## 五、技术栈总览

| 层 | 技术 | 路径 |
|----|------|------|
| 数据采集 | Python 3 + pymysql | `.claude/hooks/` |
| 后端 API | Python FastAPI + SQLAlchemy + Pydantic | `backend/` |
| 数据库 | MySQL 8.0 | — |
| 前端 | Vue 3 + Vite + Element Plus + ECharts | `frontend/` |
| 文档 | Markdown | `docs/` |

---

## 六、可迁移、可升级、可扩展设计

### 6.1 数据库迁移（Alembic）

所有表结构变更通过 Alembic 管理，不直接手写 DDL：

```
backend/
├── alembic.ini
├── migrations/
│   ├── env.py                       ← 自动读取 SQLAlchemy 模型生成迁移
│   └── versions/
│       ├── 001_init.sql              ← 初始 6 张表
│       ├── 002_add_model_price.sql   ← 新增模型单价表
│       └── 003_add_session_tags.sql  ← session 加 tags 字段
```

**操作流程**：

```bash
# 修改 SQLAlchemy 模型后，自动生成迁移文件
cd backend
alembic revision --autogenerate -m "描述这次变更"

# 人工审核生成的 SQL（关键！不能全信自动生成）
# 审查 indexes, FK, default values 是否正确

# 执行迁移
alembic upgrade head

# 回滚（必要时）
alembic downgrade -1
```

**原则**：
- 每次表结构变更 = 一次 migration，版本号连续
- 迁移文件提交到 Git，团队共享
- 生产环境迁移前先在本地验证

### 6.2 API 版本化

URL 前缀 `/api/v1/` 预留版本空间：

```
后端路由注册：
  /api/v1/projects       → v1_router
  /api/v1/sessions       → v1_router
  /api/v1/stats/*        → v1_router

未来升级：
  /api/v2/sessions       → v2_router（不破坏 v1）
```

FastAPI 实现方式：

```python
# app/main.py
from app.api.v1 import router as v1_router

app.include_router(v1_router, prefix="/api/v1")

# 未来新增 v2
# from app.api.v2 import router as v2_router
# app.include_router(v2_router, prefix="/api/v2")
```

### 6.3 配置管理（多环境）

```
session-tracker/
├── .env.example            ← 模板（提交 Git）
├── .env                    ← 本地开发（不提交）
├── .env.production         ← 生产环境（不提交）
```

后端读取：

```python
# app/core/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # 数据库
    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str = "root"
    db_password: str
    db_name: str = "claude_sessions"

    # 服务
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    debug: bool = False

    # CORS（前端地址）
    cors_origins: list[str] = ["http://localhost:5173"]

    class Config:
        env_file = ".env"

settings = Settings()
```

前端区分开发/生产：

```js
// vite.config.js
export default defineConfig({
  server: {
    proxy: {
      '/api': 'http://localhost:8000'   // 开发时代理
    }
  }
})

// .env.production
VITE_API_BASE_URL=https://your-domain.com/api/v1
```

### 6.4 新增功能的标准流程

以"新增模型单价管理"为例，需要改动的文件和顺序：

```
后端：5 步

1. models/model_price.py         ← 新增/修改 SQLAlchemy ORM
2. schemas/model_price.py         ← Pydantic 请求/响应模型
3. services/model_price_service.py ← 业务逻辑
4. api/model_prices.py            ← 路由注册
5. main.py                        ← include_router 注册新路由

→ alembic revision --autogenerate
→ alembic upgrade head

前端：4 步

1. api/models.js                  ← 新增接口方法（已有文件追加）
2. views/ModelPriceManage.vue     ← 新增页面组件
3. router/index.js                ← 添加路由 { path, component }
4. components/layout/SideMenu.vue ← 侧边栏新增菜单项
```

**核心原则**：每个功能独立在已有的对应目录下加文件，不破坏已有结构。

### 6.5 前端路由与菜单自动注册

路由集中在一个文件，菜单从路由配置自动生成，避免手动维护两份路径：

```js
// router/index.js
const routes = [
  {
    path: '/',
    name: 'Dashboard',
    component: () => import('@/views/Dashboard.vue'),
    meta: { title: '仪表盘', icon: 'DataBoard', menu: 'home' }
  },
  {
    path: '/models',
    name: 'ModelUsage',
    component: () => import('@/views/ModelRecord.vue'),
    meta: { title: '模型使用记录', icon: 'Cpu', menu: 'models' }
  },
  {
    path: '/models/prices',
    name: 'ModelPriceManage',
    component: () => import('@/views/ModelPriceManage.vue'),
    meta: { title: '模型单价管理', icon: 'Money', menu: 'models' }
  },
  // 新增页面 = 加一个路由对象
]
```

侧边栏从 `routes` 提取 `meta.menu` 分组和 `meta.title`、`meta.icon` 自动渲染，新增页面只需加路由，不需要改菜单组件。

### 6.6 组件复用约定

```
components/
├── common/          ← 跨页面通用组件（Pagination、StatCard、DataTable）
├── charts/          ← 图表组件（TokenBarChart、TrendLineChart）
├── session/         ← 会话模块专用组件（TurnTimeline、EventList）
└── layout/          ← 布局组件（AppLayout、SideMenu）

新增功能 = 先看 common/ 和 charts/ 有没有能复用的
       = 没有 → 按功能放在对应目录
```

### 6.7 依赖锁定

后端：

```
requirements.txt        ← 宽松版本（>=0.110）
requirements.lock.txt   ← 精确版本（==0.111.0），pip freeze 生成，用于生产部署
```

前端：

```
package.json            ← 声明依赖范围
package-lock.json       ← 精确锁定，提交到 Git，保证团队一致
```

### 6.8 部署结构

```
生产服务器：
/opt/session-tracker/
├── backend/
│   ├── app/            ← Python 源码
│   ├── requirements.lock.txt
│   └── .env.production
├── frontend/
│   └── dist/           ← npm run build 产物，由 Nginx 托管
├── .claude/hooks/      ← 软链接到项目文件夹
└── docs/
```

```nginx
# Nginx 配置（静态前端 + 反向代理 API）
server {
    listen 80;
    server_name tracker.your-domain.com;

    # 前端静态文件
    location / {
        root /opt/session-tracker/frontend/dist;
        try_files $uri /index.html;
    }

    # API 反向代理
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
    }
}
```

---

## 七、Git 版本控制

### 7.1 .gitignore

项目根目录 `.gitignore`，三层各自忽略：

```gitignore
# ──── Python（backend + hooks）────
__pycache__/
*.py[cod]
*.egg-info/
.venv/
venv/
*.egg

# ──── Node（frontend）────
node_modules/
dist/

# ──── 环境变量（含密钥，不能提交）────
.env
.env.local
.env.production

# ──── IDE ────
.vscode/settings.json
.idea/
*.swp
*.swo

# ──── OS ────
.DS_Store
Thumbs.db

# ──── 运行时数据 ────
.claude/sessions/fallback.jsonl
*.log
```

### 7.2 分支策略

```
master / main              ← 生产就绪，只接受 PR 合并
  └── dev                  ← 开发主线，日常开发在这里
        ├── feat/xxx       ← 新功能分支（feat/model-price-manage）
        ├── fix/xxx        ← bug 修复（fix/token-calc）
        └── refactor/xxx   ← 重构（refactor/hook-extract）
```

**命名规范**：`{type}/{short-desc}`，全小写，单词用 `-` 分隔。

**流程**：

```bash
# 开发一个新功能
git checkout dev
git checkout -b feat/model-price-manage

# ... 开发 + 提交 ...

# 合并回 dev
git checkout dev
git merge feat/model-price-manage
git branch -d feat/model-price-manage

# dev 稳定后合并到 master
git checkout master
git merge dev
git tag v1.0.0
```

### 7.3 提交信息规范

```
<type>(<scope>): <简短描述>

type：
  feat     — 新功能
  fix      — 修复
  refactor — 重构（不改功能）
  docs     — 文档
  chore    — 构建/依赖/配置
  test     — 测试

scope（可选）：
  hook     — 数据采集
  api      — 后端接口
  web      — 前端页面
  db       — 数据库
  docs     — 文档
```

示例：

```
feat(api): 新增模型单价 CRUD 和 CSV 导入导出
feat(web): 新增模型单价管理页面
fix(hook): Stop 解析 transcript 时缓存 token 漏算
refactor(hook): 抽取 db_utils.py 公共模块
chore: 添加 Alembic 数据库迁移配置
docs: 项目结构设计文档初版
```

### 7.4 Tag 与 Release

```bash
# 里程碑打 tag
git tag -a v1.0.0 -m "Phase 1+2 完成：基础设施 + 数据采集"
git tag -a v2.0.0 -m "Phase 3 完成：Web API"
git tag -a v3.0.0 -m "Phase 4 完成：Web 前端"

# 推送 tag
git push --tags
```

版本号规则：`v{major}.{minor}.{patch}`
- major：不兼容的 API 变更、重新设计
- minor：新增功能（新页面、新接口）
- patch：bug 修复、性能优化

### 7.5 仓库结构

> `session-tracker/` 作为独立 Git 仓库，不放在现有 Java 工程的子目录里。

```
session-tracker/        ← 独立 Git 仓库
├── .git/
├── .gitignore
├── README.md
├── backend/
├── frontend/
├── hooks/
└── docs/
```
