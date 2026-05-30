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
