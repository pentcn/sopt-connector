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
