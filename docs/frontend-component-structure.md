# 前端 UI 组件结构文档

> 状态：设计 | 最后更新：2026-06-12
>
> 基于 UI HTML 原型分析，映射到 Vue 3 组件树。开发时按此结构拆分子组件。

---

## 一、全局 Shell（所有页面共享）

```
App.vue
├── AppLayout.vue                    ← 全局布局壳
│   ├── TopNavBar.vue                ← 顶部导航栏（56px）
│   │   ├── ProjectSelector.vue      ← 项目选择器（下拉）
│   │   ├── ThemeToggle.vue          ← 深色/浅色切换
│   │   └── LangToggle.vue           ← 中/English 切换
│   ├── SideNavBar.vue               ← 左侧导航菜单（220px）
│   │   └── SideMenuItem.vue         ← 单个菜单项（图标+文字+高亮态）
│   └── <router-view />              ← 页面内容区
│       └── PageHeader.vue           ← 页面标题栏（标题+副标题+操作按钮，每页复用）
```

### 组件 Props / Slots

**AppLayout.vue**：插槽 `default`（页面内容）。

**PageHeader.vue**：

| Prop | 类型 | 说明 |
|------|------|------|
| `title` | string | 主标题 |
| `subtitle` | string | 副标题（可选） |
| `showBack` | boolean | 是否显示返回按钮 |

**SideMenuItem.vue**：

| Prop | 类型 | 说明 |
|------|------|------|
| `icon` | string | Material Symbols 图标名 |
| `label` | string | 菜单文字 |
| `to` | string | 路由路径 |
| `active` | boolean | 当前激活 |

---

## 二、公共组件

```
components/
├── common/
│   ├── StatCard.vue                 ← 统计卡片（KPI 数值+趋势箭头）
│   ├── DataTable.vue                ← 通用数据表格（排序/分页/空状态）
│   ├── Pagination.vue               ← 分页条
│   ├── DateRangePicker.vue          ← 日期范围选择器
│   ├── TagFilter.vue                ← 标签筛选器（按前缀分组多选）
│   ├── SearchInput.vue              ← 搜索输入框
│   ├── TagBadge.vue                 ← 标签徽章（颜色+文字）
│   ├── EmptyState.vue               ← 空数据占位图
│   ├── ConfirmDialog.vue            ← 确认弹窗（删除等操作）
│   └── Skeleton.vue                 ← 骨架屏加载态
│
├── charts/
│   ├── StackedBarChart.vue          ← 堆叠柱状图（Token消耗）
│   ├── PieChart.vue                 ← 饼图/环形图（类型/工具分布）
│   ├── LineChart.vue                ← 折线图（趋势）
│   └── ProgressBar.vue              ← 进度条（成功率/缓存命中）
│
└── layout/
    ├── AppLayout.vue                ← 已列（见一）
    ├── TopNavBar.vue
    ├── SideNavBar.vue
    └── PageHeader.vue
```

### 公共组件 Props

**StatCard.vue**：

| Prop | 类型 | 说明 |
|------|------|------|
| `label` | string | 卡片标题 |
| `value` | string/number | 主数据 |
| `change` | number | 变化值 |
| `direction` | string | 'up' / 'down' |
| `icon` | string | 背景水印图标 |

**DataTable.vue**：

| Prop | 类型 | 说明 |
|------|------|------|
| `columns` | array | 列定义 `[{key, label, width, align, sortable}]` |
| `data` | array | 数据行 |
| `loading` | boolean | 加载中 |
| `emptyText` | string | 空数据文字 |
| `hoverable` | boolean | 行悬停效果 |
| `expandable` | boolean | 行可展开 |

**TagBadge.vue**：

| Prop | 类型 | 说明 |
|------|------|------|
| `text` | string | 标签文字 |
| `color` | string | 颜色值（hex） |
| `variant` | string | 'filled' / 'outlined' |

**Pagination.vue**：

| Prop | 类型 | 说明 |
|------|------|------|
| `total` | number | 总条数 |
| `page` | number | 当前页 |
| `size` | number | 每页条数 |

---

## 三、页面组件树

