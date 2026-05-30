import sys
import cmd
from pathlib import Path

from sopt_connector.config import load_config
from sopt_connector.logging_setup import setup_logging
from sopt_connector.commands import handlers
from sopt_connector.sopt.trade import TradeSession
from sopt_connector.sopt.market_data import MarketDataSession


class SOPTConsole(cmd.Cmd):
    """SOPT 仿真接口测试终端。"""

    intro = "=" * 50 + "\n  SOPT/CTP 股票期权仿真接口测试终端 v0.1\n" + "=" * 50
    prompt = "sopt> "

    def __init__(self, config, trade_logger, md_logger, app_logger, trade_session=None, md_session=None):
        super().__init__()
        self.config = config
        self.trade_logger = trade_logger
        self.md_logger = md_logger
        self.app_logger = app_logger
        self.trade_session = trade_session
        self.md_session = md_session

    def parseline(self, line):
        """将连字符转为下划线，使 query-instruments 映射到 do_query_instruments。"""
        return super().parseline(line.replace("-", "_"))

    # --- 查询命令 ---
    def do_query_instruments(self, arg):
        """查询合约列表"""
        handlers.handle_query_instruments(self.trade_session, self.trade_logger)

    def do_query_account(self, arg):
        """查询资金账户"""
        handlers.handle_query_account(self.trade_session, self.trade_logger)

    def do_query_position(self, arg):
        """查询持仓"""
        handlers.handle_query_position(self.trade_session, self.trade_logger)

    # --- 行情命令 ---
    def do_subscribe(self, arg):
        """订阅行情: subscribe <InstrumentID>"""
        from sopt_connector.commands.parser import parse_subscribe
        parsed = parse_subscribe(arg)
        if parsed is None:
            print("用法: subscribe <InstrumentID>")
            return
        handlers.handle_subscribe(parsed["instrument_id"], self.md_session, self.md_logger)

    def do_unsubscribe(self, arg):
        """退订行情: unsubscribe <InstrumentID>"""
        from sopt_connector.commands.parser import parse_unsubscribe
        parsed = parse_unsubscribe(arg)
        if parsed is None:
            print("用法: unsubscribe <InstrumentID>")
            return
        handlers.handle_unsubscribe(parsed["instrument_id"], self.md_session, self.md_logger)

    # --- 交易命令 ---
    def do_order_test(self, arg):
        """测试限价委托: order-test <InstrumentID> <buy/sell> <open/close> <price> <volume>"""
        from sopt_connector.commands.parser import parse_order_test
        parsed = parse_order_test(arg)
        if parsed is None:
            print("用法: order-test <InstrumentID> <buy/sell> <open/close> <price> <volume>")
            return
        handlers.handle_order_test(parsed, self.config, self.trade_session, self.trade_logger)

    def do_cancel(self, arg):
        """撤单: cancel <order-reference>"""
        from sopt_connector.commands.parser import parse_cancel
        parsed = parse_cancel(arg)
        if parsed is None:
            print("用法: cancel <order-reference>")
            return
        handlers.handle_cancel(parsed, self.config, self.trade_session, self.trade_logger)

    # --- 重连命令 ---
    def do_reconnect_trade(self, arg):
        """重新连接交易前置"""
        print("[TRADE] 正在重新连接交易前置...")
        if self.trade_session:
            self.trade_session.release()
        from sopt_connector.sopt.trade import TradeSession
        try:
            self.trade_session = TradeSession(self.config, self.trade_logger)
            if self.trade_session.connect(timeout=self.config.get("request_timeout_seconds", 10)):
                print("[TRADE] 交易前置重连成功")
                if self.trade_session.authenticate(timeout=self.config.get("request_timeout_seconds", 10)):
                    print("[TRADE] 认证成功")
                if self.trade_session.login(timeout=self.config.get("request_timeout_seconds", 10)):
                    print(f"[TRADE] 交易登录成功")
            else:
                print("[TRADE] 重连超时")
        except Exception as e:
            print(f"[TRADE] 重连失败: {e}")

    def do_reconnect_md(self, arg):
        """重新连接行情前置"""
        print("[MD] 正在重新连接行情前置...")
        if self.md_session:
            self.md_session.release()
        from sopt_connector.sopt.market_data import MarketDataSession
        try:
            self.md_session = MarketDataSession(self.config, self.md_logger)
            if self.md_session.connect(timeout=self.config.get("request_timeout_seconds", 10)):
                print("[MD] 行情前置重连成功")
                if self.md_session.login(timeout=self.config.get("request_timeout_seconds", 10)):
                    print("[MD] 行情登录成功")
            else:
                print("[MD] 重连超时")
        except Exception as e:
            print(f"[MD] 重连失败: {e}")

    def do_relogin_trade(self, arg):
        """重新登录交易"""
        if not self.trade_session:
            print("[TRADE] 交易未连接，请先 reconnect-trade")
            return
        print("[TRADE] 正在重新登录...")
        if self.trade_session.login(timeout=self.config.get("request_timeout_seconds", 10)):
            print("[TRADE] 交易重登成功")
        else:
            print("[TRADE] 重登失败")

    def do_relogin_md(self, arg):
        """重新登录行情"""
        if not self.md_session:
            print("[MD] 行情未连接，请先 reconnect-md")
            return
        print("[MD] 正在重新登录...")
        if self.md_session.login(timeout=self.config.get("request_timeout_seconds", 10)):
            print("[MD] 行情重登成功")
        else:
            print("[MD] 重登失败")

    # --- 退出 ---
    def do_exit(self, arg):
        """退出程序"""
        print("正在退出...")
        self.app_logger.info("程序退出", extra={"action": "shutdown"})
        self._shutdown()
        return True

    def do_EOF(self, arg):
        """Ctrl+D 退出"""
        print()
        return self.do_exit(arg)

    def _shutdown(self):
        """释放资源：退订行情 → release MD → release Trade → 关闭日志。"""
        if self.md_session:
            self.md_session.unsubscribe_all()
            self.md_session.release()
        if self.trade_session:
            self.trade_session.release()
        # 关闭日志文件句柄
        import logging
        for h in logging.getLogger("app").handlers[:]:
            h.close()
            logging.getLogger("app").removeHandler(h)
        for h in logging.getLogger("trade").handlers[:]:
            h.close()
            logging.getLogger("trade").removeHandler(h)
        for h in logging.getLogger("md").handlers[:]:
            h.close()
            logging.getLogger("md").removeHandler(h)


