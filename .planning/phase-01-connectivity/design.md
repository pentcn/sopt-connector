# SOPT/CTP 股票期权仿真接口测试程序 设计方案

## 门禁检查点（必须在编码前完成）

openctp-ctpopt SOPT 兼容性验证：已在 Windows 环境下确认 openctp-ctpopt (PyPI 包名，不是 open-ctp) 支持 SOPT（股票期权）CTP 接口变体，包括行情和交易两类 API。验证结果：`openctp-ctpopt==3.7.3.1` 在 Python 3.13 上安装成功，`soptthosttraderapi.CThostFtdcTraderApi` 和 `soptthostmduserapi.CThostFtdcMdApi` 均可正常导入。方案 B（ctypes 直调 SOPT dll）已不需要。

## 1. 项目目标

本项目第一阶段实现一个最小可用的 SOPT/CTP 股票期权仿真接口连通性测试程序，用于验证交易前置和行情前置的基础链路。

第一阶段目标是验证：

1. 加载本地配置；
2. 连接交易前置；
3. 完成客户端认证；
4. 完成交易登录；
5. 查询合约、资金、持仓；
6. 连接行情前置；
7. 完成行情登录；
8. 订阅和退订少量期权合约行情；
9. 在安全闸门保护下发送测试限价委托；
10. 撤销测试委托；
11. 通过控制台摘要和文件日志观察完整回调链路。

第一阶段不构建完整交易系统，不做自动策略，不做 Web 后台，不做数据库持久化，不做行情落库。

## 2. 技术栈

第一阶段采用：

```text
Windows 本机
Python 3.13+
openctp-ctpopt (PyPI 包名，导入路径 openctp_ctpopt)
uv
pyproject.toml
pytest
交互式 CLI 测试终端 (基于 stdlib cmd)
```

选择理由：

- 当前目标是快速验证接口链路，Python 开发和调试效率更高；
- openctp-ctpopt (SOPT/CTP 股票期权 Python 封装) 可直接 pip 安装，减少 C++ 动态库和回调封装的复杂度；导入路径：
  - `from openctp_ctpopt import soptthosttraderapi` — 交易
  - `from openctp_ctpopt import soptthostmduserapi` — 行情
- 门禁验证已确认 `openctp-ctpopt==3.7.3.1` 在 Python 3.13 上可用，方案 B (ctypes) 已不需要；
- **GBK 编码**：CTP 回调中的 `ErrorMsg`、`InstrumentName` 等字段为 GBK 编码，`converters.py` 需做 `.encode('gbk')` / `.decode('gbk')` 编解码处理；
- Windows 本机优先，减少 CTP/SOPT 动态库兼容性干扰；
- uv 便于管理虚拟环境、依赖和可复现运行；
- CLI 使用 stdlib `cmd` 模块，零额外依赖；
- pytest 用于覆盖项目自身逻辑，不把真实 CTP 环境纳入自动化测试。

## 3. 程序形态

第一版做交互式 CLI 测试终端。

启动流程：

1. 加载 `.env` 和 `config.yaml`；
2. 初始化日志；
3. 连接交易前置；
4. 认证；
5. 登录交易；
6. 连接行情前置；
7. 登录行情；
8. 进入交互式命令循环。

示例命令形态：

```text
sopt> help
sopt> query-instruments
sopt> query-account
sopt> query-position
sopt> subscribe <InstrumentID>
sopt> unsubscribe <InstrumentID>
sopt> order-test <InstrumentID> <buy/sell> <open/close> <price> <volume>
sopt> cancel <order-reference>
sopt> reconnect-trade
sopt> reconnect-md
sopt> relogin-trade
sopt> relogin-md
sopt> exit
```

## 4. 配置方案

配置分为敏感配置和非敏感配置。

### 4.1 `.env`

`.env` 保存敏感连接信息，不提交到 Git。

示例字段：

```text
SOPT_BROKER_ID=...
SOPT_APP_ID=...
SOPT_AUTH_CODE=...
SOPT_TRADE_FRONT=tcp://...
SOPT_MD_FRONT=tcp://...
SOPT_USER_ID=...
SOPT_PASSWORD=...
```