### 3.1 仪表盘 — `views/Dashboard.vue`

```
Dashboard.vue
├── PageHeader.vue                   ← title="仪表盘"
├── 概览卡片行
│   └── StatCard.vue ×4              ← 会话数/Token/费用/缓存命中率
├── 图表区（2列网格）
│   ├── StackedBarChart.vue          ← 7天 Token 消耗（input/output/cache）
│   └── PieChart.vue                 ← 会话类型分布（环形）
└── 最近会话卡片
    └── DataTable.vue                ← 5 条最近会话（标题/模型/时间/费用）
```

**API 调用**：`GET /api/v1/stats/daily` + `GET /api/v1/stats/trend?period=7d&metric=tokens` + `GET /api/v1/stats/by-type` + `GET /api/v1/sessions?size=5`

---

### 3.2 项目列表 — `views/ProjectList.vue`

```
ProjectList.vue
├── PageHeader.vue                   ← title="项目列表"
├── 操作栏
│   ├── SearchInput.vue              ← placeholder="搜索项目..."
│   └── <el-button> + 新建          ← 打开新建弹窗
├── DataTable.vue                    ← 项目名/类型/技术栈/最近会话/会话总数
│   └── TagBadge.vue ×行            ← 类型标签（project/workspace/folder）
├── Pagination.vue
└── 新建/编辑弹窗
    └── <el-dialog>
        └── <el-form>               ← 项目名/路径/类型/描述
```

**API 调用**：`GET /api/v1/projects?page&size&keyword` + `POST /api/v1/projects` + `PUT /api/v1/projects/{id}` + `DELETE /api/v1/projects/{id}`

---

### 3.3 会话列表 — `views/session/SessionList.vue`

```
SessionList.vue
├── PageHeader.vue                   ← title="会话列表"
├── 筛选栏
│   ├── DateRangePicker.vue
│   ├── <el-select>                  ← 模型筛选
│   ├── TagFilter.vue                ← 标签筛选
│   └── SearchInput.vue              ← 标题搜索
├── DataTable.vue
│   └── TagBadge.vue ×行            ← 模型/类型/标签
├── Pagination.vue
```

**API 调用**：`GET /api/v1/sessions?page&size&type&model&date_from&date_to&keyword&tags`

---

### 3.4 会话详情 — `views/session/SessionDetail.vue`

```
SessionDetail.vue
├── PageHeader.vue                   ← title={会话标题} + showBack
├── 元数据标签行
│   └── TagBadge.vue ×5              ← 模型/类型/轮次/费用/状态
├── <el-tabs>
│   ├── Tab: 轮次时间线
│   │   └── session/TurnTimeline.vue
│   │       └── TurnCard.vue ×N
│   │           ├── 轮次标题 + 时间 + 耗时
│   │           ├── 用户提示词文本
│   │           ├── 指标卡片行
│   │           │   ├── StatCard.vue（Token分布）
│   │           │   ├── StatCard.vue（缓存命中）
│   │           │   └── ProgressBar.vue（上下文深度）
│   │           └── 工具调用列表
│   │               └── ToolCallItem.vue ×N（工具名+次数+文件路径）
│   ├── Tab: Skill 使用
│   │   └── DataTable.vue            ← skill_name / description / count
│   ├── Tab: 事件记录
│   │   └── DataTable.vue            ← event_type / time / detail
│   └── Tab: 文件变更
│       └── DataTable.vue            ← file_type / counts
```

**API 调用**：`GET /api/v1/sessions/{id}` + `GET /api/v1/sessions/{id}/turns` + `GET /api/v1/sessions/{id}/skills` + `GET /api/v1/sessions/{id}/events` + `GET /api/v1/sessions/{id}/file-changes`

---

### 3.5 Skill 列表 — `views/SkillList.vue`

```
SkillList.vue
├── PageHeader.vue                   ← title="Skill 列表"
├── 操作栏
│   ├── SearchInput.vue
│   └── <el-button> 筛选
├── DataTable.vue（行可展开）
│   └── 展开内容
│       ├── 30天趋势标题
│       ├── StatCard.vue ×2          ← 峰值/日均
│       └── StackedBarChart.vue      ← 30天调用次数
└── Pagination.vue
```

