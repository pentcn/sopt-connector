"""命令处理器：将 CLI 命令转换为 API 调用。"""


def handle_query_instruments(trade_session, logger):
    """处理查询合约。"""
    if not trade_session:
        print("[QUERY] 交易未连接")
        return
    print("[QUERY] 正在查询合约...")
    instruments = trade_session.query_instruments()
    print(f"[QUERY] 共收到 {len(instruments)} 条合约")
    for inst in instruments[:10]:  # 控制台只显示前 10 条
        name = inst.get("InstrumentName", "")
        ex = inst.get("ExchangeID", "")
        strike = inst.get("StrikePrice", "")
        print(f"  {inst.get('InstrumentID', '')} [{ex}] {name} Strike={strike}")
    if len(instruments) > 10:
        print(f"  ... 剩余 {len(instruments) - 10} 条（详见日志）")


def handle_query_account(trade_session, logger):
    """处理查询资金。"""
    if not trade_session:
        print("[QUERY] 交易未连接")
        return
    print("[QUERY] 正在查询资金...")
    account = trade_session.query_account()
    if account:
        print(f"[QUERY] AccountID={account.get('AccountID', '')} "
              f"Balance={account.get('Balance', 0):.2f} "
              f"Available={account.get('Available', 0):.2f}")
    else:
        print("[QUERY] 未获取到资金数据")


def handle_query_position(trade_session, logger):
    """处理查询持仓。"""
    if not trade_session:
        print("[QUERY] 交易未连接")
        return
    print("[QUERY] 正在查询持仓...")
    positions = trade_session.query_position()
    print(f"[QUERY] 共 {len(positions)} 条持仓")
    for pos in positions:
        print(f"  {pos.get('InstrumentID', '')} "
              f"Direction={pos.get('PosiDirection', '')} "
              f"Volume={pos.get('Position', 0)}")


def handle_subscribe(instrument_id, md_session, logger):
    """处理订阅行情。"""
    if not md_session:
        print("[MD] 行情未连接")
        return
    print(f"[MD] 订阅: {instrument_id}")
    md_session.subscribe([instrument_id])


def handle_unsubscribe(instrument_id, md_session, logger):
    """处理退订行情。"""
    if not md_session:
        print("[MD] 行情未连接")
        return
    print(f"[MD] 退订: {instrument_id}")
    md_session.unsubscribe([instrument_id])


def build_order_field(instrument_id, direction, offset, price, volume, exchange_id="SSE"):
    """构造 CThostFtdcInputOrderField。"""
    from openctp_ctpopt import soptthosttraderapi

    field = soptthosttraderapi.CThostFtdcInputOrderField()
    field.InstrumentID = instrument_id
    field.ExchangeID = exchange_id

    field.Direction = (
        soptthosttraderapi.THOST_FTDC_D_Buy
        if direction == "buy"
        else soptthosttraderapi.THOST_FTDC_D_Sell
    )

    offset_flag = (
        soptthosttraderapi.THOST_FTDC_OF_Open
        if offset == "open"
        else soptthosttraderapi.THOST_FTDC_OF_Close
    )
    field.CombOffsetFlag = offset_flag

    field.LimitPrice = price
    field.VolumeTotalOriginal = volume
    field.MinVolume = 1
    field.OrderPriceType = soptthosttraderapi.THOST_FTDC_OPT_LimitPrice
    field.ContingentCondition = soptthosttraderapi.THOST_FTDC_CC_Immediately
    field.TimeCondition = soptthosttraderapi.THOST_FTDC_TC_GFD
    field.VolumeCondition = soptthosttraderapi.THOST_FTDC_VC_AV
    field.ForceCloseReason = soptthosttraderapi.THOST_FTDC_FCC_NotForceClose
    field.IsAutoSuspend = 0
    field.UserForceClose = 0

    return field


def handle_order_test(parsed, config, trade_session, logger):
    """处理测试下单（带安全闸门）。"""
    if not trade_session:
        print("[ORDER] 交易未连接")
        return

    if not config.get("enable_trading", False):
        print("[ORDER] 交易功能未启用（enable_trading=false）")
        print("[ORDER] 如需测试，请设置 config.yaml enable_trading=true 后重启")
        return

    print(f"\n{'=' * 50}")
    print(f"  委托参数:")
    print(f"    合约:     {parsed['instrument_id']}")
    print(f"    方向:     {parsed['direction']}")
    print(f"    开平:     {parsed['offset']}")
    print(f"    价格:     {parsed['price']}")
    print(f"    数量:     {parsed['volume']}")
    print(f"{'=' * 50}")
    try:
        confirm = input("输入 CONFIRM 发送委托，其他任意键取消: ").strip()
    except EOFError:
        print("\n[ORDER] 输入中断")
        return

    if confirm != "CONFIRM":
        print("[ORDER] 已取消")
        return

    field = build_order_field(
        parsed["instrument_id"],
        parsed["direction"],
        parsed["offset"],
        parsed["price"],
        parsed["volume"],
        config.get("default_exchange_id", "SSE"),
    )
    result = trade_session.insert_order(field)
    if result:
        if "error" in result:
            print(f"[ORDER] 委托失败: {result['error']}")
        else:
            ref = result.get("OrderRef", "")
            status = result.get("OrderStatus", "")
            print(f"[ORDER] 委托成功 OrderRef={ref} Status={status}")
    else:
        print("[ORDER] 未收到委托回报")


def handle_cancel(parsed, config, trade_session, logger):
    """处理撤单。"""
    if not trade_session:
        print("[ORDER] 交易未连接")
        return

    from openctp_ctpopt import soptthosttraderapi
    field = soptthosttraderapi.CThostFtdcInputOrderActionField()
    field.BrokerID = config["SOPT_BROKER_ID"]
    field.InvestorID = config["SOPT_USER_ID"]
    field.OrderRef = parsed["order_ref"]
    if not trade_session._spi:
        print("[ORDER] 交易未完全初始化，无法撤单")
        return
    field.FrontID = trade_session._spi.front_id
    field.SessionID = trade_session._spi.session_id
    field.ExchangeID = config.get("default_exchange_id", "SSE")
    field.ActionFlag = soptthosttraderapi.THOST_FTDC_AF_Delete

    print(f"[ORDER] 撤单 OrderRef={parsed['order_ref']} "
          f"FrontID={field.FrontID} SessionID={field.SessionID}")
    result = trade_session.cancel_order(field)
    if result:
        print(f"[ORDER] 撤单结果: {result}")
    else:
        print("[ORDER] 未收到撤单回报")
