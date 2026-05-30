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