**API 调用**：`GET /api/v1/skills?page&size&keyword` + `GET /api/v1/skills/{name}/stats`（展开时调用）

---

### 3.6 事件日志 — `views/EventLog.vue`

```
EventLog.vue
├── PageHeader.vue                   ← title="事件日志"
├── 筛选栏
│   ├── <el-select>                  ← 事件类型
│   ├── DateRangePicker.vue
│   └── <el-button> 更多筛选
├── DataTable.vue
│   └── TagBadge.vue ×行            ← 事件类型标签（红/橙/紫/粉）
└── Pagination.vue
```

**API 调用**：`GET /api/v1/events?page&size&type&date_from&date_to` + `GET /api/v1/events/types`

---

### 3.7 模型使用记录 — `views/ModelRecord.vue`

```
ModelRecord.vue
├── PageHeader.vue                   ← title="模型使用记录"
├── 模型卡片行（2列）
│   └── ModelCard.vue ×N
│       ├── 模型名+图标
│       ├── 总调用次数（大号数字）
│       └── 平均轮次/平均费用
├── Token 效率对比
│   └── StackedBarChart.vue          ← 30天各模型 Token 堆叠
```

**API 调用**：`GET /api/v1/models/stats?date_from&date_to` + `GET /api/v1/stats/trend?period=30d&metric=tokens&group_by=model`

---

### 3.8 模型单价管理 — `views/ModelPriceManage.vue`

```
ModelPriceManage.vue
├── PageHeader.vue                   ← title="模型单价管理"
├── 操作栏
│   ├── <el-button> 导入 Excel
│   ├── <el-button> 导出 Excel
│   └── <el-button> + 新增模型规则
├── DataTable.vue（行内可编辑）
│   └── 操作列
│       ├── <el-button> 编辑
│       └── <el-button> 删除
├── 编辑弹窗
│   └── <el-dialog>
│       └── <el-form>               ← 模型名/输入价/输出价/缓存价/生效日期
├── ConfirmDialog.vue                ← 删除确认
└── 导入弹窗
    └── <el-dialog>
        └── <el-upload>              ← Excel 文件上传
```

**API 调用**：`GET/POST/PUT/DELETE /api/v1/models/prices` + `POST /api/v1/models/prices/import` + `GET /api/v1/models/prices/export`

---

### 3.9 文件变更记录 — `views/FileChanges.vue`

```
FileChanges.vue
├── PageHeader.vue                   ← title="文件变更记录"
├── 操作栏
│   ├── SearchInput.vue
│   ├── <el-select>                  ← 时间范围
│   └── <el-button> 导出 Excel
├── DataTable.vue
│   └── TagBadge.vue ×行            ← 文件类型标签（.tsx/.ts/.css...）
└── Pagination.vue
```

**API 调用**：`GET /api/v1/files/summary?page&size&keyword&date_from&date_to` + `GET /api/v1/files/export`

---

### 3.10 趋势分析 — `views/TrendAnalysis.vue`

```
TrendAnalysis.vue
├── PageHeader.vue                   ← title="趋势分析"
├── 时间范围选择器
│   └── <el-radio-group>            ← 24h/7d/30d/自定义
├── 图表网格（12列）
│   ├── StackedBarChart.vue          ← col-span-12, 30天 Token（按模型）
│   ├── 会话数卡片
│   │   ├── StatCard.vue（1,248）
│   │   └── StackedBarChart.vue      ← col-span-6, 日均活跃会话
│   ├── 缓存命中率卡片
│   │   ├── StatCard.vue（68.4%）
│   │   └── LineChart.vue            ← col-span-6, 30天趋势
│   ├── P95 延迟卡片
│   │   ├── StatCard.vue（1.24s）
│   │   └── LineChart.vue            ← col-span-4, 趋势+目标线
│   ├── 平均轮次卡片
│   │   ├── StatCard.vue（4.6）
│   │   └── LineChart.vue            ← col-span-4, 趋势
│   └── 智能洞察卡片
│       └── 洞察项 ×2
│           └── InsightItem.vue       ← 类型标签+文字
```

