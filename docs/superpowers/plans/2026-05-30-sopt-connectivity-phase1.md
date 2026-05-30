# SOPT/CTP 股票期权仿真接口连通性测试程序 — 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现一个最小可用的 SOPT/CTP 股票期权仿真接口连通性测试程序，验证交易前置和行情前置的基础链路。

**Architecture:** 交互式 CLI 测试终端 (stdlib `cmd`)，通过 openctp-ctpopt 封装连接 SOPT/CTP 仿真交易和行情接口。配置分两层（`.env` 敏感 + `config.yaml` 非敏感），日志分三通道（控制台摘要 + trade-events JSONL + md-events JSONL）。所有 CTP 回调采用 threading.Event + queue 同步模式适配同步 CLI。默认开启安全闸门，下单需二次确认。

**Tech Stack:** Python 3.13, openctp-ctpopt==3.7.3.1, uv, pyproject.toml, pytest, stdlib cmd

---

## 文件结构总览

```
sopt-connector/
  pyproject.toml                        # [创建] 项目元数据和依赖
  .env.example                          # [创建] 敏感配置模板
  config.example.yaml                   # [创建] 非敏感配置模板

  src/sopt_connector/
    __init__.py                         # [创建]
    __main__.py                         # [创建] 入口: python -m sopt_connector
    cli.py                             # [创建] cmd.Cmd 交互循环 + main()
    config.py                          # [创建] .env + yaml 加载与校验
    logging_setup.py                   # [创建] 控制台 + JSONL 文件日志

    sopt/
      __init__.py                      # [创建]
      trade.py                        # [创建] 交易 API 适配 (TraderSpi + TradeSession)
      market_data.py                  # [创建] 行情 API 适配 (MdSpi + MarketDataSession)
      models.py                       # [创建] 内部数据模型 (dataclass)
      converters.py                   # [创建] CTP 回调对象 <-> dict 转换 + GBK 处理

    commands/
      __init__.py                     # [创建]
      parser.py                       # [创建] 命令参数解析
      handlers.py                     # [创建] 命令到 API 调用的调度

  tests/
    test_config.py                    # [创建] 配置加载边界校验
    test_commands.py                  # [创建] 命令解析逻辑
    test_converters.py                # [创建] 字段转换 + GBK 解码
    test_order_params.py              # [创建] 报单参数构造
```

职责说明：
- `cli.py`：启动流程 + 交互式 cmd 循环
- `config.py`：加载 `.env` + `config.yaml`，边界校验
- `logging_setup.py`：三通道日志初始化
- `sopt/trade.py`：交易 API 封装（连接、认证、登录、查询、报单、撤单），回调用 Event/Queue 同步
- `sopt/market_data.py`：行情 API 封装（连接、登录、订阅、退订）
- `sopt/models.py`：内部数据模型 dataclass
- `sopt/converters.py`：CTP 回调对象转 dict，GBK bytes -> str
- `commands/parser.py`：命令参数解析（纯函数，可测试）
- `commands/handlers.py`：命令调度（调用 trade/market_data 方法）
- `__main__.py`：`python -m sopt_connector` 入口

---

