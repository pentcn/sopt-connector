import threading
from typing import Optional

from openctp_ctpopt import soptthostmduserapi
from sopt_connector.sopt.converters import field_to_dict

DEPTH_MD_FIELDS = [
    "InstrumentID", "ExchangeID", "LastPrice", "Volume", "Turnover",
    "OpenPrice", "HighestPrice", "LowestPrice", "ClosePrice",
    "UpperLimitPrice", "LowerLimitPrice", "BidPrice1", "BidVolume1",
    "AskPrice1", "AskVolume1", "UpdateTime", "UpdateMillisec",
    "TradingDay",
]


class MdSpi(soptthostmduserapi.CThostFtdcMdSpi):
    """行情 API 回调实现。"""

    def __init__(self):
        super().__init__()
        self.connected = threading.Event()
        self.logged_in = threading.Event()
        self.tick_queue = []  # 简单列表保存最近 tick
        self._lock = threading.Lock()
        self.on_tick = None  # 可选回调: on_tick(tick_dict) -> None
        self.on_disconnected = None  # 可选回调: on_disconnected(reason) -> None

    def OnFrontConnected(self):
        self.connected.set()

    def OnFrontDisconnected(self, nReason: int):
        self.connected.clear()
        self.logged_in.clear()
        if self.on_disconnected:
            self.on_disconnected(nReason)

    def OnRspUserLogin(self, pRspUserLoginField, pRspInfo, nRequestID, bIsLast):
        if pRspInfo.ErrorID == 0:
            self.logged_in.set()

    def OnRtnDepthMarketData(self, pDepthMarketData):
        """收到行情 tick — 打印摘要 + 入队列 + JSONL 日志。"""
        tick = field_to_dict(pDepthMarketData, DEPTH_MD_FIELDS)
        # 控制台显示最新 tick 摘要
        price = tick.get("LastPrice", "")
        vol = tick.get("Volume", "")
        bid = tick.get("BidPrice1", "")
        ask = tick.get("AskPrice1", "")
        instr = tick.get("InstrumentID", "")
        print(f"[MD] {instr} Last={price} Vol={vol} Bid={bid} Ask={ask}")
        # 入队列
        with self._lock:
            self.tick_queue.append(tick)
            if len(self.tick_queue) > 100:
                self.tick_queue.pop(0)
        # 外部回调（用于日志记录）
        if self.on_tick:
            try:
                self.on_tick(tick)
            except Exception as e:
                print(f"[MD] on_tick 回调异常: {e}")

    def get_recent_ticks(self, count=5):
        """获取最近 N 条 tick。"""
        with self._lock:
            return list(self.tick_queue[-count:])


class MarketDataSession:
    """管理行情 API 生命周期。"""

    def __init__(self, config: dict, md_logger):
        self.config = config
        self.logger = md_logger
        self._api: Optional[soptthostmduserapi.CThostFtdcMdApi] = None
        self._spi: Optional[MdSpi] = None
        self._request_id = 0
        self.subscribed_instruments: list[str] = []  # 追踪已订阅合约，用于优雅退出

    def connect(self, timeout: int = 10) -> bool:
        """连接行情前置。"""
        front = self.config["SOPT_MD_FRONT"]
        self.logger.info("行情前置连接中", extra={"front": front, "action": "connect"})

        if self._api:
            self.release()
        self._api = soptthostmduserapi.CThostFtdcMdApi.CreateFtdcMdApi()
        self._spi = MdSpi()
        self._spi.on_disconnected = lambda r: print(f"[MD] 行情前置断开 reason={r}")
        self._api.RegisterSpi(self._spi)
        self._api.RegisterFront(front)
        try:
            self._api.Init()
        except Exception:
            self.release()
            raise

        ok = self._spi.connected.wait(timeout=timeout)
        if ok:
            self.logger.info("行情前置连接成功", extra={"action": "connect_ok"})
        else:
            self.logger.info("行情前置连接超时", extra={"action": "connect_timeout"})
        return ok

    def login(self, timeout: int = 10) -> bool:
        """行情登录。"""
        self._spi.logged_in.clear()
        self._request_id += 1

        field = soptthostmduserapi.CThostFtdcReqUserLoginField()
        field.BrokerID = self.config["SOPT_BROKER_ID"]
        field.UserID = self.config["SOPT_USER_ID"]
        field.Password = self.config["SOPT_PASSWORD"]

        self._api.ReqUserLogin(field, self._request_id)
        ok = self._spi.logged_in.wait(timeout=timeout)

        if ok:
            self.logger.info("行情登录成功", extra={"action": "login_ok"})
        else:
            self.logger.info("行情登录超时", extra={"action": "login_timeout"})
        return ok

    def subscribe(self, instrument_ids: list[str]) -> bool:
        """订阅合约行情。"""
        if not self._api or not self._spi or not self._spi.logged_in.is_set():
            print("[MD] 行情未登录")
            return False
        self._api.SubscribeMarketData(
            [iid.encode() for iid in instrument_ids], len(instrument_ids)
        )
        self.subscribed_instruments.extend(instrument_ids)
        self.logger.info("订阅行情", extra={"instruments": instrument_ids, "action": "subscribe"})
        return True

    def unsubscribe(self, instrument_ids: list[str]) -> bool:
        """退订合约行情。"""
        if not self._api or not self._spi or not self._spi.logged_in.is_set():
            print("[MD] 行情未登录")
            return False
        self._api.UnSubscribeMarketData(
            [iid.encode() for iid in instrument_ids], len(instrument_ids)
        )
        for iid in instrument_ids:
            if iid in self.subscribed_instruments:
                self.subscribed_instruments.remove(iid)
        self.logger.info("退订行情", extra={"instruments": instrument_ids, "action": "unsubscribe"})
        return True

    def unsubscribe_all(self):
        """退订所有已订阅合约。"""
        if self.subscribed_instruments and self._api and self._spi and self._spi.logged_in.is_set():
            print(f"[MD] 退订全部已订阅合约: {self.subscribed_instruments}")
            self._api.UnSubscribeMarketData(
                [iid.encode() for iid in self.subscribed_instruments], len(self.subscribed_instruments)
            )
            self.subscribed_instruments.clear()

    def release(self):
        """释放行情 API 资源。"""
        self.unsubscribe_all()
        if self._api:
            try:
                self._api.RegisterSpi(None)
                self._api.Release()
            except Exception as e:
                print(f"[MD] Release 警告: {e}")
            self._api = None
            self._spi = None