**API 调用**：`GET /api/v1/stats/trend?period&metric&group_by`（多次调用不同 metric）+ `GET /api/v1/stats/insights`

---

### 3.11 效率报告 — `views/EfficiencyReport.vue`

```
EfficiencyReport.vue
├── PageHeader.vue                   ← title="效率报告"
├── 上半部分（2列）
│   ├── PieChart.vue                 ← 工具调用分布（Write/Bash/Edit/Read）
│   └── 缓存对比（2卡片）
│       ├── StatCard.vue            ← 缓存命中：124ms
│       └── StatCard.vue            ← 未缓存：845ms
├── 按类型分析
│   ├── 标题 + <el-button> 导出 Excel
│   └── DataTable.vue
│       └── ProgressBar.vue ×行     ← 成功率
```

**API 调用**：`GET /api/v1/stats/by-tool` + `GET /api/v1/stats/cache-comparison` + `GET /api/v1/stats/by-type` + `GET /api/v1/stats/efficiency/export`

---

### 3.12 每日汇总 — `views/DailySummary.vue`

```
DailySummary.vue
├── PageHeader.vue                   ← title="每日汇总"
├── 操作栏
│   ├── <el-select>                  ← 时间范围（过去 7 天/30天）
│   └── <el-button> 导出 Excel
├── KPI 卡片行（4列）
│   └── StatCard.vue ×4              ← Token总和/总费用/会话数/缓存命中率（含环比）
├── DataTable.vue                    ← 日期/会话数/Token/耗时/费用/类型分布/缓存率
│   └── TagBadge.vue ×行 ×模型      ← Opus/Sonnet/Haiku 占比标签
└── Pagination.vue
```

**API 调用**：`GET /api/v1/stats/daily-summary?page&size&date_from&date_to` + `GET /api/v1/stats/daily/export`

---

## 四、组件清单汇总

### 全局 Shell（8 个）

| 组件 | 文件路径 | 用途 |
|------|---------|------|
| `AppLayout` | `components/layout/AppLayout.vue` | 左右布局壳 |
| `TopNavBar` | `components/layout/TopNavBar.vue` | 顶栏 |
| `SideNavBar` | `components/layout/SideNavBar.vue` | 侧栏菜单 |
| `SideMenuItem` | `components/layout/SideMenuItem.vue` | 菜单项 |
| `PageHeader` | `components/layout/PageHeader.vue` | 页面标题 |
| `ProjectSelector` | `components/layout/ProjectSelector.vue` | 项目切换 |
| `ThemeToggle` | `components/layout/ThemeToggle.vue` | 主题切换 |
| `LangToggle` | `components/layout/LangToggle.vue` | 语言切换 |

### 公共组件（10 个）

| 组件 | 文件路径 | 用途 |
|------|---------|------|
| `StatCard` | `components/common/StatCard.vue` | KPI 卡片 |
| `DataTable` | `components/common/DataTable.vue` | 数据表格 |
| `Pagination` | `components/common/Pagination.vue` | 分页 |
| `DateRangePicker` | `components/common/DateRangePicker.vue` | 日期范围 |
| `TagFilter` | `components/common/TagFilter.vue` | 标签筛选 |
| `SearchInput` | `components/common/SearchInput.vue` | 搜索框 |
| `TagBadge` | `components/common/TagBadge.vue` | 标签徽章 |
| `EmptyState` | `components/common/EmptyState.vue` | 空数据 |
| `ConfirmDialog` | `components/common/ConfirmDialog.vue` | 确认弹窗 |
| `Skeleton` | `components/common/Skeleton.vue` | 骨架屏 |

### 图表组件（4 个）

| 组件 | 文件路径 | 用途 |
|------|---------|------|
| `StackedBarChart` | `components/charts/StackedBarChart.vue` | 堆叠柱状图 |
| `PieChart` | `components/charts/PieChart.vue` | 饼图/环形图 |
| `LineChart` | `components/charts/LineChart.vue` | 折线图 |
| `ProgressBar` | `components/charts/ProgressBar.vue` | 进度条 |

### 会话模块组件（3 个）

