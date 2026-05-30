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

## 关键决策

- 技术栈：Python 3.13 + openctp-ctpopt + uv + pyproject.toml + pytest + stdlib cmd
- 程序形态：交互式 CLI 测试终端
- CLI 框架：stdlib `cmd`，零依赖
- 配置：`.env`（敏感）+ `config.yaml`（非敏感）
- GBK 编码：CTP 回调中的 `ErrorMsg`、`InstrumentName` 等字段为 GBK 编码，converters 中需要 `.encode('gbk')` / `.decode('gbk')` 处理
- 第一版不做：自动策略、Web 后台、数据库持久化、行情落库
