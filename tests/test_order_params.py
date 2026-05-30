"""测试 build_order_field 报单参数构造。"""

import pytest
from openctp_ctpopt import soptthosttraderapi

from sopt_connector.commands.handlers import build_order_field


def test_buy_open_direction():
    """买入开仓的方向和开平标志。"""
    field = build_order_field("510050C2403M02800", "buy", "open", 1.5, 10)
    assert field.InstrumentID == "510050C2403M02800"
    assert field.Direction == soptthosttraderapi.THOST_FTDC_D_Buy
    assert field.CombOffsetFlag == soptthosttraderapi.THOST_FTDC_OF_Open


def test_sell_close_direction():
    """卖出平仓的方向和开平标志。"""
    field = build_order_field("510050C2403M02800", "sell", "close", 2.0, 5)
    assert field.Direction == soptthosttraderapi.THOST_FTDC_D_Sell
    assert field.CombOffsetFlag == soptthosttraderapi.THOST_FTDC_OF_Close


def test_buy_close_direction():
    """买入平仓。"""
    field = build_order_field("510050C2403M02800", "buy", "close", 1.5, 10)
    assert field.Direction == soptthosttraderapi.THOST_FTDC_D_Buy
    assert field.CombOffsetFlag == soptthosttraderapi.THOST_FTDC_OF_Close


def test_sell_open_direction():
    """卖出开仓。"""
    field = build_order_field("510050C2403M02800", "sell", "open", 2.0, 5)
    assert field.Direction == soptthosttraderapi.THOST_FTDC_D_Sell
    assert field.CombOffsetFlag == soptthosttraderapi.THOST_FTDC_OF_Open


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