| 组件 | 文件路径 | 用途 |
|------|---------|------|
| `TurnTimeline` | `components/session/TurnTimeline.vue` | 轮次时间线 |
| `TurnCard` | `components/session/TurnCard.vue` | 单个轮次卡片 |
| `ToolCallItem` | `components/session/ToolCallItem.vue` | 工具调用项 |

### 页面专用子组件（2 个）

| 组件 | 文件路径 | 用途 |
|------|---------|------|
| `ModelCard` | `components/models/ModelCard.vue` | 模型使用卡片（模型记录页） |
| `InsightItem` | `components/stats/InsightItem.vue` | 智能洞察条目（趋势分析页） |

### 页面组件（12 个）

| 页面 | 文件路径 | 对应 UI 原型 |
|------|---------|-------------|
| `Dashboard` | `views/Dashboard.vue` | 2、仪表盘 |
| `ProjectList` | `views/ProjectList.vue` | 1、项目列表 |
| `SessionList` | `views/session/SessionList.vue` | 3、会话列表 |
| `SessionDetail` | `views/session/SessionDetail.vue` | 4、会话详情 |
| `SkillList` | `views/SkillList.vue` | 5、Skills列表 |
| `EventLog` | `views/EventLog.vue` | 6、事件日志 |
| `ModelRecord` | `views/ModelRecord.vue` | 7、模型使用记录 |
| `ModelPriceManage` | `views/ModelPriceManage.vue` | 10、模型单价管理 |
| `FileChanges` | `views/FileChanges.vue` | 8、文件变更记录 |
| `DailySummary` | `views/DailySummary.vue` | 9、每日汇总 |
| `TrendAnalysis` | `views/TrendAnalysis.vue` | 11、趋势分析 |
| `EfficiencyReport` | `views/EfficiencyReport.vue` | 12、效率报告 |

---

## 五、组件复用映射

每个页面用到的公共/图表组件：

| 页面 | StatCard | DataTable | Pagination | 图表组件 | TagBadge | 其他 |
|------|:---:|:---:|:---:|:---:|:---:|---|
| 仪表盘 | ×4 | ×1 | — | StackedBar + Pie | — | — |
| 项目列表 | — | ×1 | ×1 | — | ×N | SearchInput, ConfirmDialog, el-dialog |
| 会话列表 | — | ×1 | ×1 | — | ×N | SearchInput, DateRangePicker, TagFilter |
| 会话详情 | ×2 | ×3 | — | ProgressBar | ×5 | TurnTimeline, el-tabs |
| Skill列表 | ×2 | ×1 | ×1 | StackedBar | — | SearchInput |
| 事件日志 | — | ×1 | ×1 | — | ×N | DateRangePicker |
| 模型记录 | — | — | — | StackedBar | — | ModelCard |
| 模型单价 | — | ×1 | — | — | — | ConfirmDialog, el-dialog, el-upload |
| 文件变更 | — | ×1 | ×1 | — | ×N | SearchInput |
| 每日汇总 | ×4 | ×1 | ×1 | — | ×N×3 | — |
| 趋势分析 | ×3 | — | — | StackedBar+Line×3 | — | InsightItem |
| 效率报告 | ×2 | ×1 | — | Pie+ProgressBar | — | — |

---

## 六、路由注册与菜单自动生成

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
    name: 'ModelRecord',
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

侧边栏 `SideNavBar.vue` 从 `routes` 提取 `meta.menu` 分组和 `meta.title`、`meta.icon` 自动渲染菜单项，新增页面只需加路由对象，不需要改菜单组件。

---

## 七、组件复用约定

```
components/
├── common/          ← 跨页面通用组件（StatCard、DataTable、Pagination 等）
├── charts/          ← 图表组件（StackedBarChart、PieChart、LineChart、ProgressBar）
├── session/         ← 会话模块专用组件（TurnTimeline、TurnCard、ToolCallItem）
└── layout/          ← 布局组件（AppLayout、SideNavBar、TopNavBar、PageHeader）

新增功能 = 先看 common/ 和 charts/ 有没有能复用的
       = 没有 → 按功能放在对应目录
```
