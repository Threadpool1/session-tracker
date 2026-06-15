-- model_price 种子数据
-- 价格来源: Anthropic API 官方定价 (2026-06)
-- 注意: 价格变更时 INSERT 新行，不修改旧数据

USE session_tracker;

INSERT INTO model_price (model_name, input_price_per_1m, output_price_per_1m, cache_read_price_per_1m, effective_from) VALUES
('claude-opus-4-8',       15.00, 75.00, 1.50, '2026-06-01'),
('claude-sonnet-4-6',      3.00, 15.00, 0.30, '2026-06-01'),
('claude-haiku-4-5',       0.80,  4.00, 0.08, '2026-06-01');
