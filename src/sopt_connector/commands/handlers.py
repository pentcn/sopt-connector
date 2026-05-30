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
