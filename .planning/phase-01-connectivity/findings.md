# phase-01-connectivity 调研记录

## 门禁验证结果

- PyPI 包名确认为 `openctp-ctpopt`（非 `open-ctp`），版本 `3.7.3.1` 在 Python 3.13.7 上安装成功。
- 导入路径：
  - `from openctp_ctpopt import soptthosttraderapi` — 交易 API
  - `from openctp_ctpopt import soptthostmduserapi` — 行情 API
- 关键类确认存在：
  - 交易：`CThostFtdcTraderApi` / `CThostFtdcTraderSpi`（含 `ReqAuthenticate`、`ReqUserLogin`、`ReqOrderInsert`、`ReqOrderAction`、`ReqQryInstrument`、`ReqQryTradingAccount`、`ReqQryInvestorPosition` 等）
  - 行情：`CThostFtdcMdApi` / `CThostFtdcMdSpi`（含 `SubscribeMarketData`、`UnSubscribeMarketData`、`OnRtnDepthMarketData` 等）
- 方案 B（ctypes 直调 SOPT dll）已不需要。

## 实施计划审查发现

实施计划编写完成后经 `verification-before-completion` 技能审查，发现以下设计与计划间的差距并已修复：

1. **行情 tick 控制台显示缺失**：已在 `MdSpi.OnRtnDepthMarketData` 中添加 `print` 摘要逻辑。
2. **查询超时未打印 request_id**：三个 query 方法超时时增加 `print` 提示。
3. **行情断开未提示**：通过 `on_disconnected` lambda 打印断开原因。
4. **优雅退出未先退订**：`_shutdown` 增加 `unsubscribe_all()` 调用。
5. **退出时未关闭日志句柄**：`_shutdown` 遍历 logging handlers close + remove。
6. **撤单字段不完整**：`handle_cancel` 补全 `BrokerID`/`InvestorID`/`FrontID`/`SessionID`/`ActionFlag`。

低优先级未修复：
- 彩色控制台输出（第一阶段非阻塞）
- cancel 缺少 InstrumentID（设计只定义 `cancel <order-reference>`，联调时调整）

## 关键决策

- 技术栈：Python 3.13 + openctp-ctpopt + uv + pyproject.toml + pytest + stdlib cmd
- 程序形态：交互式 CLI 测试终端
- CLI 框架：stdlib `cmd`，零依赖
- 配置：`.env`（敏感）+ `config.yaml`（非敏感）
- GBK 编码：CTP 回调中的 `ErrorMsg`、`InstrumentName` 等字段为 GBK 编码，converters 中需要 `.encode('gbk')` / `.decode('gbk')` 处理
- 第一版不做：自动策略、Web 后台、数据库持久化、行情落库