项目可提交 `.env.example`，但只能包含占位符，不能包含真实认证码、账号、密码、IP、端口等信息。

### 4.2 `config.yaml`

`config.yaml` 保存非敏感行为配置。

示例字段：

```yaml
log_level: INFO
log_dir: logs
enable_trading: false
default_exchange_id: SSE
request_timeout_seconds: 10
```

项目可提交 `config.example.yaml`。

## 5. 交易安全闸门

第一版允许包含测试下单/撤单功能，但必须默认安全。

规则：

1. 下单命令命名为 `order-test`，避免使用 `buy` / `sell` 这类容易误触的短命令；
2. 配置项 `enable_trading` 默认必须为 `false`；
3. 只有 `enable_trading=true` 时才允许发送委托；
4. 每次发送委托前必须打印完整委托参数；
5. 用户必须输入 `CONFIRM`（全大写，严格匹配）后才真正发送；
6. 第一版只支持测试限价单；
7. 不实现自动策略、循环下单、自动撤单或批量下单。

## 6. 日志方案

第一版采用控制台摘要 + 文件结构化日志，不引入数据库。

建议日志文件：

```text
logs/
  app.log
  trade-events.log
  md-events.log
```

职责：

- `app.log`：程序生命周期、配置加载、CLI 命令、异常；
- `trade-events.log`：交易 API 回调，包括认证、登录、查询、报单、撤单、成交；
- `md-events.log`：行情 API 回调，包括连接、登录、订阅、退订、tick。

日志格式：控制台使用彩色摘要文本，文件日志使用 JSONL（每行一个 JSON 对象），方便后续 grep/jq 分析。

控制台只显示关键摘要，例如：

```text
[TRADE] Auth OK
[TRADE] Login OK TradingDay=...
[QUERY] Account Balance=...
[MD] <InstrumentID> LastPrice=...
[ORDER] Accepted OrderRef=...
[ORDER] Canceled ...
```

文件日志应尽量保留关键字段：

- RequestID；
- ErrorID；
- ErrorMsg；
- InstrumentID；
- ExchangeID；
- OrderRef；
- OrderSysID；
- FrontID；
- SessionID；
- 原始响应对象转换后的字段。

## 7. 行情数据处理

第一版只验证行情订阅链路，不做行情数据库、CSV 归档或回放系统。

行为：

- `subscribe <InstrumentID>` 订阅少量合约；
- 控制台显示最新 tick 摘要；
- `md-events.log` 记录原始 tick 字段。

第一版不做：

- Tick CSV 文件归档；
- SQLite / DuckDB / Parquet；
- 历史行情存储；
- 行情回放；
- 大规模合约订阅。

## 8. 错误处理和重连策略

第一版以清晰失败提示和手动重试为主，不做自动重连闭环。

必须支持：

- 前置连接失败时给出明确错误；
- 认证失败打印 ErrorID / ErrorMsg；
- 登录失败打印 ErrorID / ErrorMsg；
- 查询超时打印 request_id 和命令名；
- 下单/撤单失败打印完整错误和关键请求字段；
- 行情断开时提示连接断开。

CLI 手动命令：

```text
reconnect-trade
reconnect-md
relogin-trade
relogin-md
```

第一版不做：

- 自动无限重连；
- 自动恢复订阅；
- 自动恢复未完成查询；
- 断线自动撤单；
- 心跳监控服务化。

### 8.1 优雅退出流程

`exit` 命令或 `Ctrl+C` 触发退出时，按以下顺序释放资源：

1. 退订所有已订阅合约；
2. 释放行情 API（`MdApi.Release()`）；
3. 释放交易 API（`TraderApi.Release()`）；
4. 关闭日志文件句柄。

退出时如果 API Release 失败，打印警告但不阻塞进程退出。

## 9. 自动化测试范围

第一版使用 pytest 测试项目自身逻辑。

建议覆盖：

