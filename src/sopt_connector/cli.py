import sys
import cmd
import signal
from pathlib import Path

from sopt_connector.config import load_config
from sopt_connector.logging_setup import setup_logging


class SOPTConsole(cmd.Cmd):
    """SOPT 仿真接口测试终端。"""

    intro = "=" * 50 + "\n  SOPT/CTP 股票期权仿真接口测试终端 v0.1\n" + "=" * 50
    prompt = "sopt> "

    def __init__(self, config, trade_logger, md_logger, app_logger):
        super().__init__()
        self.config = config
        self.trade_logger = trade_logger
        self.md_logger = md_logger
        self.app_logger = app_logger
        self.trade_session = None  # Task 7 后赋值
        self.md_session = None     # Task 9 后赋值

    # --- 查询命令 ---
    def do_query_instruments(self, arg):
        """查询合约列表"""
        print("[QUERY] 查询合约 (TODO)")

    def do_query_account(self, arg):
        """查询资金账户"""
        print("[QUERY] 查询资金 (TODO)")

    def do_query_position(self, arg):
        """查询持仓"""
        print("[QUERY] 查询持仓 (TODO)")

    # --- 行情命令 ---
    def do_subscribe(self, arg):
        """订阅行情: subscribe <InstrumentID>"""
        print(f"[MD] 订阅行情: {arg} (TODO)")

    def do_unsubscribe(self, arg):
        """退订行情: unsubscribe <InstrumentID>"""
        print(f"[MD] 退订行情: {arg} (TODO)")

    # --- 交易命令 ---
    def do_order_test(self, arg):
        """测试限价委托: order-test <InstrumentID> <buy/sell> <open/close> <price> <volume>"""
        print(f"[ORDER] 测试委托: {arg} (TODO)")

    def do_cancel(self, arg):
        """撤单: cancel <order-reference>"""
        print(f"[ORDER] 撤单: {arg} (TODO)")

    # --- 重连命令 ---
    def do_reconnect_trade(self, arg):
        """重新连接交易前置"""
        print("[TRADE] 重连交易前置 (TODO)")

    def do_reconnect_md(self, arg):
        """重新连接行情前置"""
        print("[MD] 重连行情前置 (TODO)")

    def do_relogin_trade(self, arg):
        """重新登录交易"""
        print("[TRADE] 重登交易 (TODO)")

    def do_relogin_md(self, arg):
        """重新登录行情"""
        print("[MD] 重登行情 (TODO)")

    # --- 退出 ---
    def do_exit(self, arg):
        """退出程序"""
        print("正在退出...")
        self._shutdown()
        return True

    def do_EOF(self, arg):
        """Ctrl+D 退出"""
        print()
        return self.do_exit(arg)

    def _shutdown(self):
        """释放资源。"""
        # Task 7, 9 完成后补充 release 调用
        pass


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

    # 3. 连接交易前置 (Task 7 后实现)
    # trade_session = TradeSession(config, trade_logger)
    # trade_session.connect()

    # 4. 连接行情前置 (Task 9 后实现)
    # md_session = MarketDataSession(config, md_logger)
    # md_session.connect()

    # 5. 进入交互循环
    console = SOPTConsole(config, trade_logger, md_logger, app_logger)
    try:
        console.cmdloop()
    except KeyboardInterrupt:
        print("\n[APP] 收到 Ctrl+C，退出中...")
        console._shutdown()

    app_logger.info("程序退出", extra={"action": "shutdown"})


if __name__ == "__main__":
    main()
