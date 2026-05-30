# sopt-connector

SOPT/CTP 股票期权仿真接口连通性测试程序。

## 环境要求

- Python >= 3.13

## 安装

```bash
# 安装依赖
pip install -e .
# 或使用 uv
uv sync
```

## 配置

1. 复制 `.env copy.example` 为 `.env`，填入仿真实盘环境凭证：

```bash
cp ".env copy.example" .env
```

`.env` 内容：

| 变量 | 说明 |
|------|------|
| `SOPT_BROKER_ID` | 经纪商标识 |
| `SOPT_APP_ID` | 应用 ID |
| `SOPT_AUTH_CODE` | 授权码 |
| `SOPT_TRADE_FRONT` | 交易前置地址（tcp://ip:port） |
| `SOPT_MD_FRONT` | 行情前置地址（tcp://ip:port） |
| `SOPT_USER_ID` | 用户 ID |
| `SOPT_PASSWORD` | 密码 |

2. `config.yaml` 已提供默认值，按需修改日志级别、超时等参数。

## 运行

```bash
python -m sopt_connector
```

进入交互终端后可使用以下命令：

| 命令 | 说明 |
|------|------|
| `query-instruments` | 查询合约列表 |
| `query-account` | 查询资金账户 |
| `query-position` | 查询持仓 |
| `subscribe <合约>` | 订阅行情 |
| `unsubscribe <合约>` | 退订行情 |
| `order-test <合约> <buy/sell> <open/close> <price> <vol>` | 测试限价委托 |
| `cancel <报单引用>` | 撤单 |
| `reconnect-trade` | 重新连接交易前置 |
| `reconnect-md` | 重新连接行情前置 |
| `relogin-trade` | 重新登录交易 |
| `relogin-md` | 重新登录行情 |
| `exit` / `Ctrl+D` / `Ctrl+C` | 退出 |
