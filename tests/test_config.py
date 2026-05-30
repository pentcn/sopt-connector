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
