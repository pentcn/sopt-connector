import threading
import queue
import time
from typing import Optional

from openctp_ctpopt import soptthosttraderapi
from sopt_connector.sopt.converters import field_to_dict, ctp_error_info

# 常用查询字段
INSTRUMENT_FIELDS = [
    "InstrumentID", "ExchangeID", "InstrumentName", "ProductClass",
    "StrikePrice", "OptionsType", "VolumeMultiple",
]
ACCOUNT_FIELDS = [
    "AccountID", "Available", "Balance", "FrozenCash", "FrozenMargin",
]
POSITION_FIELDS = [
    "InstrumentID", "ExchangeID", "PosiDirection", "Position",
    "YdPosition", "TodayPosition", "PositionCost",
]
ORDER_RTN_FIELDS = [
    "OrderRef", "FrontID", "SessionID", "OrderStatus", "VolumeTraded",
    "VolumeTotalOriginal", "InstrumentID", "ExchangeID",
]


class TraderSpi(soptthosttraderapi.CThostFtdcTraderSpi):
    """交易 API 回调实现。"""

    def __init__(self):
        super().__init__()
        self.connected = threading.Event()
        self.authenticated = threading.Event()
        self.logged_in = threading.Event()
        self.query_results = queue.Queue()
        self.order_results = queue.Queue()
        self.error_info: Optional[tuple] = None
        self.front_id = 0
        self.session_id = 0
        self.order_ref = 0

    def OnFrontConnected(self):
        self.connected.set()

    def OnFrontDisconnected(self, nReason: int):
        self.connected.clear()
        self.authenticated.clear()
        self.logged_in.clear()

    def OnRspAuthenticate(self, pRspAuthenticateField, pRspInfo, nRequestID, bIsLast):
        if pRspInfo.ErrorID == 0:
            self.authenticated.set()
        else:
            self.error_info = ctp_error_info(pRspInfo.ErrorID, pRspInfo.ErrorMsg)

    def OnRspUserLogin(self, pRspUserLoginField, pRspInfo, nRequestID, bIsLast):
        if pRspInfo.ErrorID == 0:
            self.front_id = pRspUserLoginField.FrontID
            self.session_id = pRspUserLoginField.SessionID
            self.order_ref = int(pRspUserLoginField.MaxOrderRef)
            self.logged_in.set()
        else:
            self.error_info = ctp_error_info(pRspInfo.ErrorID, pRspInfo.ErrorMsg)

    def OnRspQryInstrument(self, pInstrument, pRspInfo, nRequestID, bIsLast):
        if pRspInfo.ErrorID == 0:
            self.query_results.put(("instrument", field_to_dict(pInstrument, INSTRUMENT_FIELDS)))
        else:
            self.query_results.put(("error", ctp_error_info(pRspInfo.ErrorID, pRspInfo.ErrorMsg)))
        if bIsLast:
            self.query_results.put(("_done", None))

    def OnRspQryTradingAccount(self, pAccount, pRspInfo, nRequestID, bIsLast):
        if pRspInfo.ErrorID == 0:
            self.query_results.put(("account", field_to_dict(pAccount, ACCOUNT_FIELDS)))
        else:
            self.query_results.put(("error", ctp_error_info(pRspInfo.ErrorID, pRspInfo.ErrorMsg)))
        if bIsLast:
            self.query_results.put(("_done", None))

    def OnRspQryInvestorPosition(self, pPosition, pRspInfo, nRequestID, bIsLast):
        if pRspInfo.ErrorID == 0:
            self.query_results.put(("position", field_to_dict(pPosition, POSITION_FIELDS)))
        else:
            self.query_results.put(("error", ctp_error_info(pRspInfo.ErrorID, pRspInfo.ErrorMsg)))
        if bIsLast:
            self.query_results.put(("_done", None))

    def OnRspOrderInsert(self, pInputOrder, pRspInfo, nRequestID, bIsLast):
        if pRspInfo.ErrorID != 0:
            self.order_results.put(("error", ctp_error_info(pRspInfo.ErrorID, pRspInfo.ErrorMsg)))

    def OnRtnOrder(self, pOrder):
        self.order_results.put(("rtn", field_to_dict(pOrder, ORDER_RTN_FIELDS)))

    def OnRspOrderAction(self, pOrderAction, pRspInfo, nRequestID, bIsLast):
        if pRspInfo.ErrorID == 0:
            self.order_results.put(("action_success", None))
        else:
            self.order_results.put(("action_error", ctp_error_info(pRspInfo.ErrorID, pRspInfo.ErrorMsg)))

    def OnErrRtnOrderInsert(self, pInputOrder, pRspInfo):
        self.order_results.put(("error", ctp_error_info(pRspInfo.ErrorID, pRspInfo.ErrorMsg)))

    def OnErrRtnOrderAction(self, pOrderAction, pRspInfo):
        self.order_results.put(("action_error", ctp_error_info(pRspInfo.ErrorID, pRspInfo.ErrorMsg)))


