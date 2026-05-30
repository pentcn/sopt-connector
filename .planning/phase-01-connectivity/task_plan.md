# phase-01-connectivity 任务计划

## 目标

实现 SOPT/CTP 股票期权仿真接口最小连通性测试程序，验证交易前置和行情前置的基础链路。

## 范围

- 交互式 CLI 测试终端（基于 stdlib `cmd`）
- 配置加载（`.env` + `config.yaml`）
- 交易 API：连接、认证、登录、查询（合约/资金/持仓）、测试下单/撤单
- 行情 API：连接、登录、订阅/退订
- 安全闸门：`enable_trading` 默认关闭 + `CONFIRM` 二次确认
- 日志：控制台摘要 + JSONL 文件日志
- 手动重连/重登命令
- pytest 覆盖内部逻辑（配置、命令解析、字段转换、报单参数）

## 不在范围

- 自动策略、Web 后台、数据库持久化、行情落库
- 自动重连、自动恢复订阅
- 真实 CTP 环境纳入自动化测试

## 阶段状态

设计方案已产出并通过审阅。实施计划已编写并审查通过（`docs/superpowers/plans/2026-05-30-sopt-connectivity-phase1.md`），12 个 Task 覆盖全部设计需求，待开始编码实现。

## 成功标准

详见 `design.md` Section 11（11 条验收标准）。

## 错误追踪

暂无。
