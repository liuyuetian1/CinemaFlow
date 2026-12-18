"""本机启动入口。默认运行演示站，verify 只访问独立测试库。"""

import argparse
import errno
import secrets
import socket
import threading

from waitress import create_server

from app import create_app, database
from app.bootstrap import initialize, inventory, startup_connection


def serve(port):
    # Windows 上 Waitress 默认允许复用地址。先独占端口，再连接数据库。
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            listener.bind(("127.0.0.1", port))
        except OSError as exc:
            if exc.errno != errno.EADDRINUSE and getattr(exc, "winerror", None) not in (
                10048, 10013
            ):
                raise
            raise SystemExit(
                f"端口 {port} 已被占用或不可用。请先停止原服务再启动，"
                f"或检查 http://127.0.0.1:{port}/ 是否已运行 CinemaFlow。"
            ) from None
        initialize()
        server = create_server(create_app(), sockets=[listener], threads=8)
        print(f"CinemaFlow  http://127.0.0.1:{server.effective_port}/", flush=True)
        server.run()


def verify():
    if not __debug__:
        raise SystemExit("验收需要启用 Python 断言，请勿使用 -O")
    from tests.acceptance import verify as check

    database.OPTIONS["database"] = "cinemaflow_test"
    password = secrets.token_urlsafe(24)
    initialize(test_password=password)
    server = create_server(
        create_app(), host="127.0.0.1", port=0, threads=8, asyncore_loop_timeout=1
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        check(f"http://127.0.0.1:{server.effective_port}", password)
    finally:
        # 等工作线程完成最后一次响应，再关闭通知套接字。
        server.task_dispatcher.shutdown()
        server.close()
        thread.join(timeout=3)


def main():
    parser = argparse.ArgumentParser(description="CinemaFlow 光幕影院")
    parser.add_argument(
        "action",
        nargs="?",
        default="serve",
        choices=["serve", "inspect", "init", "verify", "test"],
    )
    parser.add_argument("--port", type=int, default=5088)
    parser.add_argument(
        "--verify", action="store_true", help="在独立测试库执行端到端验收后退出"
    )
    args = parser.parse_args()
    if args.action in ("verify", "test") or args.verify:
        verify()
        return
    if args.action == "inspect":
        with startup_connection() as conn, conn.cursor() as cur:
            print(inventory(cur))
        return
    if args.action == "serve":
        serve(args.port)
    else:
        initialize()


if __name__ == "__main__":
    main()