### Task 1: 项目骨架初始化

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`
- Create: `config.example.yaml`
- Create: `src/sopt_connector/__init__.py`
- Create: `src/sopt_connector/sopt/__init__.py`
- Create: `src/sopt_connector/commands/__init__.py`

- [ ] **Step 1: 创建 `pyproject.toml`**

```toml
[project]
name = "sopt-connector"
version = "0.1.0"
description = "SOPT/CTP 股票期权仿真接口连通性测试程序"
requires-python = ">=3.13"
dependencies = [
    "openctp-ctpopt==3.7.3.1",
    "python-dotenv>=1.0",
    "pyyaml>=6.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
```

- [ ] **Step 2: 创建 `.env.example`**

```
# SOPT/CTP 仿真环境敏感配置
# 复制为 .env 并填入真实值
SOPT_BROKER_ID=your_broker_id
SOPT_APP_ID=your_app_id
SOPT_AUTH_CODE=your_auth_code
SOPT_TRADE_FRONT=tcp://ip:port
SOPT_MD_FRONT=tcp://ip:port
SOPT_USER_ID=your_user_id
SOPT_PASSWORD=your_password
```

- [ ] **Step 3: 创建 `config.example.yaml`**

```yaml
# SOPT 测试终端非敏感配置
log_level: INFO
log_dir: logs
enable_trading: false
default_exchange_id: SSE
request_timeout_seconds: 10
```

- [ ] **Step 4: 创建三个 `__init__.py`**

```python
# src/sopt_connector/__init__.py - 空文件
```

```python
# src/sopt_connector/sopt/__init__.py - 空文件
```

```python
# src/sopt_connector/commands/__init__.py - 空文件
```

- [ ] **Step 5: 创建目录结构并安装依赖**

```bash
# src 和 tests 目录已由上述文件创建时自动建立
# 创建剩余目录
mkdir -p src/sopt_connector/sopt src/sopt_connector/commands tests

# 初始化 uv 虚拟环境
uv venv
uv pip install -e ".[dev]"
```

Verify:
```bash
uv run python -c "from openctp_ctpopt import soptthosttraderapi; print('trade API OK')"
uv run python -c "from openctp_ctpopt import soptthostmduserapi; print('MD API OK')"
```

Expected:
```
trade API OK
MD API OK
```

- [ ] **Step 6: 提交**

```bash
git add pyproject.toml .env.example config.example.yaml src/ tests/
git commit -m "feat: 初始化项目骨架和依赖配置"
```

---

### Task 2: 配置加载模块 (TDD)

**Files:**
- Create: `src/sopt_connector/config.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: 写测试 `tests/test_config.py`**

```python
import pytest
import os
from pathlib import Path
from sopt_connector.config import load_config, validate_config


def test_missing_required_env_raises(tmp_path):
    """缺少必要环境变量应抛出清晰错误"""
    env_file = tmp_path / ".env"
    env_file.write_text("SOPT_BROKER_ID=test\n")
    # 缺少 SOPT_APP_ID, SOPT_AUTH_CODE, SOPT_TRADE_FRONT, SOPT_MD_FRONT,
    # SOPT_USER_ID, SOPT_PASSWORD
    with pytest.raises(ValueError, match="SOPT_APP_ID"):
        load_config(
            env_path=str(env_file),
            config_path=None,  # 跳过 config.yaml
        )


def test_enable_trading_default_false(tmp_path):
    """不设置 enable_trading 时默认为 false"""
    env_file = tmp_path / ".env"
    env_file.write_text("\n".join([
        "SOPT_BROKER_ID=test",
        "SOPT_APP_ID=test",
        "SOPT_AUTH_CODE=test",
        "SOPT_TRADE_FRONT=tcp://127.0.0.1:4605",
        "SOPT_MD_FRONT=tcp://127.0.0.1:4705",
        "SOPT_USER_ID=test",
        "SOPT_PASSWORD=test",
    ]))
    config = load_config(env_path=str(env_file), config_path=None)
    assert config["enable_trading"] is False


def test_enable_trading_true_when_set(tmp_path):
    """配置文件设置 enable_trading=true 应生效"""
    env_file = tmp_path / ".env"
    env_file.write_text("\n".join([
        "SOPT_BROKER_ID=test",
        "SOPT_APP_ID=test",
        "SOPT_AUTH_CODE=test",
        "SOPT_TRADE_FRONT=tcp://127.0.0.1:4605",
        "SOPT_MD_FRONT=tcp://127.0.0.1:4705",
        "SOPT_USER_ID=test",
        "SOPT_PASSWORD=test",
    ]))
    config_file = tmp_path / "config.yaml"
    config_file.write_text("enable_trading: true\n")
    config = load_config(env_path=str(env_file), config_path=str(config_file))
    assert config["enable_trading"] is True


def test_front_address_format_invalid(tmp_path):
    """front 地址必须为 tcp:// 或 ssl:// 开头"""
    env_file = tmp_path / ".env"
    env_file.write_text("\n".join([
        "SOPT_BROKER_ID=test",
        "SOPT_APP_ID=test",
        "SOPT_AUTH_CODE=test",
        "SOPT_TRADE_FRONT=http://127.0.0.1:4605",
        "SOPT_MD_FRONT=tcp://127.0.0.1:4705",
        "SOPT_USER_ID=test",
        "SOPT_PASSWORD=test",
    ]))
    with pytest.raises(ValueError, match="SOPT_TRADE_FRONT.*tcp://.*ssl://"):
        load_config(env_path=str(env_file), config_path=None)


def test_default_values_merged(tmp_path):
    """未在 config.yaml 中指定的字段应使用默认值"""
    env_file = tmp_path / ".env"
    env_file.write_text("\n".join([
        "SOPT_BROKER_ID=test",
        "SOPT_APP_ID=test",
        "SOPT_AUTH_CODE=test",
        "SOPT_TRADE_FRONT=tcp://127.0.0.1:4605",
        "SOPT_MD_FRONT=tcp://127.0.0.1:4705",
        "SOPT_USER_ID=test",
        "SOPT_PASSWORD=test",
    ]))
    config = load_config(env_path=str(env_file), config_path=None)
    assert config["log_level"] == "INFO"
    assert config["log_dir"] == "logs"
    assert config["request_timeout_seconds"] == 10
    assert config["default_exchange_id"] == "SSE"
```

- [ ] **Step 2: 运行测试确认失败**

```bash
uv run pytest tests/test_config.py -v
```

Expected:
```
FAILED ... - ImportError: cannot import name 'load_config' from 'sopt_connector.config'
```

- [ ] **Step 3: 写实现 `src/sopt_connector/config.py`**

```python
import os
from pathlib import Path
from dotenv import load_dotenv

REQUIRED_ENV_FIELDS = [
    "SOPT_BROKER_ID",
    "SOPT_APP_ID",
    "SOPT_AUTH_CODE",
    "SOPT_TRADE_FRONT",
    "SOPT_MD_FRONT",
    "SOPT_USER_ID",
    "SOPT_PASSWORD",
]

DEFAULT_CONFIG = {
    "log_level": "INFO",
    "log_dir": "logs",
    "enable_trading": False,
    "default_exchange_id": "SSE",
    "request_timeout_seconds": 10,
}


def load_config(env_path=None, config_path=None):
    """加载 .env 和 config.yaml，合并返回配置字典。

    Args:
        env_path: .env 文件路径，None 表示使用默认查找。
        config_path: config.yaml 文件路径，None 表示不使用 yaml 配置。
    """
    # 加载 .env
    if env_path:
        load_dotenv(env_path, override=True)
    else:
        load_dotenv(override=True)

    env_config = {}
    missing = []
    for key in REQUIRED_ENV_FIELDS:
        val = os.environ.get(key)
        if val:
            env_config[key] = val
        else:
            missing.append(key)

    if missing:
        raise ValueError(f"缺少必要的环境变量: {', '.join(missing)}")

    # 校验 front 地址格式
    for front_key in ["SOPT_TRADE_FRONT", "SOPT_MD_FRONT"]:
        addr = env_config[front_key]
        if not (addr.startswith("tcp://") or addr.startswith("ssl://")):
            raise ValueError(
                f"{front_key} 必须以 tcp:// 或 ssl:// 开头，当前值: {addr}"
            )

    # 加载 config.yaml
    file_config = {}
    if config_path:
        import yaml
        with open(config_path, encoding="utf-8") as f:
            file_config = yaml.safe_load(f) or {}

    # 合并：环境变量优先
    result = {**DEFAULT_CONFIG, **file_config, **env_config}
    return result


def validate_config(config):
    """运行时校验（可选），暂不实现复杂逻辑。"""
    pass
```

- [ ] **Step 4: 运行测试确认通过**

```bash
uv run pytest tests/test_config.py -v
```

Expected:
```
PASSED  (5 passed)
```

- [ ] **Step 5: 提交**

```bash
git add src/sopt_connector/config.py tests/test_config.py
git commit -m "feat: 实现配置加载模块，含 .env 和 yaml 校验"
```

---

### Task 3: 日志初始化模块

**Files:**
- Create: `src/sopt_connector/logging_setup.py`

- [ ] **Step 1: 写实现 `src/sopt_connector/logging_setup.py`**

```python
import os
import sys
import json
import logging
from pathlib import Path
from datetime import datetime


class JsonlHandler(logging.Handler):
    """JSONL 格式文件日志 handler。"""

    def __init__(self, filename):
        super().__init__()
        os.makedirs(os.path.dirname(filename) or ".", exist_ok=True)
        self.file = open(filename, "a", encoding="utf-8")

    def emit(self, record):
        try:
            msg = self.format(record)
            self.file.write(msg + "\n")
            self.file.flush()
        except Exception:
            self.handleError(record)

    def close(self):
        if self.file and not self.file.closed:
            self.file.close()
        super().close()


def jsonl_format(record):
    """将 LogRecord 格式化为 JSON 行。"""
    obj = {
        "time": datetime.fromtimestamp(record.created).isoformat(),
        "level": record.levelname,
        "logger": record.name,
        "message": record.getMessage(),
    }
    if hasattr(record, "extra_fields"):
        obj.update(record.extra_fields)
    return json.dumps(obj, ensure_ascii=False)


def setup_logging(log_dir="logs", log_level="INFO"):
    """初始化三个日志通道。

    Returns:
        tuple: (app_logger, trade_logger, md_logger)
    """
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    level = getattr(logging, log_level.upper(), logging.INFO)

    # --- app.log: 程序生命周期 ---
    app_logger = logging.getLogger("app")
    app_logger.setLevel(level)

    app_jsonl = JsonlHandler(str(log_dir / "app.log"))
    app_jsonl.setFormatter(logging.Formatter("%(message)s"))
    app_jsonl.jsonl_format = jsonl_format
    # 包装 format 方法
    original_format = app_jsonl.format
    app_jsonl.format = lambda r: jsonl_format(r)
    app_logger.addHandler(app_jsonl)

    # --- trade-events.log: 交易 API 回调 ---
    trade_logger = logging.getLogger("trade")
    trade_logger.setLevel(level)

    trade_jsonl = JsonlHandler(str(log_dir / "trade-events.log"))
    trade_jsonl.format = lambda r: jsonl_format(r)
    trade_logger.addHandler(trade_jsonl)

    # --- md-events.log: 行情 API 回调 ---
    md_logger = logging.getLogger("md")
    md_logger.setLevel(level)

    md_jsonl = JsonlHandler(str(log_dir / "md-events.log"))
    md_jsonl.format = lambda r: jsonl_format(r)
    md_logger.addHandler(md_jsonl)

    return app_logger, trade_logger, md_logger
```

**注意：** CTP 回调日志记录不在本模块实现，本模块只提供 logger 实例。回调日志在 `sopt/trade.py` 和 `sopt/market_data.py` 中通过 `trade_logger.info(msg, extra=...)` 调用。

- [ ] **Step 2: 验证模块可导入**

```bash
uv run python -c "from sopt_connector.logging_setup import setup_logging; print('logging OK')"
```

Expected: `logging OK`

- [ ] **Step 3: 提交**

```bash
git add src/sopt_connector/logging_setup.py
git commit -m "feat: 实现 JSONL 三通道日志模块"
```

---

### Task 4: 数据模型和字段转换 (TDD)

**Files:**
- Create: `src/sopt_connector/sopt/models.py`
- Create: `src/sopt_connector/sopt/converters.py`
- Create: `tests/test_converters.py`

- [ ] **Step 1: 写测试 `tests/test_converters.py`**

```python
import pytest
from sopt_connector.sopt.converters import field_to_dict


class FakeCTPObject:
    """模拟 CTP 回调对象的属性访问。"""
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


def test_field_to_dict_simple():
    """普通字符串字段应原样提取。"""
    obj = FakeCTPObject(InstrumentID="510050.SH", ExchangeID="SSE")
    result = field_to_dict(obj, ["InstrumentID", "ExchangeID"])
    assert result == {"InstrumentID": "510050.SH", "ExchangeID": "SSE"}


def test_field_to_dict_with_none():
    """None 字段应保留为 None。"""
    obj = FakeCTPObject(InstrumentID="510050.SH", ExchangeID=None)
    result = field_to_dict(obj, ["InstrumentID", "ExchangeID"])
    assert result["ExchangeID"] is None


def test_field_to_dict_gbk_decode():
    """GBK 编码的 bytes 字段应解码为 str。"""
    obj = FakeCTPObject(ErrorMsg="测试错误".encode("gbk"))
    result = field_to_dict(obj, ["ErrorMsg"])
    assert result["ErrorMsg"] == "测试错误"


def test_field_to_dict_int_float():
    """数值字段应原样保留。"""
    obj = FakeCTPObject(Volume=100, Price=1.5)
    result = field_to_dict(obj, ["Volume", "Price"])
    assert result["Volume"] == 100
    assert result["Price"] == 1.5


def test_field_to_dict_select_fields():
    """只提取指定字段列表中的字段。"""
    obj = FakeCTPObject(A=1, B=2, C=3)
    result = field_to_dict(obj, ["A", "C"])
    assert "A" in result
    assert "C" in result
    assert "B" not in result


def test_field_to_dict_empty_fields():
    """空字段列表返回空字典。"""
    obj = FakeCTPObject(A=1)
    result = field_to_dict(obj, [])
    assert result == {}
```

- [ ] **Step 2: 运行测试确认失败**

```bash
uv run pytest tests/test_converters.py -v
```

Expected: `FAILED ... - ImportError: cannot import name 'field_to_dict'`

- [ ] **Step 3: 写实现 `src/sopt_connector/sopt/converters.py`**

```python
from typing import Any


def field_to_dict(obj, fields: list[str]) -> dict[str, Any]:
    """将 CTP 回调对象中的指定字段提取为 dict。

    处理 GBK bytes -> str 自动解码。
    """
    result = {}
    for field in fields:
        value = getattr(obj, field, None)
        if isinstance(value, bytes):
            value = value.decode("gbk")
        result[field] = value
    return result


def ctp_error_info(error_id: int, error_msg: Any) -> dict:
    """格式化 CTP 错误信息。"""
    if isinstance(error_msg, bytes):
        error_msg = error_msg.decode("gbk", errors="replace")
    return {"ErrorID": error_id, "ErrorMsg": error_msg}
```

- [ ] **Step 4: 写 `src/sopt_connector/sopt/models.py`**

```python
from dataclasses import dataclass
from typing import Optional


@dataclass
class Instrument:
    instrument_id: str
    exchange_id: str
    instrument_name: str
    product_class: Optional[str] = None
    strike_price: float = 0.0
    options_type: Optional[str] = None  # "call" 或 "put"
    volume_multiple: int = 1


@dataclass
class AccountInfo:
    account_id: str
    available: float = 0.0
    balance: float = 0.0
    frozen: float = 0.0


@dataclass
class Position:
    instrument_id: str
    exchange_id: str
    position_direction: str = ""
    volume: int = 0
    available_volume: int = 0
    position_cost: float = 0.0
```

- [ ] **Step 5: 运行测试确认通过**

```bash
uv run pytest tests/test_converters.py -v
```

Expected:
```
PASSED  (6 passed)
```

- [ ] **Step 6: 提交**

```bash
git add src/sopt_connector/sopt/converters.py src/sopt_connector/sopt/models.py tests/test_converters.py
git commit -m "feat: 实现数据模型和 CTP 字段转换模块"
```

---

### Task 5: 命令解析 (TDD)

**Files:**
- Create: `src/sopt_connector/commands/parser.py`
- Create: `tests/test_commands.py`

- [ ] **Step 1: 写测试 `tests/test_commands.py`**

```python
import pytest
from sopt_connector.commands.parser import (
    parse_subscribe,
    parse_unsubscribe,
    parse_order_test,
    parse_cancel,
)


class TestSubscribe:
    def test_valid(self):
        result = parse_subscribe("510050.SH")
        assert result == {"instrument_id": "510050.SH"}

    def test_empty(self):
        assert parse_subscribe("") is None

    def test_extra_args(self):
        """subscribe 只接受一个参数，多余应失败。"""
        assert parse_subscribe("510050.SH 600036.SH") is None

    def test_whitespace(self):
        result = parse_subscribe("  510050.SH  ")
        assert result == {"instrument_id": "510050.SH"}


class TestUnsubscribe:
    def test_valid(self):
        result = parse_unsubscribe("510050.SH")
        assert result == {"instrument_id": "510050.SH"}

    def test_empty(self):
        assert parse_unsubscribe("") is None


class TestOrderTest:
    def test_valid_buy_open(self):
        result = parse_order_test("510050C2403M02800 buy open 1.5 10")
        assert result["instrument_id"] == "510050C2403M02800"
        assert result["direction"] == "buy"
        assert result["offset"] == "open"
        assert result["price"] == 1.5
        assert result["volume"] == 10

    def test_valid_sell_close(self):
        result = parse_order_test("510050C2403M02800 sell close 2.0 5")
        assert result["direction"] == "sell"
        assert result["offset"] == "close"
        assert result["price"] == 2.0
        assert result["volume"] == 5

    def test_empty(self):
        assert parse_order_test("") is None

    def test_missing_args(self):
        assert parse_order_test("510050C2403M02800 buy open 1.5") is None

    def test_invalid_price(self):
        assert parse_order_test("510050C2403M02800 buy open abc 10") is None

    def test_invalid_volume(self):
        assert parse_order_test("510050C2403M02800 buy open 1.5 abc") is None

    def test_invalid_direction(self):
        """direction 只能为 buy 或 sell。"""
        assert parse_order_test("510050C2403M02800 hold open 1.5 10") is None

    def test_invalid_offset(self):
        """offset 只能为 open 或 close。"""
        assert parse_order_test("510050C2403M02800 buy both 1.5 10") is None


class TestCancel:
    def test_valid(self):
        result = parse_cancel("12345")
        assert result == {"order_ref": "12345"}

    def test_empty(self):
        assert parse_cancel("") is None

    def test_extra_args(self):
        assert parse_cancel("12345 67890") is None
```

- [ ] **Step 2: 运行测试确认失败**

```bash
uv run pytest tests/test_commands.py -v
```

Expected: `FAILED ... - ImportError`

- [ ] **Step 3: 写实现 `src/sopt_connector/commands/parser.py`**

```python
from typing import Optional


def _single_arg(args: str) -> Optional[str]:
    """解析单参数命令，返回参数值或 None。"""
    parts = args.strip().split()
    if len(parts) != 1:
        return None
    return parts[0]


def parse_subscribe(args: str) -> Optional[dict]:
    """解析: subscribe <InstrumentID>"""
    instrument_id = _single_arg(args)
    if instrument_id is None:
        return None
    return {"instrument_id": instrument_id}


def parse_unsubscribe(args: str) -> Optional[dict]:
    """解析: unsubscribe <InstrumentID>"""
    return parse_subscribe(args)


def parse_order_test(args: str) -> Optional[dict]:
    """解析: order-test <InstrumentID> <buy/sell> <open/close> <price> <volume>"""
    parts = args.strip().split()
    if len(parts) != 5:
        return None

    instrument_id, direction, offset, price_str, volume_str = parts

    if direction not in ("buy", "sell"):
        return None
    if offset not in ("open", "close"):
        return None

    try:
        price = float(price_str)
        volume = int(volume_str)
    except ValueError:
        return None

    if volume <= 0 or price <= 0:
        return None

    return {
        "instrument_id": instrument_id,
        "direction": direction,
        "offset": offset,
        "price": price,
        "volume": volume,
    }


def parse_cancel(args: str) -> Optional[dict]:
    """解析: cancel <order-reference>"""
    order_ref = _single_arg(args)
    if order_ref is None:
        return None
    return {"order_ref": order_ref}
```

- [ ] **Step 4: 运行测试确认通过**

```bash
uv run pytest tests/test_commands.py -v
```

Expected:
```
PASSED  (12 passed)
```

- [ ] **Step 5: 提交**

```bash
git add src/sopt_connector/commands/parser.py tests/test_commands.py
git commit -m "feat: 实现命令解析模块"
```

---

### Task 6: 交互式 CLI 循环

**Files:**
- Create: `src/sopt_connector/cli.py`
- Create: `src/sopt_connector/__main__.py`

**前提:**
- Task 2 (config.py)、Task 3 (logging_setup.py) 已完成
- Task 7-11 的 API 和命令 handler 尚未实现，cli.py 中的命令体先用 `print("TODO: ...")` 占位

- [ ] **Step 1: 写 `src/sopt_connector/cli.py`**

```python
import sys
import cmd
import signal
from pathlib import Path

from sopt_connector.config import load_config
from sopt_connector.logging_setup import setup_logging


class SOPTConsole(cmd.Cmd):
    """SOPT 仿真接口测试终端。"""

    intro = "=" * 50 + "\n  SOPT/CTP 股票期权仿真接口测试终端 v0.1\n" + "=" * 50
    prompt = "sopt> "

    def __init__(self, config, trade_logger, md_logger, app_logger):
        super().__init__()
        self.config = config
        self.trade_logger = trade_logger
        self.md_logger = md_logger
        self.app_logger = app_logger
        self.trade_session = None  # Task 7 后赋值
        self.md_session = None     # Task 9 后赋值

    # --- 查询命令 ---
    def do_query_instruments(self, arg):
        """查询合约列表"""
        print("[QUERY] 查询合约 (TODO)")

    def do_query_account(self, arg):
        """查询资金账户"""
        print("[QUERY] 查询资金 (TODO)")

    def do_query_position(self, arg):
        """查询持仓"""
        print("[QUERY] 查询持仓 (TODO)")

    # --- 行情命令 ---
    def do_subscribe(self, arg):
        """订阅行情: subscribe <InstrumentID>"""
        print(f"[MD] 订阅行情: {arg} (TODO)")

    def do_unsubscribe(self, arg):
        """退订行情: unsubscribe <InstrumentID>"""
        print(f"[MD] 退订行情: {arg} (TODO)")

    # --- 交易命令 ---
    def do_order_test(self, arg):
        """测试限价委托: order-test <InstrumentID> <buy/sell> <open/close> <price> <volume>"""
        print(f"[ORDER] 测试委托: {arg} (TODO)")

    def do_cancel(self, arg):
        """撤单: cancel <order-reference>"""
        print(f"[ORDER] 撤单: {arg} (TODO)")

    # --- 重连命令 ---
    def do_reconnect_trade(self, arg):
        """重新连接交易前置"""
        print("[TRADE] 重连交易前置 (TODO)")

    def do_reconnect_md(self, arg):
        """重新连接行情前置"""
        print("[MD] 重连行情前置 (TODO)")

    def do_relogin_trade(self, arg):
        """重新登录交易"""
        print("[TRADE] 重登交易 (TODO)")

    def do_relogin_md(self, arg):
        """重新登录行情"""
        print("[MD] 重登行情 (TODO)")

    # --- 退出 ---
    def do_exit(self, arg):
        """退出程序"""
        print("正在退出...")
        self._shutdown()
        return True

    def do_EOF(self, arg):
        """Ctrl+D 退出"""
        print()
        return self.do_exit(arg)

    def _shutdown(self):
        """释放资源。"""
        # Task 7, 9 完成后补充 release 调用
        pass


def main():
    """启动流程。"""
    # 1. 加载配置
    config_path = Path("config.yaml")
    config = load_config(
        config_path=str(config_path) if config_path.exists() else None,
    )

    # 2. 初始化日志
    app_logger, trade_logger, md_logger = setup_logging(
        log_dir=config.get("log_dir", "logs"),
        log_level=config.get("log_level", "INFO"),
    )

    app_logger.info("程序启动", extra={"action": "startup"})
    app_logger.info("配置加载完成", extra={"broker": config.get("SOPT_BROKER_ID")})

    # 3. 连接交易前置 (Task 7 后实现)
    # trade_session = TradeSession(config, trade_logger)
    # trade_session.connect()

    # 4. 连接行情前置 (Task 9 后实现)
    # md_session = MarketDataSession(config, md_logger)
    # md_session.connect()

    # 5. 进入交互循环
    console = SOPTConsole(config, trade_logger, md_logger, app_logger)
    try:
        console.cmdloop()
    except KeyboardInterrupt:
        print("\n[APP] 收到 Ctrl+C，退出中...")
        console._shutdown()

    app_logger.info("程序退出", extra={"action": "shutdown"})


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 写 `src/sopt_connector/__main__.py`**

```python
from sopt_connector.cli import main

main()
```

- [ ] **Step 3: 验证可启动和退出**

```bash
# 准备最小 .env（前端地址可用任意 tcp:// 占位，仅验证启动流程）
cp .env.example .env
# ... 自行填入有效占位值

# 验证模块启动和 exit 命令
echo "exit" | uv run python -m sopt_connector
```

Expected: 无报错，打印 intro 和 "正在退出...".

```bash
# 验证 Ctrl+C (KeyboardInterrupt) 处理
timeout 2 uv run python -m sopt_connector || true
```

- [ ] **Step 4: 提交**

```bash
git add src/sopt_connector/cli.py src/sopt_connector/__main__.py
git commit -m "feat: 实现交互式 CLI 循环骨架"
```

---

### Task 7: 交易 API 适配（连接、认证、登录）

**Files:**
- Modify: `src/sopt_connector/sopt/trade.py` (Create)
- Modify: `src/sopt_connector/cli.py`（集成启动流程）

- [ ] **Step 1: 写 `src/sopt_connector/sopt/trade.py`**

```python
import threading
import queue
import time
from typing import Optional

from openctp_ctpopt import soptthosttraderapi
from sopt_connector.sopt.converters import field_to_dict, ctp_error_info

# 常用查询字段
INSTRUMENT_FIELDS = [
    "InstrumentID", "ExchangeID", "InstrumentName", "ProductClass",
    "StrikePrice", "OptionsType", "VolumeMultiple",
]
ACCOUNT_FIELDS = [
    "AccountID", "Available", "Balance", "FrozenCash", "FrozenMargin",
]
POSITION_FIELDS = [
    "InstrumentID", "ExchangeID", "PosiDirection", "Position",
    "YdPosition", "TodayPosition", "PositionCost",
]
ORDER_RTN_FIELDS = [
    "OrderRef", "FrontID", "SessionID", "OrderStatus", "VolumeTraded",
    "VolumeTotalOriginal", "InstrumentID", "ExchangeID",
]


class TraderSpi(soptthosttraderapi.CThostFtdcTraderSpi):
    """交易 API 回调实现。"""

    def __init__(self):
        super().__init__()
        self.connected = threading.Event()
        self.authenticated = threading.Event()
        self.logged_in = threading.Event()
        self.query_results = queue.Queue()
        self.order_results = queue.Queue()
        self.error_info: Optional[tuple] = None
        self.front_id = 0
        self.session_id = 0
        self.order_ref = 0

    def OnFrontConnected(self):
        self.connected.set()

    def OnFrontDisconnected(self, nReason: int):
        self.connected.clear()
        self.authenticated.clear()
        self.logged_in.clear()

    def OnRspAuthenticate(self, pRspAuthenticateField, pRspInfo, nRequestID, bIsLast):
        if pRspInfo.ErrorID == 0:
            self.authenticated.set()
        else:
            self.error_info = ctp_error_info(pRspInfo.ErrorID, pRspInfo.ErrorMsg)

    def OnRspUserLogin(self, pRspUserLoginField, pRspInfo, nRequestID, bIsLast):
        if pRspInfo.ErrorID == 0:
            self.front_id = pRspUserLoginField.FrontID
            self.session_id = pRspUserLoginField.SessionID
            self.order_ref = int(pRspUserLoginField.MaxOrderRef)
            self.logged_in.set()
        else:
            self.error_info = ctp_error_info(pRspInfo.ErrorID, pRspInfo.ErrorMsg)

    def OnRspQryInstrument(self, pInstrument, pRspInfo, nRequestID, bIsLast):
        if pRspInfo.ErrorID == 0:
            self.query_results.put(("instrument", field_to_dict(pInstrument, INSTRUMENT_FIELDS)))
        if bIsLast:
            self.query_results.put(("_done", None))

    def OnRspQryTradingAccount(self, pAccount, pRspInfo, nRequestID, bIsLast):
        if pRspInfo.ErrorID == 0:
            self.query_results.put(("account", field_to_dict(pAccount, ACCOUNT_FIELDS)))
        if bIsLast:
            self.query_results.put(("_done", None))

    def OnRspQryInvestorPosition(self, pPosition, pRspInfo, nRequestID, bIsLast):
        if pRspInfo.ErrorID == 0:
            self.query_results.put(("position", field_to_dict(pPosition, POSITION_FIELDS)))
        if bIsLast:
            self.query_results.put(("_done", None))

    def OnRspOrderInsert(self, pInputOrder, pRspInfo, nRequestID, bIsLast):
        if pRspInfo.ErrorID != 0:
            self.order_results.put(("error", ctp_error_info(pRspInfo.ErrorID, pRspInfo.ErrorMsg)))

    def OnRtnOrder(self, pOrder):
        self.order_results.put(("rtn", field_to_dict(pOrder, ORDER_RTN_FIELDS)))

    def OnRspOrderAction(self, pOrderAction, pRspInfo, nRequestID, bIsLast):
        if pRspInfo.ErrorID != 0:
            self.order_results.put(("action_error", ctp_error_info(pRspInfo.ErrorID, pRspInfo.ErrorMsg)))

    def OnErrRtnOrderInsert(self, pInputOrder, pRspInfo):
        self.order_results.put(("error", ctp_error_info(pRspInfo.ErrorID, pRspInfo.ErrorMsg)))

    def OnErrRtnOrderAction(self, pOrderAction, pRspInfo):
        self.order_results.put(("action_error", ctp_error_info(pRspInfo.ErrorID, pRspInfo.ErrorMsg)))


class TradeSession:
    """管理交易 API 生命周期和请求。"""

    def __init__(self, config: dict, trade_logger):
        self.config = config
        self.logger = trade_logger
        self._api: Optional[soptthosttraderapi.CThostFtdcTraderApi] = None
        self._spi: Optional[TraderSpi] = None
        self._request_id = 0

    def connect(self, timeout: int = 10) -> bool:
        """连接交易前置。"""
        front = self.config["SOPT_TRADE_FRONT"]
        self.logger.info("交易前置连接中", extra={"front": front, "action": "connect"})

        self._api = soptthosttraderapi.CThostFtdcTraderApi.CreateFtdcTraderApi()
        self._spi = TraderSpi()
        self._api.RegisterSpi(self._spi)
        self._api.RegisterFront(front)
        self._api.SubscribePrivateTopic(soptthosttraderapi.THOST_TERT_QUICK)
        self._api.SubscribePublicTopic(soptthosttraderapi.THOST_TERT_QUICK)
        self._api.Init()

        ok = self._spi.connected.wait(timeout=timeout)
        if ok:
            self.logger.info("交易前置连接成功", extra={"action": "connect_ok"})
        else:
            self.logger.info("交易前置连接超时", extra={"action": "connect_timeout"})
        return ok

    def authenticate(self, timeout: int = 10) -> bool:
        """客户端认证。"""
        self._spi.authenticated.clear()
        self._spi.error_info = None
        self._request_id += 1

        field = soptthosttraderapi.CThostFtdcReqAuthenticateField()
        field.BrokerID = self.config["SOPT_BROKER_ID"]
        field.AppID = self.config["SOPT_APP_ID"]
        field.AuthCode = self.config["SOPT_AUTH_CODE"]
        field.UserProductInfo = "sopt-connector"

        self._api.ReqAuthenticate(field, self._request_id)
        ok = self._spi.authenticated.wait(timeout=timeout)

        if ok:
            self.logger.info("认证成功", extra={"action": "auth_ok"})
        else:
            err = self._spi.error_info or ("超时", "")
            self.logger.info(f"认证失败: {err}", extra={"action": "auth_fail", "error": str(err)})
        return ok

    def login(self, timeout: int = 10) -> bool:
        """交易登录。"""
        self._spi.logged_in.clear()
        self._spi.error_info = None
        self._request_id += 1

        field = soptthosttraderapi.CThostFtdcReqUserLoginField()
        field.BrokerID = self.config["SOPT_BROKER_ID"]
        field.UserID = self.config["SOPT_USER_ID"]
        field.Password = self.config["SOPT_PASSWORD"]

        self._api.ReqUserLogin(field, self._request_id)
        ok = self._spi.logged_in.wait(timeout=timeout)

        if ok:
            self.logger.info("交易登录成功",
                extra={"action": "login_ok", "front_id": self._spi.front_id})
        else:
            err = self._spi.error_info or ("超时", "")
            self.logger.info(f"交易登录失败: {err}", extra={"action": "login_fail", "error": str(err)})
        return ok

    def query_instruments(self, timeout: int = 15) -> list[dict]:
        """查询合约。超时时打印 request_id 和命令名。"""
        self._request_id += 1
        req_id = self._request_id
        field = soptthosttraderapi.CThostFtdcQryInstrumentField()
        self._api.ReqQryInstrument(field, req_id)
        results = self._collect_query("instrument", timeout)
        if not results:
            print(f"[QUERY] 查询超时 RequestID={req_id} command=query-instruments")
        return results

    def query_account(self, timeout: int = 15) -> Optional[dict]:
        """查询资金。超时时打印 request_id。"""
        self._request_id += 1
        req_id = self._request_id
        field = soptthosttraderapi.CThostFtdcQryTradingAccountField()
        field.BrokerID = self.config["SOPT_BROKER_ID"]
        field.InvestorID = self.config["SOPT_USER_ID"]
        self._api.ReqQryTradingAccount(field, req_id)
        results = self._collect_query("account", timeout)
        if not results:
            print(f"[QUERY] 查询超时 RequestID={req_id} command=query-account")
        return results[0] if results else None

    def query_position(self, timeout: int = 15) -> list[dict]:
        """查询持仓。超时时打印 request_id。"""
        self._request_id += 1
        req_id = self._request_id
        field = soptthosttraderapi.CThostFtdcQryInvestorPositionField()
        field.BrokerID = self.config["SOPT_BROKER_ID"]
        field.InvestorID = self.config["SOPT_USER_ID"]
        self._api.ReqQryInvestorPosition(field, req_id)
        results = self._collect_query("position", timeout)
        if not results:
            print(f"[QUERY] 查询超时 RequestID={req_id} command=query-position")
        return results

    def _collect_query(self, expected_type: str, timeout: int) -> list[dict]:
        """收集查询结果直到 _done 信号。"""
        results = []
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                remaining = deadline - time.monotonic()
                item_type, data = self._spi.query_results.get(timeout=max(0.1, remaining))
                if item_type == "_done":
                    break
                if item_type == expected_type:
                    results.append(data)
            except queue.Empty:
                break
        return results

    def insert_order(self, order_field, timeout: int = 10) -> Optional[dict]:
        """发送委托。返回委托回报 dict 或 None。"""
        self._request_id += 1
        self._api.ReqOrderInsert(order_field, self._request_id)

        try:
            item_type, data = self._spi.order_results.get(timeout=timeout)
            if item_type == "rtn":
                return data
            elif item_type == "error":
                return {"error": data}
        except queue.Empty:
            return {"error": "超时: 未收到委托回报"}
        return None

    def cancel_order(self, cancel_field, timeout: int = 10) -> Optional[dict]:
        """撤单。返回撤单结果或 None。"""
        self._request_id += 1
        self._api.ReqOrderAction(cancel_field, self._request_id)

        try:
            item_type, data = self._spi.order_results.get(timeout=timeout)
            return {"type": item_type, "data": data}
        except queue.Empty:
            return {"error": "超时: 未收到撤单回报"}
        return None

    def release(self):
        """释放交易 API 资源。"""
        if self._api:
            try:
                self._api.RegisterSpi(None)
                self._api.Release()
            except Exception as e:
                print(f"[TRADE] Release 警告: {e}")
            self._api = None
            self._spi = None
```

- [ ] **Step 2: 验证模块可导入**

```bash
uv run python -c "from sopt_connector.sopt.trade import TradeSession; print('trade module OK')"
```

Expected: `trade module OK`

- [ ] **Step 3: 提交**

```bash
git add src/sopt_connector/sopt/trade.py
git commit -m "feat: 实现交易 API 适配（连接、认证、登录、查询、报单、撤单）"
```

---

### Task 8: 查询命令集成

**Files:**
- Create: `src/sopt_connector/commands/handlers.py`
- Modify: `src/sopt_connector/cli.py`（激活查询命令 + 集成交易启动）

- [ ] **Step 1: 写 `src/sopt_connector/commands/handlers.py`**

```python
"""命令处理器：将 CLI 命令转换为 API 调用。"""


def handle_query_instruments(trade_session, logger):
    """处理查询合约。"""
    if not trade_session:
        print("[QUERY] 交易未连接")
        return
    print("[QUERY] 正在查询合约...")
    instruments = trade_session.query_instruments()
    print(f"[QUERY] 共收到 {len(instruments)} 条合约")
    for inst in instruments[:10]:  # 控制台只显示前 10 条
        name = inst.get("InstrumentName", "")
        ex = inst.get("ExchangeID", "")
        strike = inst.get("StrikePrice", "")
        print(f"  {inst.get('InstrumentID', '')} [{ex}] {name} Strike={strike}")
    if len(instruments) > 10:
        print(f"  ... 剩余 {len(instruments) - 10} 条（详见日志）")


def handle_query_account(trade_session, logger):
    """处理查询资金。"""
    if not trade_session:
        print("[QUERY] 交易未连接")
        return
    print("[QUERY] 正在查询资金...")
    account = trade_session.query_account()
    if account:
        print(f"[QUERY] AccountID={account.get('AccountID', '')} "
              f"Balance={account.get('Balance', 0):.2f} "
              f"Available={account.get('Available', 0):.2f}")
    else:
        print("[QUERY] 未获取到资金数据")


def handle_query_position(trade_session, logger):
    """处理查询持仓。"""
    if not trade_session:
        print("[QUERY] 交易未连接")
        return
    print("[QUERY] 正在查询持仓...")
    positions = trade_session.query_position()
    print(f"[QUERY] 共 {len(positions)} 条持仓")
    for pos in positions:
        print(f"  {pos.get('InstrumentID', '')} "
              f"Direction={pos.get('PosiDirection', '')} "
              f"Volume={pos.get('Position', 0)}")


def handle_subscribe(instrument_id, md_session, logger):
    """处理订阅行情。"""
    if not md_session:
        print("[MD] 行情未连接")
        return
    print(f"[MD] 订阅: {instrument_id}")
    md_session.subscribe([instrument_id])


def handle_unsubscribe(instrument_id, md_session, logger):
    """处理退订行情。"""
    if not md_session:
        print("[MD] 行情未连接")
        return
    print(f"[MD] 退订: {instrument_id}")
    md_session.unsubscribe([instrument_id])
```

- [ ] **Step 2: 修改 `cli.py` 集成启动流程和查询命令**

修改 `cli.py` 文件：

1. 在 `SOPTConsole.__init__` 增加 `trade_session` 参数
2. 用 `handlers` 替换查询命令的 TODO 占位
3. 在 `main()` 中增加交易连接、认证、登录的启动流程

在 `cli.py` 顶部 imports 添加：

```python
from sopt_connector.commands import handlers
from sopt_connector.sopt.trade import TradeSession
```

更新 `SOPTConsole.__init__` 签名，接收 `trade_session`：

```python
    def __init__(self, config, trade_logger, md_logger, app_logger, trade_session=None, md_session=None):
        super().__init__()
        self.config = config
        self.trade_logger = trade_logger
        self.md_logger = md_logger
        self.app_logger = app_logger
        self.trade_session = trade_session
        self.md_session = md_session
```

替换三个查询命令的占位：

```python
    def do_query_instruments(self, arg):
        """查询合约列表"""
        handlers.handle_query_instruments(self.trade_session, self.trade_logger)

    def do_query_account(self, arg):
        """查询资金账户"""
        handlers.handle_query_account(self.trade_session, self.trade_logger)

    def do_query_position(self, arg):
        """查询持仓"""
        handlers.handle_query_position(self.trade_session, self.trade_logger)
```

替换 subscribe / unsubscribe 占位：

```python
    def do_subscribe(self, arg):
        """订阅行情: subscribe <InstrumentID>"""
        from sopt_connector.commands.parser import parse_subscribe
        parsed = parse_subscribe(arg)
        if parsed is None:
            print("用法: subscribe <InstrumentID>")
            return
        handlers.handle_subscribe(parsed["instrument_id"], self.md_session, self.md_logger)

    def do_unsubscribe(self, arg):
        """退订行情: unsubscribe <InstrumentID>"""
        from sopt_connector.commands.parser import parse_unsubscribe
        parsed = parse_unsubscribe(arg)
        if parsed is None:
            print("用法: unsubscribe <InstrumentID>")
            return
        handlers.handle_unsubscribe(parsed["instrument_id"], self.md_session, self.md_logger)
```

在 `main()` 中，在 `console` 创建之前添加交易连接逻辑：

```python
    # 3. 连接交易前置
    trade_session = None
    try:
        trade_session = TradeSession(config, trade_logger)
        if trade_session.connect(timeout=config.get("request_timeout_seconds", 10)):
            app_logger.info("交易前置已连接", extra={"action": "trade_connected"})
            print("[TRADE] 交易前置连接成功")

            if trade_session.authenticate(timeout=config.get("request_timeout_seconds", 10)):
                print("[TRADE] 认证成功")

            if trade_session.login(timeout=config.get("request_timeout_seconds", 10)):
                print(f"[TRADE] 交易登录成功 FrontID={trade_session._spi.front_id}")
        else:
            print("[TRADE] 交易前置连接超时，查询命令不可用")
    except Exception as e:
        app_logger.error(f"交易初始化失败: {e}", extra={"action": "trade_init_fail"})
        print(f"[TRADE] 初始化失败: {e}")

    # 4. 连接行情前置 (Task 9 后完成)
    md_session = None
```

更新 `console` 创建：

```python
    console = SOPTConsole(
        config, trade_logger, md_logger, app_logger,
        trade_session=trade_session,
        md_session=md_session,
    )
```

更新 `_shutdown`：

```python
    def _shutdown(self):
        """释放资源：退订行情 → release MD → release Trade → 关闭日志。"""
        if self.md_session:
            self.md_session.unsubscribe_all()
            self.md_session.release()
        if self.trade_session:
            self.trade_session.release()
        # 关闭日志文件句柄
        import logging
        for h in logging.getLogger("app").handlers[:]:
            h.close()
            logging.getLogger("app").removeHandler(h)
        for h in logging.getLogger("trade").handlers[:]:
            h.close()
            logging.getLogger("trade").removeHandler(h)
        for h in logging.getLogger("md").handlers[:]:
            h.close()
            logging.getLogger("md").removeHandler(h)
```

- [ ] **Step 3: 提交**

```bash
git add src/sopt_connector/commands/handlers.py src/sopt_connector/cli.py
git commit -m "feat: 集成查询命令和交易启动流程"
```

---

### Task 9: 行情 API 适配

**Files:**
- Create: `src/sopt_connector/sopt/market_data.py`
- Modify: `src/sopt_connector/cli.py`（集成行情启动）

- [ ] **Step 1: 写 `src/sopt_connector/sopt/market_data.py`**

```python
import threading
from typing import Optional

from openctp_ctpopt import soptthostmduserapi
from sopt_connector.sopt.converters import field_to_dict

DEPTH_MD_FIELDS = [
    "InstrumentID", "ExchangeID", "LastPrice", "Volume", "Turnover",
    "OpenPrice", "HighestPrice", "LowestPrice", "ClosePrice",
    "UpperLimitPrice", "LowerLimitPrice", "BidPrice1", "BidVolume1",
    "AskPrice1", "AskVolume1", "UpdateTime", "UpdateMillisec",
    "TradingDay",
]


class MdSpi(soptthostmduserapi.CThostFtdcMdSpi):
    """行情 API 回调实现。"""

    def __init__(self):
        super().__init__()
        self.connected = threading.Event()
        self.logged_in = threading.Event()
        self.tick_queue = []  # 简单列表保存最近 tick
        self._lock = threading.Lock()
        self.on_tick = None  # 可选回调: on_tick(tick_dict) -> None
        self.on_disconnected = None  # 可选回调: on_disconnected(reason) -> None

    def OnFrontConnected(self):
        self.connected.set()

    def OnFrontDisconnected(self, nReason: int):
        self.connected.clear()
        self.logged_in.clear()
        if self.on_disconnected:
            self.on_disconnected(nReason)

    def OnRspUserLogin(self, pRspUserLoginField, pRspInfo, nRequestID, bIsLast):
        if pRspInfo.ErrorID == 0:
            self.logged_in.set()

    def OnRtnDepthMarketData(self, pDepthMarketData):
        """收到行情 tick — 打印摘要 + 入队列 + JSONL 日志。"""
        tick = field_to_dict(pDepthMarketData, DEPTH_MD_FIELDS)
        # 控制台显示最新 tick 摘要
        price = tick.get("LastPrice", "")
        vol = tick.get("Volume", "")
        bid = tick.get("BidPrice1", "")
        ask = tick.get("AskPrice1", "")
        instr = tick.get("InstrumentID", "")
        print(f"[MD] {instr} Last={price} Vol={vol} Bid={bid} Ask={ask}")
        # 入队列
        with self._lock:
            self.tick_queue.append(tick)
            if len(self.tick_queue) > 100:
                self.tick_queue.pop(0)
        # 外部回调（用于日志记录）
        if self.on_tick:
            self.on_tick(tick)

    def get_recent_ticks(self, count=5):
        """获取最近 N 条 tick。"""
        with self._lock:
            return list(self.tick_queue[-count:])


class MarketDataSession:
    """管理行情 API 生命周期。"""

    def __init__(self, config: dict, md_logger):
        self.config = config
        self.logger = md_logger
        self._api: Optional[soptthostmduserapi.CThostFtdcMdApi] = None
        self._spi: Optional[MdSpi] = None
        self.subscribed_instruments: list[str] = []  # 追踪已订阅合约，用于优雅退出

    def connect(self, timeout: int = 10) -> bool:
        """连接行情前置。"""
        front = self.config["SOPT_MD_FRONT"]
        self.logger.info("行情前置连接中", extra={"front": front, "action": "connect"})

        self._api = soptthostmduserapi.CThostFtdcMdApi.CreateFtdcMdApi()
        self._spi = MdSpi()
        self._spi.on_disconnected = lambda r: print(f"[MD] 行情前置断开 reason={r}")
        self._api.RegisterSpi(self._spi)
        self._api.RegisterFront(front)
        self._api.Init()

        ok = self._spi.connected.wait(timeout=timeout)
        if ok:
            self.logger.info("行情前置连接成功", extra={"action": "connect_ok"})
        else:
            self.logger.info("行情前置连接超时", extra={"action": "connect_timeout"})
        return ok

    def login(self, timeout: int = 10) -> bool:
        """行情登录。"""
        self._spi.logged_in.clear()
        self._request_id = getattr(self, '_request_id', 0) + 1

        field = soptthostmduserapi.CThostFtdcReqUserLoginField()
        field.BrokerID = self.config["SOPT_BROKER_ID"]
        field.UserID = self.config["SOPT_USER_ID"]
        field.Password = self.config["SOPT_PASSWORD"]

        self._api.ReqUserLogin(field, self._request_id)
        ok = self._spi.logged_in.wait(timeout=timeout)

        if ok:
            self.logger.info("行情登录成功", extra={"action": "login_ok"})
        else:
            self.logger.info("行情登录超时", extra={"action": "login_timeout"})
        return ok

    def subscribe(self, instrument_ids: list[str]) -> bool:
        """订阅合约行情。"""
        if not self._api or not self._spi.logged_in.is_set():
            print("[MD] 行情未登录")
            return False
        ids = instrument_ids[:]
        self._api.SubscribeMarketData(ids)
        self.subscribed_instruments.extend(ids)
        self.logger.info("订阅行情", extra={"instruments": ids, "action": "subscribe"})
        return True

    def unsubscribe(self, instrument_ids: list[str]) -> bool:
        """退订合约行情。"""
        if not self._api or not self._spi.logged_in.is_set():
            print("[MD] 行情未登录")
            return False
        ids = instrument_ids[:]
        self._api.UnSubscribeMarketData(ids)
        for iid in ids:
            if iid in self.subscribed_instruments:
                self.subscribed_instruments.remove(iid)
        self.logger.info("退订行情", extra={"instruments": ids, "action": "unsubscribe"})
        return True

    def unsubscribe_all(self):
        """退订所有已订阅合约。"""
        if self.subscribed_instruments and self._api and self._spi.logged_in.is_set():
            print(f"[MD] 退订全部已订阅合约: {self.subscribed_instruments}")
            self._api.UnSubscribeMarketData(self.subscribed_instruments[:])
            self.subscribed_instruments.clear()

    def release(self):
        """释放行情 API 资源。"""
        if self._api:
            try:
                self._api.RegisterSpi(None)
                self._api.Release()
            except Exception as e:
                print(f"[MD] Release 警告: {e}")
            self._api = None
            self._spi = None
```

- [ ] **Step 2: 验证模块可导入**

```bash
uv run python -c "from sopt_connector.sopt.market_data import MarketDataSession; print('md module OK')"
```

Expected: `md module OK`

- [ ] **Step 3: 修改 `cli.py` 集成行情启动流程**

在 `main()` 中，交易连接之后添加行情连接：

```python
    # 4. 连接行情前置
    md_session = None
    try:
        md_session = MarketDataSession(config, md_logger)

        # 注册 tick 回调：记录到 md-events.log
        md_session._spi.on_tick = lambda tick: md_logger.info(
            "Tick", extra={"instrument": tick.get("InstrumentID"),
                           "last_price": tick.get("LastPrice"),
                           "volume": tick.get("Volume")}
        )

        if md_session.connect(timeout=config.get("request_timeout_seconds", 10)):
            app_logger.info("行情前置已连接", extra={"action": "md_connected"})
            print("[MD] 行情前置连接成功")

            if md_session.login(timeout=config.get("request_timeout_seconds", 10)):
                print("[MD] 行情登录成功")
        else:
            print("[MD] 行情前置连接超时，订阅命令不可用")
    except Exception as e:
        app_logger.error(f"行情初始化失败: {e}", extra={"action": "md_init_fail"})
        print(f"[MD] 初始化失败: {e}")
        md_session = None
```

在 `cli.py` 顶部添加 import：

```python
from sopt_connector.sopt.market_data import MarketDataSession
```

- [ ] **Step 4: 提交**

```bash
git add src/sopt_connector/sopt/market_data.py src/sopt_connector/cli.py
git commit -m "feat: 实现行情 API 适配，集成行情启动和订阅/退订命令"
```

---

### Task 10: 测试下单/撤单安全闸门 (TDD)

**Files:**
- Modify: `src/sopt_connector/commands/handlers.py`（添加 order/cancel handler）
- Create: `tests/test_order_params.py`（报单参数构造测试）

- [ ] **Step 1: 写报单参数构造测试 `tests/test_order_params.py`**

```python
import pytest
from openctp_ctpopt import soptthosttraderapi

# 被测试函数（先写期望的接口，实现随后编写）
from sopt_connector.commands.handlers import build_order_field


def test_buy_open_direction():
    """买入开仓的方向和开平标志。"""
    field = build_order_field("510050C2403M02800", "buy", "open", 1.5, 10)
    assert field.InstrumentID == "510050C2403M02800"
    assert field.Direction == soptthosttraderapi.THOST_FTDC_D_Buy
    assert ord(field.CombOffsetFlag[0]) == soptthosttraderapi.THOST_FTDC_OF_Open


def test_sell_close_direction():
    """卖出平仓的方向和开平标志。"""
    field = build_order_field("510050C2403M02800", "sell", "close", 2.0, 5)
    assert field.Direction == soptthosttraderapi.THOST_FTDC_D_Sell
    assert ord(field.CombOffsetFlag[0]) == soptthosttraderapi.THOST_FTDC_OF_Close


def test_buy_close_direction():
    """买入平仓。"""
    field = build_order_field("510050C2403M02800", "buy", "close", 1.5, 10)
    assert field.Direction == soptthosttraderapi.THOST_FTDC_D_Buy
    assert ord(field.CombOffsetFlag[0]) == soptthosttraderapi.THOST_FTDC_OF_Close


def test_sell_open_direction():
    """卖出开仓。"""
    field = build_order_field("510050C2403M02800", "sell", "open", 2.0, 5)
    assert field.Direction == soptthosttraderapi.THOST_FTDC_D_Sell
    assert ord(field.CombOffsetFlag[0]) == soptthosttraderapi.THOST_FTDC_OF_Open


def test_limit_price_type():
    """限价单类型。"""
    field = build_order_field("510050C2403M02800", "buy", "open", 1.5, 10)
    assert field.OrderPriceType == soptthosttraderapi.THOST_FTDC_OPT_LimitPrice


def test_order_volume():
    """委托手数。"""
    field = build_order_field("510050C2403M02800", "sell", "close", 2.0, 3)
    assert field.VolumeTotalOriginal == 3
    assert field.MinVolume == 1


def test_order_condition_defaults():
    """委托条件默认值。"""
    field = build_order_field("510050C2403M02800", "buy", "open", 1.5, 10)
    assert field.ContingentCondition == soptthosttraderapi.THOST_FTDC_CC_Immediately
    assert field.TimeCondition == soptthosttraderapi.THOST_FTDC_TC_GFD
    assert field.VolumeCondition == soptthosttraderapi.THOST_FTDC_VC_AV
```

- [ ] **Step 2: 运行测试确认失败**

```bash
uv run pytest tests/test_order_params.py -v
```

Expected: `FAILED` (build_order_field 未定义)

- [ ] **Step 3: 实现 `build_order_field` 和 order/cancel handlers**

在 `src/sopt_connector/commands/handlers.py` 末尾追加：

```python
def build_order_field(instrument_id, direction, offset, price, volume):
    """构造 CThostFtdcInputOrderField。"""
    from openctp_ctpopt import soptthosttraderapi

    field = soptthosttraderapi.CThostFtdcInputOrderField()
    field.InstrumentID = instrument_id
    field.ExchangeID = "SSE"  # 默认，可根据 instrument_id 解析

    field.Direction = (
        soptthosttraderapi.THOST_FTDC_D_Buy
        if direction == "buy"
        else soptthosttraderapi.THOST_FTDC_D_Sell
    )

    offset_flag = (
        soptthosttraderapi.THOST_FTDC_OF_Open
        if offset == "open"
        else soptthosttraderapi.THOST_FTDC_OF_Close
    )
    field.CombOffsetFlag = chr(offset_flag)

    field.LimitPrice = price
    field.VolumeTotalOriginal = volume
    field.MinVolume = 1
    field.OrderPriceType = soptthosttraderapi.THOST_FTDC_OPT_LimitPrice
    field.ContingentCondition = soptthosttraderapi.THOST_FTDC_CC_Immediately
    field.TimeCondition = soptthosttraderapi.THOST_FTDC_TC_GFD
    field.VolumeCondition = soptthosttraderapi.THOST_FTDC_VC_AV
    field.ForceCloseReason = soptthosttraderapi.THOST_FTDC_FCC_NotForceClose
    field.IsAutoSuspend = 0
    field.UserForceClose = 0

    return field


def handle_order_test(parsed, config, trade_session, logger):
    """处理测试下单（带安全闸门）。"""
    if not trade_session:
        print("[ORDER] 交易未连接")
        return

    if not config.get("enable_trading", False):
        print("[ORDER] 交易功能未启用（enable_trading=false）")
        print("[ORDER] 如需测试，请设置 config.yaml enable_trading=true 后重启")
        return

    print(f"\n{'=' * 50}")
    print(f"  委托参数:")
    print(f"    合约:     {parsed['instrument_id']}")
    print(f"    方向:     {parsed['direction']}")
    print(f"    开平:     {parsed['offset']}")
    print(f"    价格:     {parsed['price']}")
    print(f"    数量:     {parsed['volume']}")
    print(f"{'=' * 50}")
    confirm = input("输入 CONFIRM 发送委托，其他任意键取消: ").strip()

    if confirm != "CONFIRM":
        print("[ORDER] 已取消")
        return

    field = build_order_field(
        parsed["instrument_id"],
        parsed["direction"],
        parsed["offset"],
        parsed["price"],
        parsed["volume"],
    )
    result = trade_session.insert_order(field)
    if result:
        if "error" in result:
            print(f"[ORDER] 委托失败: {result['error']}")
        else:
            ref = result.get("OrderRef", "")
            status = result.get("OrderStatus", "")
            print(f"[ORDER] 委托成功 OrderRef={ref} Status={status}")
    else:
        print("[ORDER] 未收到委托回报")


def handle_cancel(parsed, config, trade_session, logger):
    """处理撤单。"""
    if not trade_session:
        print("[ORDER] 交易未连接")
        return

    from openctp_ctpopt import soptthosttraderapi
    field = soptthosttraderapi.CThostFtdcInputOrderActionField()
    field.BrokerID = config["SOPT_BROKER_ID"]
    field.InvestorID = config["SOPT_USER_ID"]
    field.OrderRef = parsed["order_ref"]
    field.FrontID = trade_session._spi.front_id
    field.SessionID = trade_session._spi.session_id
    field.ExchangeID = config.get("default_exchange_id", "SSE")
    field.ActionFlag = soptthosttraderapi.THOST_FTDC_AF_Delete
    # 注意: 实际撤单还需要 InstrumentID（需用户提供），
    # 目前 ExchangeID 使用默认值，联调时根据实际情况调整

    print(f"[ORDER] 撤单 OrderRef={parsed['order_ref']} "
          f"FrontID={field.FrontID} SessionID={field.SessionID}")
    result = trade_session.cancel_order(field)
    if result:
        print(f"[ORDER] 撤单结果: {result}")
    else:
        print("[ORDER] 未收到撤单回报")
```

- [ ] **Step 4: 运行测试确认通过**

```bash
uv run pytest tests/test_order_params.py -v
```

Expected:
```
PASSED  (7 passed)
```

- [ ] **Step 5: 修改 `cli.py` 集成 order-test / cancel 命令**

在 `SOPTConsole` 中替换占位：

```python
    def do_order_test(self, arg):
        """测试限价委托: order-test <InstrumentID> <buy/sell> <open/close> <price> <volume>"""
        from sopt_connector.commands.parser import parse_order_test
        parsed = parse_order_test(arg)
        if parsed is None:
            print("用法: order-test <InstrumentID> <buy/sell> <open/close> <price> <volume>")
            return
        handlers.handle_order_test(parsed, self.config, self.trade_session, self.trade_logger)

    def do_cancel(self, arg):
        """撤单: cancel <order-reference>"""
        from sopt_connector.commands.parser import parse_cancel
        parsed = parse_cancel(arg)
        if parsed is None:
            print("用法: cancel <order-reference>")
            return
        handlers.handle_cancel(parsed, self.config, self.trade_session, self.trade_logger)
```

- [ ] **Step 6: 提交**

```bash
git add tests/test_order_params.py src/sopt_connector/commands/handlers.py src/sopt_connector/cli.py
git commit -m "feat: 实现测试下单/撤单安全闸门和报单参数构造"
```

---

### Task 11: 重连/重登命令

**Files:**
- Modify: `src/sopt_connector/cli.py`（激活重连命令）

**不需要创建新文件** — 重连命令直接调用 `trade_session` / `md_session` 的方法。

- [ ] **Step 1: 修改 `cli.py` 实现重连命令**

替换 `SOPTConsole` 中的占位：

```python
    def do_reconnect_trade(self, arg):
        """重新连接交易前置"""
        print("[TRADE] 正在重新连接交易前置...")
        if self.trade_session:
            self.trade_session.release()
        from sopt_connector.sopt.trade import TradeSession
        try:
            self.trade_session = TradeSession(self.config, self.trade_logger)
            if self.trade_session.connect(timeout=self.config.get("request_timeout_seconds", 10)):
                print("[TRADE] 交易前置重连成功")
                if self.trade_session.authenticate(timeout=self.config.get("request_timeout_seconds", 10)):
                    print("[TRADE] 认证成功")
                if self.trade_session.login(timeout=self.config.get("request_timeout_seconds", 10)):
                    print(f"[TRADE] 交易登录成功")
            else:
                print("[TRADE] 重连超时")
        except Exception as e:
            print(f"[TRADE] 重连失败: {e}")

    def do_reconnect_md(self, arg):
        """重新连接行情前置"""
        print("[MD] 正在重新连接行情前置...")
        if self.md_session:
            self.md_session.release()
        from sopt_connector.sopt.market_data import MarketDataSession
        try:
            self.md_session = MarketDataSession(self.config, self.md_logger)
            if self.md_session.connect(timeout=self.config.get("request_timeout_seconds", 10)):
                print("[MD] 行情前置重连成功")
                if self.md_session.login(timeout=self.config.get("request_timeout_seconds", 10)):
                    print("[MD] 行情登录成功")
            else:
                print("[MD] 重连超时")
        except Exception as e:
            print(f"[MD] 重连失败: {e}")

    def do_relogin_trade(self, arg):
        """重新登录交易"""
        if not self.trade_session:
            print("[TRADE] 交易未连接，请先 reconnect-trade")
            return
        print("[TRADE] 正在重新登录...")
        if self.trade_session.login(timeout=self.config.get("request_timeout_seconds", 10)):
            print("[TRADE] 交易重登成功")
        else:
            print("[TRADE] 重登失败")

    def do_relogin_md(self, arg):
        """重新登录行情"""
        if not self.md_session:
            print("[MD] 行情未连接，请先 reconnect-md")
            return
        print("[MD] 正在重新登录...")
        if self.md_session.login(timeout=self.config.get("request_timeout_seconds", 10)):
            print("[MD] 行情重登成功")
        else:
            print("[MD] 重登失败")
```

并添加 `help` 美化（可选，cmd 默认已有 `help` 命令）：

```python
    def do_help(self, arg):
        """显示帮助信息"""
        cmd.Cmd.do_help(self, arg)
```

- [ ] **Step 2: 提交**

```bash
git add src/sopt_connector/cli.py
git commit -m "feat: 实现手动重连/重登命令"
```

---

### Task 12: 手工联调验收

**无代码修改。** 此任务为手动测试，验证 design.md 中 11 条验收标准。

- [ ] **Step 1: 准备 `.env` 和 `config.yaml`**

```bash
cp .env.example .env
# 编辑 .env 填入南华期货 CTP 股票期权仿真环境真实值
cp config.example.yaml config.yaml
```

- [ ] **Step 2: 测试验收标准 1-2：启动和配置加载**

```bash
uv run python -m sopt_connector
```

验证：
- [ ] 打印 "SOPT/CTP 股票期权仿真接口测试终端" banner
- [ ] 无配置相关报错
- [ ] 提示符 `sopt> ` 出现

- [ ] **Step 3: 测试验收标准 3：交易连接、认证、登录**

- [ ] 控制台显示 "交易前置连接成功"
- [ ] 控制台显示 "认证成功"
- [ ] 控制台显示 "交易登录成功"
- [ ] `logs/trade-events.log` 有对应 JSONL 事件

- [ ] **Step 4: 测试验收标准 4-5：行情连接 + 查询命令**

```text
sopt> query-instruments
sopt> query-account
sopt> query-position
```

- [ ] 合约查询显示合约列表（前 10 条）
- [ ] 资金查询显示 Balance 和 Available
- [ ] 持仓查询显示持仓信息

- [ ] **Step 5: 测试验收标准 6：订阅/退订行情**

```text
sopt> subscribe 510050.SH
```

- [ ] 控制台显示 "订阅: 510050.SH"
- [ ] `logs/md-events.log` 有订阅事件记录

- [ ] **Step 6: 测试验收标准 7-8：安全闸门**

先确认默认配置：

```text
sopt> order-test 510050C2403M02800 buy open 1.5 10
```

- [ ] 显示 "交易功能未启用（enable_trading=false）"

修改 `config.yaml`，设置 `enable_trading: true`，重启程序：

```text
sopt> order-test 510050C2403M02800 buy open 1.5 10
```

- [ ] 显示完整委托参数供确认
- [ ] 输入非 CONFIRM 的内容 → "已取消"
- [ ] 输入 CONFIRM → 发送委托

```text
sopt> cancel <OrderRef>
```

- [ ] 撤单命令执行

- [ ] **Step 7: 测试验收标准 9：重连命令**

```text
sopt> reconnect-trade
sopt> reconnect-md
sopt> relogin-trade
sopt> relogin-md
```

- [ ] 各命令执行无报错

- [ ] **Step 8: 测试验收标准 10：日志**

- [ ] `logs/app.log` 包含程序启动、退出事件
- [ ] `logs/trade-events.log` 包含认证、登录、查询事件
- [ ] `logs/md-events.log` 包含订阅事件
- [ ] 控制台显示彩色摘要

- [ ] **Step 9: 测试验收标准 11：pytest**

```bash
uv run pytest tests/ -v
```

- [ ] 所有测试通过

- [ ] **Step 10: 优雅退出测试**

```text
sopt> exit
```

- [ ] 程序正常退出，无异常
- [ ] Ctrl+C 也能正常退出
- [ ] `logs/app.log` 有 "程序退出" 事件

- [ ] **Step 11: 验收完成，提交标记**

```bash
git add .
git commit -m "feat: 完成 phase-01 手工联调验收"
```

更新 `.planning/INDEX.md`：

```markdown
- [phase-01-connectivity](phase-01-connectivity/) — SOPT/CTP 股票期权仿真接口最小连通性测试程序 ✅ 已完成
```

更新 `.planning/phase-01-connectivity/task_plan.md`，设置阶段状态为 "已完成"。

---

## 自检清单

### 1. 设计文档覆盖

| 设计文档 Section | 对应 Task | 状态 |
|---|---|---|
| 3. 程序形态 — CLI 终端 | Task 6 | ✅ |
| 4. 配置方案 — `.env` + `config.yaml` | Task 2 | ✅ |
| 5. 交易安全闸门 (7 条规则) | Task 10 | ✅ |
| 6. 日志方案 — JSONL 文件日志 | Task 3 | ✅ |
| 6. 日志方案 — 控制台摘要 | Task 9 (tick), Task 8 (查询) | ✅ |
| 7. 行情 — tick 控制台显示 | Task 9 (OnRtnDepthMarketData) | ✅ |
| 8. 错误处理 — 失败打印/超时打印/断开提示 | Tasks 7, 9 | ✅ |
| 8.1 优雅退出 — 退订/Release/关闭日志 | Task 8 (_shutdown) | ✅ |
| 9. 自动化测试范围 | Tasks 2,4,5,10 | ✅ |
| 10. 目录结构 | Task 1 | ✅ |
| 11. 验收标准 (11条) | Task 12 | ✅ |

### 2. 占位符检查

- 所有代码步骤包含完整实现代码，无 "TBD" / "TODO"（除 Task 6 中明确标注的 TODO 占位，这些在 Task 7-11 中被替换）
- 所有测试包含完整断言
- 所有路径使用绝对或基于项目根的相对路径

### 3. 类型一致性

- `TradeSession` 接口在 Task 7 定义，在 Task 8/10/11 中一致使用
- `MarketDataSession` 接口在 Task 9 定义，在 Task 8/11 中一致使用
- `build_order_field` 在 Task 10 中测试用例使用 `THOST_FTDC_D_Buy` 等常量，与 `handlers.py` 实现一致
- 命令解析器返回的 key 名（`instrument_id`, `direction`, `offset`, `price`, `volume`, `order_ref`）在所有 handler 中一致