def main():
    """启动流程。"""
    # 1. 加载配置
    config_path = Path("config.yaml")
    config = load_config(
        config_path=str(config_path) if config_path.exists() else None,
    )

    # 2. 初始化日志
    app_logger, trade_logger, md_logger = setup_logging(
        log_dir=config.get("log_dir", "logs"),
        log_level=config.get("log_level", "INFO"),
    )

    app_logger.info("程序启动", extra={"action": "startup"})
    app_logger.info("配置加载完成", extra={"broker": config.get("SOPT_BROKER_ID")})

    # 3. 连接交易前置
    trade_session = None
    try:
        trade_session = TradeSession(config, trade_logger)
        if trade_session.connect(timeout=config.get("request_timeout_seconds", 10)):
            app_logger.info("交易前置已连接", extra={"action": "trade_connected"})
            print("[TRADE] 交易前置连接成功")

            if trade_session.authenticate(timeout=config.get("request_timeout_seconds", 10)):
                print("[TRADE] 认证成功")
            else:
                print("[TRADE] 认证失败")

            if trade_session.login(timeout=config.get("request_timeout_seconds", 10)):
                print(f"[TRADE] 交易登录成功 FrontID={trade_session._spi.front_id}")
            else:
                print("[TRADE] 交易登录失败")
        else:
            print("[TRADE] 交易前置连接超时，查询命令不可用")
    except Exception as e:
        app_logger.error(f"交易初始化失败: {e}", extra={"action": "trade_init_fail"})
        print(f"[TRADE] 初始化失败: {e}")
        if trade_session:
            trade_session.release()
        trade_session = None

    # 4. 连接行情前置
    md_session = None
    try:
        md_session = MarketDataSession(config, md_logger)

        if md_session.connect(timeout=config.get("request_timeout_seconds", 10)):
            app_logger.info("行情前置已连接", extra={"action": "md_connected"})
            print("[MD] 行情前置连接成功")

            # 注册 tick 回调：记录到 md-events.log（必须在 connect 后，此时 _spi 已创建）
            md_session._spi.on_tick = lambda tick: md_logger.info(
                "Tick", extra={"instrument": tick.get("InstrumentID"),
                               "last_price": tick.get("LastPrice"),
                               "volume": tick.get("Volume")}
            )

            if md_session.login(timeout=config.get("request_timeout_seconds", 10)):
                print("[MD] 行情登录成功")
            else:
                print("[MD] 行情登录失败")
        else:
            print("[MD] 行情前置连接超时，订阅命令不可用")
    except Exception as e:
        app_logger.error(f"行情初始化失败: {e}", extra={"action": "md_init_fail"})
        print(f"[MD] 初始化失败: {e}")
        if md_session:
            md_session.release()
        md_session = None

    # 5. 进入交互循环
    console = SOPTConsole(
        config, trade_logger, md_logger, app_logger,
        trade_session=trade_session,
        md_session=md_session,
    )
    try:
        console.cmdloop()
    except KeyboardInterrupt:
        print("\n[APP] 收到 Ctrl+C，退出中...")
        app_logger.info("程序退出", extra={"action": "shutdown"})
        console._shutdown()


if __name__ == "__main__":
    main()
