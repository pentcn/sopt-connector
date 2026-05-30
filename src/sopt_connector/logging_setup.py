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
