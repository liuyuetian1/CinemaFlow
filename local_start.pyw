"""Windows 本机密码框。密码仅随子进程环境传给 Flask 服务。"""

import os
import subprocess
import sys
import tempfile
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import ttk
from urllib.request import ProxyHandler, build_opener

import pymysql

project = Path(__file__).resolve().parent
url = "http://127.0.0.1:5088/"
http = build_opener(ProxyHandler({}))


def ready():
    try:
        with http.open(url, timeout=2) as response:
            return response.status == 200 and "光幕影院" in response.read(4096).decode(
                "utf-8", errors="ignore"
            )
    except OSError:
        return False


if ready():
    webbrowser.open(url)
    sys.exit(0)

root = tk.Tk()
root.title("CinemaFlow · 连接本机 MySQL")
root.resizable(False, False)
box = ttk.Frame(root, padding=22)
box.grid()
ttk.Label(box, text="连接 cinemaflow", font=("Microsoft YaHei UI", 15)).grid(
    row=0, columnspan=2, sticky="w"
)
ttk.Label(
    box,
    text="请输入 Workbench 连接本机数据库时使用的密码。\n网页演示账号和密码在浏览器里使用。",
).grid(row=1, columnspan=2, pady=8)
ttk.Label(box, text="MySQL 账号").grid(row=2, column=0, sticky="w")
user = ttk.Entry(box, width=34)
user.insert(0, os.getenv("CINEMAFLOW_DB_USER", "root"))
user.grid(row=2, column=1, pady=5)
ttk.Label(box, text="MySQL 密码").grid(row=3, column=0, sticky="w")
password = ttk.Entry(box, width=34, show="●")
password.grid(row=3, column=1)
message = tk.StringVar(value="密码仅用于本机连接。")
ttk.Label(box, textvariable=message, wraplength=360).grid(row=4, columnspan=2, pady=8)
log_path = Path(tempfile.gettempdir()) / "cinemaflow-web-start.log"


def start(event=None):
    if launch.instate(["disabled"]):
        return
    if ready():
        webbrowser.open(url)
        root.destroy()
        return
    try:
        with pymysql.connect(
            host="127.0.0.1",
            port=int(os.getenv("CINEMAFLOW_DB_PORT", "3306")),
            user=user.get().strip(),
            password=password.get(),
            connect_timeout=4,
        ) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='cinemaflow' AND table_name='t_user'"
                )
                needs_password = not cur.fetchone()[0]
                if not needs_password:
                    cur.execute(
                        "SELECT COUNT(*) FROM cinemaflow.t_user WHERE username IN ('screen_guest','screen_admin','screen_staff')"
                    )
                    needs_password = cur.fetchone()[0] < 3
    except pymysql.MySQLError as err:
        errors = {
            1045: "MySQL 拒绝登录（1045）。请核对账号、大小写和输入法，重新输入数据库密码。",
            2003: "无法连接 3306，请检查 Windows 服务 MySQL80 是否正在运行。",
            1049: "未找到 cinemaflow 数据库，请检查所连接的实例。",
            1044: "此账号无权访问 cinemaflow，请使用有权限的 MySQL 账号。",
        }
        message.set(errors.get(err.args[0], f"数据库连接失败（{err.args[0]}）。"))
        password.delete(0, "end")
        password.focus()
        return
    env = dict(
        os.environ,
        CINEMAFLOW_DB_USER=user.get().strip(),
        CINEMAFLOW_DB_PASSWORD=password.get(),
        PYTHONUTF8="1",
    )
    if needs_password and not env.get("CINEMAFLOW_DEMO_PASSWORD"):
        from tkinter.simpledialog import askstring

        new = askstring(
            "CinemaFlow",
            "首次启动，请设置三个演示账号的网页登录密码（8 至 128 位）。",
            show="●",
            parent=root,
        )
        if not new or not 8 <= len(new) <= 128:
            message.set("请重新连接并设置 8 至 128 位的网页登录密码。")
            return
        env["CINEMAFLOW_DEMO_PASSWORD"] = new
    password.delete(0, "end")
    with log_path.open("w", encoding="utf-8") as log:
        child = subprocess.Popen(
            [sys.executable, "-u", "run.py", "serve", "--port", "5088"],
            cwd=project,
            env=env,
            stdout=log,
            stderr=log,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    del env
    launch.state(["disabled"])
    message.set("凭据已验证，正在启动服务……")

    def check():
        if child.poll() is not None:
            message.set(f"服务未能启动，请查看 {log_path}")
            launch.state(["!disabled"])
            return
        if ready():
            message.set(f"网页已就绪，地址为 {url}。可关闭此窗口。")
            webbrowser.open(url)
        else:
            root.after(500, check)

    root.after(600, check)


launch = ttk.Button(box, text="连接并打开影院", command=start)
launch.grid(row=5, columnspan=2)
root.bind("<Return>", start)
root.after(200, password.focus_force)
root.mainloop()
