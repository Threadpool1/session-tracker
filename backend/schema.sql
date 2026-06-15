-- Session Tracker 数据库初始化
-- 数据库: claude_sessions
-- 引擎: InnoDB, 字符集: utf8mb4

CREATE DATABASE IF NOT EXISTS session_tracker
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE session_tracker;

-- ============================================================
-- 1. project 项目表
-- ============================================================
CREATE TABLE project (
    id              BIGINT          AUTO_INCREMENT PRIMARY KEY,
    project_path    VARCHAR(500)    NOT NULL UNIQUE  COMMENT '项目根目录绝对路径',
    project_name    VARCHAR(200)                     COMMENT '项目名称',
    workspace_type  VARCHAR(20)     NOT NULL         COMMENT '工作区类型: project/workspace/folder',
    project_type    VARCHAR(50)                      COMMENT '项目结构类型(single_module/multi_module等)',
    primary_language VARCHAR(50)                     COMMENT '主语言: Java/Python/JavaScript/Go',
    build_tool      VARCHAR(100)                     COMMENT '构建工具: Maven/Gradle/npm/pip',
    framework       VARCHAR(200)                     COMMENT '主框架: Spring Boot/Vue 3/React',
    description     VARCHAR(1000)                    COMMENT '项目描述',
    git_remote      VARCHAR(500)                     COMMENT '远程仓库 URL',
    default_branch  VARCHAR(200)                     COMMENT '默认分支',
    module_count    INT                              COMMENT '子模块数量',
    modules_summary JSON                             COMMENT '模块清单 [{name,path,type}]',
    total_files     INT                              COMMENT '文件总数',
    code_files      INT                              COMMENT '代码文件数',
    has_frontend    TINYINT(1)       DEFAULT 0       COMMENT '是否含前端模块',
    has_backend     TINYINT(1)       DEFAULT 0       COMMENT '是否含后端模块',
    init_at         DATETIME                         COMMENT 'Init 执行时间',
    last_session_at DATETIME                         COMMENT '最后会话时间',
    project_metadata JSON                            COMMENT '扩展字段(JDK版本等)',
    created_at      DATETIME         DEFAULT NOW(),
    updated_at      DATETIME         DEFAULT NOW() ON UPDATE NOW(),

    INDEX idx_project_type (workspace_type),
    INDEX idx_last_session (last_session_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ============================================================
-- 2. model_price 模型单价表
-- ============================================================
CREATE TABLE model_price (
    id                      BIGINT          AUTO_INCREMENT PRIMARY KEY,
    model_name              VARCHAR(100)    NOT NULL         COMMENT '模型名: claude-opus-4-8',
    input_price_per_1m      DECIMAL(10,6)   NOT NULL         COMMENT '每百万token输入价格(USD)',
    output_price_per_1m     DECIMAL(10,6)   NOT NULL         COMMENT '每百万token输出价格(USD)',
    cache_read_price_per_1m DECIMAL(10,6)                    COMMENT '每百万token缓存读取价格(USD)',
    effective_from          DATE            NOT NULL         COMMENT '价格生效日期',
    created_at              DATETIME        DEFAULT NOW(),

    INDEX idx_model_effective (model_name, effective_from DESC)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ============================================================
-- 3. session 会话表（主表）
-- ============================================================
CREATE TABLE session (
    id                  BIGINT          AUTO_INCREMENT PRIMARY KEY,
    session_id          VARCHAR(64)     NOT NULL UNIQUE  COMMENT 'Claude 会话 ID',
    project_id          BIGINT                           COMMENT '关联项目',
    status              VARCHAR(20)     DEFAULT 'pending' COMMENT 'pending/complete',
    title               VARCHAR(500)                     COMMENT '会话标题(首条user message截断)',
    session_type        VARCHAR(50)                      COMMENT '会话类型: coding/debug/report/...',
    source              VARCHAR(20)                      COMMENT '启动来源: startup/resume/compact',
    model               VARCHAR(100)                     COMMENT '模型: claude-sonnet-4-6',
    permission_mode     VARCHAR(50)                      COMMENT '权限模式',
    start_time          DATETIME                         COMMENT '会话开始时间',
    end_time            DATETIME                         COMMENT '会话结束时间',
    duration_seconds    INT                              COMMENT '总耗时(秒)',
    turn_count          INT                              COMMENT '总轮次',
    user_message_count  INT                              COMMENT '用户提问次数',
    total_input_tokens  INT                              COMMENT '总输入token',
    total_output_tokens INT                              COMMENT '总输出token',
    cache_read_tokens   INT              DEFAULT 0       COMMENT '缓存命中token',
    cache_creation_tokens INT            DEFAULT 0       COMMENT '缓存写入token',
    total_cache_tokens  INT GENERATED ALWAYS AS
        (cache_read_tokens + cache_creation_tokens) STORED COMMENT '缓存总token(计算列)',
    tool_calls_total    INT              DEFAULT 0       COMMENT '工具调用总次数',
    tool_calls_write    INT              DEFAULT 0       COMMENT 'Write 次数',
    tool_calls_edit     INT              DEFAULT 0       COMMENT 'Edit 次数',
    tool_calls_bash     INT              DEFAULT 0       COMMENT 'Bash 次数',
    tool_calls_read     INT              DEFAULT 0       COMMENT 'Read 次数',
    tool_calls_grep     INT              DEFAULT 0       COMMENT 'Grep 次数',
    tool_calls_glob     INT              DEFAULT 0       COMMENT 'Glob 次数',
    tool_calls_agent    INT              DEFAULT 0       COMMENT 'Agent 次数',
    tool_calls_other    INT              DEFAULT 0       COMMENT '其他工具次数',
    compaction_count    INT              DEFAULT 0       COMMENT '上下文压缩次数',
    interrupt_count     INT              DEFAULT 0       COMMENT '用户打断次数',
    permission_deny_count INT            DEFAULT 0       COMMENT '权限驳回次数',
    tool_error_count    INT              DEFAULT 0       COMMENT '工具失败次数',
    files_created       INT              DEFAULT 0       COMMENT '新建文件数',
    files_modified      INT              DEFAULT 0       COMMENT '修改文件数',
    files_deleted       INT              DEFAULT 0       COMMENT '删除文件数',
    file_changes_detail JSON                             COMMENT '按文件类型拆分: {"java":3,"xml":1}',
    estimated_cost_usd  DECIMAL(10,6)                    COMMENT '估算费用(USD)',
    transcript_path     VARCHAR(500)                     COMMENT 'transcript 文件路径',
    session_metadata    JSON                             COMMENT '扩展字段',
    created_at          DATETIME        DEFAULT NOW(),

    INDEX idx_session_start_time (start_time),
    INDEX idx_session_type (session_type),
    INDEX idx_session_project (project_id),
    INDEX idx_session_status (status),

    CONSTRAINT fk_session_project
        FOREIGN KEY (project_id) REFERENCES project(id)
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- tags 字段通过 Alembic 迁移 003 新增: ALTER TABLE session ADD COLUMN tags JSON


-- ============================================================
-- 4. turn 轮次表
-- ============================================================
CREATE TABLE turn (
    id                  BIGINT          AUTO_INCREMENT PRIMARY KEY,
    session_id          BIGINT          NOT NULL         COMMENT '关联会话',
    turn_index          INT             NOT NULL         COMMENT '第几轮(从1开始)',
    model               VARCHAR(100)                     COMMENT '该轮模型',
    role                VARCHAR(20)                      COMMENT 'user/assistant',
    start_time          DATETIME                         COMMENT '该轮开始时间',
    end_time            DATETIME                         COMMENT '该轮结束时间',
    duration_ms         INT                              COMMENT '响应耗时(毫秒)',
    input_tokens        INT                              COMMENT '输入token',
    output_tokens       INT                              COMMENT '输出token',
    cache_read_tokens   INT             DEFAULT 0        COMMENT '缓存命中token',
    cache_creation_tokens INT           DEFAULT 0        COMMENT '缓存写入token',
    cache_hit           TINYINT(1)      DEFAULT 0        COMMENT '是否命中缓存',
    thinking_enabled    TINYINT(1)      DEFAULT 0        COMMENT '是否启用thinking',
    tool_calls_count    INT             DEFAULT 0        COMMENT '工具调用总数',
    tool_write          INT             DEFAULT 0        COMMENT 'Write次数',
    tool_edit           INT             DEFAULT 0        COMMENT 'Edit次数',
    tool_bash           INT             DEFAULT 0        COMMENT 'Bash次数',
    tool_read           INT             DEFAULT 0        COMMENT 'Read/Grep/Glob/Agent等次数',
    turn_metadata       JSON                             COMMENT '扩展字段',
    created_at          DATETIME        DEFAULT NOW(),

    INDEX idx_turn_session (session_id, turn_index),

    CONSTRAINT fk_turn_session
        FOREIGN KEY (session_id) REFERENCES session(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ============================================================
-- 5. session_skill Skill 调用记录表
-- ============================================================
CREATE TABLE session_skill (
    id                  BIGINT          AUTO_INCREMENT PRIMARY KEY,
    session_id          BIGINT          NOT NULL         COMMENT '关联会话',
    skill_name          VARCHAR(100)    NOT NULL         COMMENT 'Skill名称',
    skill_description   VARCHAR(500)                     COMMENT 'Skill功能描述(从SKILL.md提取)',
    call_count          INT             DEFAULT 1        COMMENT '调用次数',
    first_call_at       DATETIME                         COMMENT '首次调用时间',
    last_call_at        DATETIME                         COMMENT '最后调用时间',
    created_at          DATETIME        DEFAULT NOW(),

    INDEX idx_skill_session (session_id),
    INDEX idx_skill_name (skill_name),

    CONSTRAINT fk_skill_session
        FOREIGN KEY (session_id) REFERENCES session(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ============================================================
-- 6. session_event 会话事件表
-- ============================================================
CREATE TABLE session_event (
    id                  BIGINT          AUTO_INCREMENT PRIMARY KEY,
    session_id          BIGINT          NOT NULL         COMMENT '关联会话',
    event_type          VARCHAR(30)     NOT NULL         COMMENT 'compaction/tool_error/interruption/permission_deny',
    event_time          DATETIME                         COMMENT '事件发生时间',
    turn_index          INT                              COMMENT '发生在第几轮',
    event_detail        VARCHAR(500)                     COMMENT '事件详情',
    created_at          DATETIME        DEFAULT NOW(),

    INDEX idx_event_session (session_id),
    INDEX idx_event_type (event_type),

    CONSTRAINT fk_event_session
        FOREIGN KEY (session_id) REFERENCES session(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
