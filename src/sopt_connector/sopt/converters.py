from typing import Any


def field_to_dict(obj, fields: list[str]) -> dict[str, Any]:
    """将 CTP 回调对象中的指定字段提取为 dict。

    处理 GBK bytes -> str 自动解码。
    """
    result = {}
    for field in fields:
        value = getattr(obj, field, None)
        if isinstance(value, bytes):
            value = value.decode("gbk", errors="replace")
        result[field] = value
    return result


def ctp_error_info(error_id: int, error_msg: Any) -> dict:
    """格式化 CTP 错误信息。"""
    if isinstance(error_msg, bytes):
        error_msg = error_msg.decode("gbk", errors="replace")
    return {"ErrorID": error_id, "ErrorMsg": error_msg}
