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


STANDARD_ATTRS = {
    'args', 'asctime', 'created', 'exc_info', 'exc_text', 'filename',
    'funcName', 'levelname', 'levelno', 'lineno', 'module', 'msecs',
    'message', 'msg', 'name', 'pathname', 'process', 'processName',
    'relativeCreated', 'stack_info', 'thread', 'threadName', 'taskName',
}


def jsonl_format(record):
    """将 LogRecord 格式化为 JSON 行。"""
    obj = {
        "time": datetime.fromtimestamp(record.created).isoformat(),
        "level": record.levelname,
        "logger": record.name,
        "message": record.getMessage(),
    }
    # 收集通过 extra={} 传入的额外字段
    for key in record.__dict__:
        if key not in STANDARD_ATTRS:
            obj[key] = record.__dict__[key]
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

    for h in app_logger.handlers[:]:
        h.close()
        app_logger.removeHandler(h)
    app_jsonl = JsonlHandler(str(log_dir / "app.log"))
    app_jsonl.format = lambda r: jsonl_format(r)
    app_logger.addHandler(app_jsonl)

    # --- trade-events.log: 交易 API 回调 ---
    trade_logger = logging.getLogger("trade")
    trade_logger.setLevel(level)
    for h in trade_logger.handlers[:]:
        h.close()
        trade_logger.removeHandler(h)

    trade_jsonl = JsonlHandler(str(log_dir / "trade-events.log"))
    trade_jsonl.format = lambda r: jsonl_format(r)
    trade_logger.addHandler(trade_jsonl)

    # --- md-events.log: 行情 API 回调 ---
    md_logger = logging.getLogger("md")
    md_logger.setLevel(level)
    for h in md_logger.handlers[:]:
        h.close()
        md_logger.removeHandler(h)

    md_jsonl = JsonlHandler(str(log_dir / "md-events.log"))
    md_jsonl.format = lambda r: jsonl_format(r)
    md_logger.addHandler(md_jsonl)

    return app_logger, trade_logger, md_logger
