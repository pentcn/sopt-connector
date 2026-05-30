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
