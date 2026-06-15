-- 插入测试数据，验证前端展示
USE session_tracker;

-- 测试项目
INSERT INTO project (project_path, project_name, workspace_type, primary_language, build_tool, framework, last_session_at) VALUES
('D:/Workspace/MyWorkSpace/session-tracker', 'session-tracker', 'project', 'Python', 'pip', 'FastAPI', NOW());

SET @pid = LAST_INSERT_ID();

-- 测试会话 1: coding 类型
INSERT INTO session (session_id, project_id, status, title, session_type, source, model, start_time, end_time, duration_seconds, turn_count, user_message_count, total_input_tokens, total_output_tokens, cache_read_tokens, tool_calls_total, tool_calls_write, tool_calls_read, tool_calls_bash, estimated_cost_usd, tags)
VALUES ('test-session-001', @pid, 'complete', '帮我加一个校验接口', 'coding', 'startup', 'claude-sonnet-4-6', '2026-06-12 09:00:00', '2026-06-12 09:20:00', 1200, 8, 7, 45000, 8200, 12000, 24, 5, 6, 8, 0.35, '["model:sonnet","source:startup","type:coding","scale:M","cache:hit","thinking:on","interrupt:no","cost:low"]');

SET @sid1 = LAST_INSERT_ID();

-- 测试会话 2: debug 类型
INSERT INTO session (session_id, project_id, status, title, session_type, source, model, start_time, end_time, duration_seconds, turn_count, user_message_count, total_input_tokens, total_output_tokens, cache_read_tokens, tool_calls_total, tool_calls_edit, tool_calls_read, tool_calls_bash, interrupt_count, tool_error_count, estimated_cost_usd, tags)
VALUES ('test-session-002', @pid, 'complete', '修复空指针异常', 'debug', 'startup', 'claude-opus-4-8', '2026-06-12 10:00:00', '2026-06-12 10:35:00', 2100, 12, 11, 85000, 15000, 0, 35, 8, 10, 12, 2, 3, 2.15, '["model:opus","source:startup","type:debug","scale:L","cache:miss","thinking:on","interrupt:yes","cost:mid"]');

SET @sid2 = LAST_INSERT_ID();

-- 测试会话 3: inquiry 类型
INSERT INTO session (session_id, project_id, status, title, session_type, source, model, start_time, end_time, duration_seconds, turn_count, user_message_count, total_input_tokens, total_output_tokens, cache_read_tokens, tool_calls_total, tool_calls_read, estimated_cost_usd, tags)
VALUES ('test-session-003', @pid, 'complete', '这个注解是什么意思', 'inquiry', 'startup', 'claude-haiku-4-5', '2026-06-12 14:00:00', '2026-06-12 14:05:00', 300, 3, 3, 6000, 1200, 4000, 6, 6, 0.02, '["model:haiku","source:startup","type:inquiry","scale:S","cache:hit","thinking:off","interrupt:no","cost:low"]');

SET @sid3 = LAST_INSERT_ID();

-- Turns for session 1
INSERT INTO turn (session_id, turn_index, model, role, duration_ms, input_tokens, output_tokens, cache_read_tokens, cache_hit, thinking_enabled, tool_calls_count, tool_write, tool_read, turn_metadata) VALUES
(@sid1, 1, 'claude-sonnet-4-6', 'assistant', 12000, 8000, 1200, 6000, 1, 1, 5, 2, 3, '{"tools":[{"name":"Read","count":3,"files":["UserService.java","UserController.java","pom.xml"]},{"name":"Write","count":2,"files":["UserValidator.java","UserValidatorTest.java"]}],"user_prompt":"帮我加一个校验接口，要对 User 的 name 和 email 做非空校验"}'),
(@sid1, 2, 'claude-sonnet-4-6', 'assistant', 8000, 5000, 800, 3000, 1, 1, 3, 0, 3, '{"tools":[{"name":"Read","count":3,"files":["User.java","Validator.java","application.properties"]}],"user_prompt":"再看看 phone 字段"}'),
(@sid1, 3, 'claude-sonnet-4-6', 'assistant', 45000, 12000, 3500, 0, 0, 1, 5, 1, 2, '{"tools":[{"name":"Edit","count":1,"files":["UserValidator.java"]},{"name":"Bash","count":2,"files":["mvn test"]},{"name":"Read","count":2,"files":["User.java","Validator.java"]}],"user_prompt":"执行测试"}');

-- Turns for session 2
INSERT INTO turn (session_id, turn_index, model, role, duration_ms, input_tokens, output_tokens, cache_read_tokens, cache_hit, thinking_enabled, tool_calls_count, tool_read, tool_edit, tool_bash, turn_metadata) VALUES
(@sid2, 1, 'claude-opus-4-8', 'assistant', 25000, 15000, 2500, 0, 0, 1, 6, 4, 0, 2, '{"tools":[{"name":"Read","count":4,"files":["UserService.java","OrderService.java","pom.xml","log.txt"]},{"name":"Bash","count":2,"files":["mvn compile"]}],"user_prompt":"运行时报 NullPointerException，帮我看看"}'),
(@sid2, 2, 'claude-opus-4-8', 'assistant', 35000, 20000, 4000, 0, 0, 1, 8, 2, 4, 1, '{"tools":[{"name":"Read","count":2,"files":["UserService.java","OrderService.java"]},{"name":"Edit","count":4,"files":["UserService.java","OrderService.java"]},{"name":"Bash","count":1,"files":["mvn test"]}],"user_prompt":"问题出在 UserService 的 getUser 方法"}');

-- Turns for session 3
INSERT INTO turn (session_id, turn_index, model, role, duration_ms, input_tokens, output_tokens, cache_read_tokens, cache_hit, thinking_enabled, tool_calls_count, tool_read, turn_metadata) VALUES
(@sid3, 1, 'claude-haiku-4-5', 'assistant', 5000, 3000, 600, 2000, 1, 0, 3, 3, '{"tools":[{"name":"Read","count":3,"files":["UserController.java","User.java","pom.xml"]}],"user_prompt":"@Transactional 这个注解是什么意思"}'),
(@sid3, 2, 'claude-haiku-4-5', 'assistant', 3000, 2000, 400, 1500, 1, 0, 2, 2, '{"tools":[{"name":"Read","count":2,"files":["TransactionConfig.java","application.properties"]}],"user_prompt":"那 propagation 参数呢"}');

-- Skills
INSERT INTO session_skill (session_id, skill_name, skill_description, call_count) VALUES
(@sid1, 'iuap-c-report-sqlgen', '旗舰版报表 SQL 生成技能', 2),
(@sid2, 'iuap-c-metadata-info', '元数据查询技能', 3);

-- Events
INSERT INTO session_event (session_id, event_type, event_time, turn_index, event_detail) VALUES
(@sid2, 'tool_error', '2026-06-12 10:15:00', 2, 'mvn compile failed: compilation error'),
(@sid2, 'interruption', '2026-06-12 10:25:00', 3, '用户打断模型响应');