class TradeSession:
    """管理交易 API 生命周期和请求。"""

    def __init__(self, config: dict, trade_logger):
        self.config = config
        self.logger = trade_logger
        self._api: Optional[soptthosttraderapi.CThostFtdcTraderApi] = None
        self._spi: Optional[TraderSpi] = None
        self._request_id = 0

    def connect(self, timeout: int = 10) -> bool:
        """连接交易前置。"""
        front = self.config["SOPT_TRADE_FRONT"]
        self.logger.info("交易前置连接中", extra={"front": front, "action": "connect"})

        if self._api:
            self.release()
        self._api = soptthosttraderapi.CThostFtdcTraderApi.CreateFtdcTraderApi()
        self._spi = TraderSpi()
        self._api.RegisterSpi(self._spi)
        self._api.RegisterFront(front)
        self._api.SubscribePrivateTopic(soptthosttraderapi.THOST_TERT_QUICK)
        self._api.SubscribePublicTopic(soptthosttraderapi.THOST_TERT_QUICK)
        try:
            self._api.Init()
        except Exception:
            self.release()
            raise

        ok = self._spi.connected.wait(timeout=timeout)
        if ok:
            self.logger.info("交易前置连接成功", extra={"action": "connect_ok"})
        else:
            self.logger.info("交易前置连接超时", extra={"action": "connect_timeout"})
        return ok

    def authenticate(self, timeout: int = 10) -> bool:
        """客户端认证。"""
        self._spi.authenticated.clear()
        self._spi.error_info = None
        self._request_id += 1

        field = soptthosttraderapi.CThostFtdcReqAuthenticateField()
        field.BrokerID = self.config["SOPT_BROKER_ID"]
        field.AppID = self.config["SOPT_APP_ID"]
        field.AuthCode = self.config["SOPT_AUTH_CODE"]
        field.UserProductInfo = "sopt-connector"

        self._api.ReqAuthenticate(field, self._request_id)
        ok = self._spi.authenticated.wait(timeout=timeout)

        if ok:
            self.logger.info("认证成功", extra={"action": "auth_ok"})
        else:
            err = self._spi.error_info or ("超时", "")
            self.logger.info(f"认证失败: {err}", extra={"action": "auth_fail", "error": str(err)})
        return ok

    def login(self, timeout: int = 10) -> bool:
        """交易登录。"""
        self._spi.logged_in.clear()
        self._spi.error_info = None
        self._request_id += 1

        field = soptthosttraderapi.CThostFtdcReqUserLoginField()
        field.BrokerID = self.config["SOPT_BROKER_ID"]
        field.UserID = self.config["SOPT_USER_ID"]
        field.Password = self.config["SOPT_PASSWORD"]

        self._api.ReqUserLogin(field, self._request_id)
        ok = self._spi.logged_in.wait(timeout=timeout)

        if ok:
            self.logger.info("交易登录成功",
                extra={"action": "login_ok", "front_id": self._spi.front_id})
        else:
            err = self._spi.error_info or ("超时", "")
            self.logger.info(f"交易登录失败: {err}", extra={"action": "login_fail", "error": str(err)})
        return ok

    @staticmethod
    def _drain_queue(q: queue.Queue):
        """排空队列中的残留项。"""
        while not q.empty():
            try:
                q.get_nowait()
            except queue.Empty:
                break

    def query_instruments(self, timeout: int = 15) -> list[dict]:
        """查询合约。超时时打印 request_id 和命令名。"""
        if not self._spi or not self._spi.logged_in.is_set():
            print("[QUERY] 交易未登录")
            return []
        self._request_id += 1
        req_id = self._request_id
        self._drain_queue(self._spi.query_results)
        field = soptthosttraderapi.CThostFtdcQryInstrumentField()
        self._api.ReqQryInstrument(field, req_id)
        results = self._collect_query("instrument", timeout)
        if not results:
            print(f"[QUERY] 查询超时 RequestID={req_id} command=query-instruments")
        return results

    def query_account(self, timeout: int = 15) -> Optional[dict]:
        """查询资金。超时时打印 request_id。"""
        if not self._spi or not self._spi.logged_in.is_set():
            print("[QUERY] 交易未登录")
            return None
        self._request_id += 1
        req_id = self._request_id
        self._drain_queue(self._spi.query_results)
        field = soptthosttraderapi.CThostFtdcQryTradingAccountField()
        field.BrokerID = self.config["SOPT_BROKER_ID"]
        field.InvestorID = self.config["SOPT_USER_ID"]
        self._api.ReqQryTradingAccount(field, req_id)
        results = self._collect_query("account", timeout)
        if not results:
            print(f"[QUERY] 查询超时 RequestID={req_id} command=query-account")
        return results[0] if results else None

    def query_position(self, timeout: int = 15) -> list[dict]:
        """查询持仓。超时时打印 request_id。"""
        if not self._spi or not self._spi.logged_in.is_set():
            print("[QUERY] 交易未登录")
            return []
        self._request_id += 1
        req_id = self._request_id
        self._drain_queue(self._spi.query_results)
        field = soptthosttraderapi.CThostFtdcQryInvestorPositionField()
        field.BrokerID = self.config["SOPT_BROKER_ID"]
        field.InvestorID = self.config["SOPT_USER_ID"]
        self._api.ReqQryInvestorPosition(field, req_id)
        results = self._collect_query("position", timeout)
        if not results:
            print(f"[QUERY] 查询超时 RequestID={req_id} command=query-position")
        return results

    def _collect_query(self, expected_type: str, timeout: int) -> list[dict]:
        """收集查询结果直到 _done 信号。"""
        results = []
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                remaining = deadline - time.monotonic()
                item_type, data = self._spi.query_results.get(timeout=max(0.1, remaining))
                if item_type == "_done":
                    break
                if item_type == "error":
                    print(f"[QUERY] 查询错误: {data}")
                    continue
                if item_type == expected_type:
                    results.append(data)
            except queue.Empty:
                break
        return results

    def insert_order(self, order_field, timeout: int = 10) -> Optional[dict]:
        """发送委托。返回委托回报 dict 或 None。"""
        if not self._spi or not self._spi.logged_in.is_set():
            return {"error": "交易未登录"}
        # 排空前一次操作的残留
        self._drain_queue(self._spi.order_results)
        self._request_id += 1
        ret = self._api.ReqOrderInsert(order_field, self._request_id)
        if ret != 0:
            return {"error": f"发送委托失败: 返回值={ret}"}

        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                remaining = deadline - time.monotonic()
                item_type, data = self._spi.order_results.get(timeout=max(0.1, remaining))
                if item_type == "rtn":
                    return data
                if item_type == "error":
                    return {"error": data}
            except queue.Empty:
                break
        return {"error": "超时: 未收到委托回报"}

    def cancel_order(self, cancel_field, timeout: int = 10) -> Optional[dict]:
        """撤单。返回撤单结果或 None。"""
        if not self._spi or not self._spi.logged_in.is_set():
            return {"error": "交易未登录"}
        # 排空前一次操作的残留
        self._drain_queue(self._spi.order_results)
        self._request_id += 1
        ret = self._api.ReqOrderAction(cancel_field, self._request_id)
        if ret != 0:
            return {"error": f"发送撤单失败: 返回值={ret}"}

        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                remaining = deadline - time.monotonic()
                item_type, data = self._spi.order_results.get(timeout=max(0.1, remaining))
                if item_type == "action_error":
                    return {"type": item_type, "data": data}
                if item_type == "action_success":
                    return {"type": item_type, "data": None}
                if item_type == "rtn":
                    return {"type": item_type, "data": data}
            except queue.Empty:
                break
        return {"error": "超时: 未收到撤单回报"}

    def release(self):
        """释放交易 API 资源。"""
        if self._api:
            try:
                self._api.RegisterSpi(None)
                self._api.Release()
            except Exception as e:
                print(f"[TRADE] Release 警告: {e}")
            self._api = None
            self._spi = None