1. 配置加载：
   - `.env` 缺字段时报清晰错误；
   - `enable_trading` 默认 false；
   - front 地址格式检查。
2. 命令解析：
   - `subscribe <InstrumentID>`；
   - `unsubscribe <InstrumentID>`；
   - `order-test` 参数解析；
   - `cancel` 参数解析；
   - `CONFIRM` 安全确认逻辑。
3. 字段转换：
   - CTP 回调对象转 dict；
   - 错误响应格式化。
4. 报单参数构造：
   - 买卖方向；
   - 开平标志；
   - 限价价格；
   - 手数；
   - 交易所和合约字段。

不把真实 CTP 登录、真实行情订阅、真实下单纳入自动化测试；这些通过手工联调验证。

## 10. 建议目录结构

```text
sopt-connector/
  pyproject.toml
  uv.lock
  .gitignore
  .env.example
  config.example.yaml

  src/
    sopt_connector/
      __init__.py
      __main__.py
      cli.py
      config.py
      logging_setup.py

      sopt/
        __init__.py
        trade.py
        market_data.py
        models.py
        converters.py

      commands/
        __init__.py
        parser.py
        handlers.py

  tests/
    test_config.py
    test_commands.py
    test_converters.py
    test_order_params.py

  config.example.yaml
  logs/          # 运行时创建，已加入 .gitignore
```

职责划分：

- `cli.py`：启动流程和交互循环；
- `config.py`：读取 `.env` + yaml，并做边界校验；
- `logging_setup.py`：控制台和文件日志初始化；
- `sopt/trade.py`：交易 API 适配，包括认证、登录、查询、报单、撤单；
- `sopt/market_data.py`：行情 API 适配，包括登录、订阅、退订；
- `sopt/models.py`：内部数据模型；
- `sopt/converters.py`：open-ctp / CTP 回调对象到内部 dict 或模型的转换；
- `commands/parser.py`：CLI 命令解析；
- `commands/handlers.py`：命令到 API 调用的调度。

第一版不拆出 event bus、repository、service、domain 等额外层，避免过度设计。

## 11. 第一版验收标准

第一版完成后应满足：

1. `uv run python -m sopt_connector` 能启动交互式 CLI；
2. 启动时读取 `.env` + `config.yaml`；
3. 能连接交易前置、认证、登录；
4. 能连接行情前置、登录；
5. 支持 `query-instruments` / `query-account` / `query-position`；
6. 支持 `subscribe` / `unsubscribe`；
7. 支持 `order-test`，默认 `enable_trading=false`，开启后仍需输入 `CONFIRM`；
8. 支持 `cancel`；
9. 支持手动 reconnect / relogin 命令；
10. 控制台显示摘要，`logs/*.log` 记录结构化事件；
11. pytest 覆盖配置、命令解析、字段转换和报单参数构造。

## 12. 建议执行顺序

```text
0. **门禁**：验证 openctp-ctpopt 在 Windows 下对 SOPT 接口的兼容性 (已通过，见门禁检查点)；
1. 初始化 uv / pyproject 项目，创建 .env.example 和 config.example.yaml；
2. 实现配置加载和边界校验，写单元测试；
3. 实现日志初始化模块；
4. 实现命令解析和交互式 CLI 循环，写单元测试；
5. 接入 openctp-ctpopt 交易 API：连接、认证、登录；
6. 实现查询类命令 (合约/资金/持仓)，写单元测试；
7. 接入 openctp-ctpopt 行情 API：连接、登录、订阅、退订；
8. 实现测试下单/撤单安全闸门，写单元测试；
9. 实现手动重连/重登命令；
10. 补充 pytest 内部逻辑测试 (字段转换、报单参数)；
11. 使用仿真环境手工联调完整链路。
```

所有编码步骤遵循 TDD：先写测试，确认失败，再写实现，确认通过。

## 13. 敏感信息规则

本设计文档不得保存真实认证码、账号、密码、IP、端口等敏感接入信息。

真实接入信息只应存在于本地未提交的 `.env` 文件或用户本地安全存储中。提交到 Git 的示例文件只能使用占位符。
