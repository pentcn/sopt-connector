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
