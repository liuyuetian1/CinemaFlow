<p align="center">
  <img src="docs/cover.jpg" alt="CinemaFlow 光幕影院 · 银幕上的月光列车" width="100%">
</p>

<p align="center">
  <strong>CinemaFlow 光幕影院</strong><br>
  为同行的人找座，为看完电影的人推荐下一场。
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&amp;logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/Flask-3.1-142943?logo=flask&amp;logoColor=white" alt="Flask 3.1">
  <img src="https://img.shields.io/badge/MySQL-8.0-26778A?logo=mysql&amp;logoColor=white" alt="MySQL 8.0">
  <img src="https://img.shields.io/badge/JavaScript-ES2022-956218?logo=javascript&amp;logoColor=white" alt="JavaScript ES2022">
  <a href="https://github.com/liuyuetian1/CinemaFlow/actions/workflows/checks.yml"><img src="https://github.com/liuyuetian1/CinemaFlow/actions/workflows/checks.yml/badge.svg?branch=main" alt="自动化测试"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-4A756B" alt="MIT License"></a>
</p>

<p align="center">
  <a href="https://liuyuetian1.github.io/CinemaFlow/"><strong>在线体验同行选座 ↗</strong></a>　·　
  <a href="#个性化观影推荐">观影推荐</a>　·　
  <a href="#快速启动">本地运行</a>　·　
  <a href="#系统架构">系统架构</a>　·　
  <a href="#开发文档">开发文档</a>　·　
  <a href="https://github.com/liuyuetian1/CinemaFlow/releases">下载版本</a>
</p>

CinemaFlow 是一个可以在本地运行的影院售票系统。观众在线选座，售票员在柜台代购，两边共用同一场次的座位。管理员负责排片和运营。支付使用模拟余额。

## 快速体验

**只想试试选座？** [打开在线示例](https://liuyuetian1.github.io/CinemaFlow/)，无需注册。先找 3 个连座，再把场景切到「双区厅」，尝试让 5 个人坐在一起。想离线体验，下载并解压整个项目，双击 [examples/seats.html](examples/seats.html)。

**想体验完整购票流程？** [启动本地系统](#快速启动)，选择下方任意场景。在线示例只使用模拟座位，不连接本地数据库，也不会生成订单。

| 想体验什么 | 可以这样试 |
| --- | --- |
| **同行选座** | 进入一场放映，设置人数和前中后排偏好。点「帮我找座」，再手动调整座位，查看总价。 |
| **个性化观影推荐** | 用观众账号购买《月光列车》并支付，复制票码。切换到售票员账号检票，再用原观众账号回到首页，看看推荐卡片上写了哪些共同主题。 |
| 退票与座位复售 | 另买一张尚未开场的电影票，先别检票。在「我的订单」办理整单退票，再回到同一场次，看看原座位能否重新选择。 |
| 影院运营 | 用管理员账号上传海报、上架影片并安排场次。切回观众账号搜索新片，购票后再到管理员的「营业报表」查看票房和余座。 |

<details>
<summary><strong>展开完整功能表 · 观众、售票员、管理员</strong></summary>

| 角色 | 网页入口 | 可以做什么 |
| --- | --- | --- |
| 观众 | 登录 / 注册、影片排片 | 注册账号，按片名搜索，按类型和上下架状态筛选，查看影片简介、放映时间、影厅、票价和余座 |
| 观众 | 选座、确认订单 | 手动选座或寻找连座，核对票数和总价，锁座后在倒计时内选用优惠券、支付并出票 |
| 观众 | 我的订单 | 查看余额、积分、历史订单和每张票的检票状态，复制票码、打印影票，按规则办理整单退款 |
| 售票员 | 售票台 | 选择场次，填写观众账号代购，或使用柜台模拟余额开单 |
| 售票员 | 检票 | 输入票码核销，核对片名、影厅和排座。已退票或重复使用的票码会被拒绝 |
| 管理员 | 影院管理 → 影片 | 新增和编辑影片，维护片名、类型、时长、简介及上下架状态，上传或更换海报 |
| 管理员 | 影院管理 → 影厅与座位、排片 | 按行列生成座位，设置座位类型和启用状态，安排场次、票价及语言版本，检查时段冲突并按条件取消场次 |
| 管理员 | 影院管理 → 会员与优惠 | 调整会员等级，增加模拟余额，发放满减券或折扣券 |
| 管理员 | 营业报表 | 按日期查询营业日报，查看影片票房、场次余票与上座率、会员消费 |

</details>

## 同行选座

**一排只剩四个连座，两个人该坐哪里？** 如果选正中间两席，下一对观众就只能分开坐。CinemaFlow 会同时考虑离银幕中线的距离、偏好的排数，以及左右会不会留下孤立的单座。

[![选择人数、换一组、避开过道和临近满座时的选座演示](docs/screenshots/seat-demo.gif)](https://liuyuetian1.github.io/CinemaFlow/)

支持 1 至 12 人。推荐只使用同排连续的普通空座，避开过道、特殊座位及不可售座位。找不到连座时保留原有选择。提交订单才会锁座。

[立即试用](https://liuyuetian1.github.io/CinemaFlow/) · [独立 JavaScript 算法](static/seat-finder.js) · [改布局与调权重](docs/seat-finder.md) · [静态截图](docs/screenshots/lab.webp)

## 个性化观影推荐

**看过《月光列车》，为什么会推荐一部悬疑片？** 《被遗忘的邮差》与它都以书信为线索，还讲到了相隔多年的往事。首页会说明是哪部旧片、哪个主题促成了这次推荐。

![从影片首页、柜台检票到推荐卡片和新片详情](docs/screenshots/movie-demo.gif)

<details>
<summary><strong>推荐如何计算 · 类型、主题和时间权重</strong></summary>

首页最多推荐 3 部已上架、未来有在售场次且有余座的电影。已付款未退的影片不会再推荐。只把检过票的电影计入偏好，一部电影按最后检票时间计一次，最近 10 部参与打分。未检票、已退款的订单不增加偏好分。没有匹配时保留普通首页。搜索、分类筛选和下架列表不显示推荐。

[推荐代码](app/services/recommendations.py) 在本机匹配类型及片名、简介中的主题词。同类型加 4 分，每个相同主题加 2 分，最多计算两个主题。历史影片从新到旧分别乘以 10 到 1 的权重，累加后取前三名，同分优先显示最近有场次的影片。可扩充 `THEMES` 词表来适配其他片库，无需训练模型或调用外部服务。

</details>

[推荐算法](app/services/recommendations.py) · [测试示例](tests/test_recommendations.py) · [静态截图](docs/screenshots/recommendations.webp)

## 界面预览

<p align="center">
  <img src="docs/screenshots/home.webp" width="72%" alt="桌面版影片首页">
  <img src="docs/screenshots/mobile.webp" width="24%" alt="390 像素宽度的同一页面">
</p>

[桌面选座](docs/screenshots/seats.webp) · [手机宽度选座](docs/screenshots/seats-mobile.webp) · 手机截图来自桌面浏览器的窄屏预览。

<details>
<summary><strong>移动端预览与二次开发 · 局域网调试、手机网页与小程序</strong></summary>

CinemaFlow 使用响应式网页，同一套购票页面会随屏幕宽度调整布局。在手机宽度下，[首页](docs/screenshots/mobile.webp)的影片海报排成两列，个性化推荐卡片可以横向滑动。[选座页](docs/screenshots/seats-mobile.webp)把同行人数、区域偏好和票价移到座位图下方，给座位图留出更多横向空间。

**截图的验证范围**　两张截图均来自桌面浏览器中宽 390 像素的页面，展示了窄屏布局，尚未用真实手机验证。想在电脑上预览，可启动项目，在浏览器开发者工具中切换到设备模拟模式，将页面宽度设为 390 像素。

### 如何让手机访问电脑上的演示站

完整系统默认只监听电脑的 `127.0.0.1:5088`。手机上的 `127.0.0.1` 指向手机自身，即使连接同一个 Wi-Fi，也无法直接打开电脑上的这个地址。以下是供二次开发者参考的局域网调试步骤，项目尚未提供一键开启选项。

1. 将电脑和手机接入允许设备互访的可信局域网。Windows 用户可用 `ipconfig` 查看电脑当前联网网卡的 IPv4 地址。
2. 在 [run.py](run.py) 的 `serve()` 中，把 `listener.bind(("127.0.0.1", port))` 里的地址改为电脑的局域网 IPv4 地址，保留端口参数。用终端运行 `python run.py`，调试时以修改后的地址为准。
3. 如果防火墙拦截连接，仅允许可信专用网络内的设备访问网页端口。假设电脑地址为 `192.168.1.105`，手机浏览器应打开 `http://192.168.1.105:5088/`。手机通过 Flask 访问业务数据，MySQL 继续仅供电脑本机连接。
4. 可在手机上登录观众账号选座，在电脑上登录售票员账号检票，观察同一笔订单的状态变化。调试时使用演示账号和模拟余额，结束后恢复原监听地址并撤销临时防火墙规则。

### 可以复用哪些部分

开发手机购票网页时，可以沿用[首页布局](static/cinema.css)、[选座样式](static/seating.css)和[连座算法](static/seat-finder.js)，再用真机检查触控选座、横竖屏切换和订单提交。若要开发小程序或原生 App，可将[购票](app/services/booking.py)和[观影推荐](app/services/recommendations.py)逻辑封装成后端 API，由移动客户端调用。正式上线前还需完善身份认证、HTTPS、支付接入和真机测试。

</details>

## 快速启动

需要 Python 3.11 或更高版本和本地 MySQL Server。已在 Windows、Python 3.15、MySQL 8.0.46 上验证。先启动 MySQL 服务，默认连接 127.0.0.1 的 3306 端口，网页只监听本机。首次安装 Python 依赖需要联网。无需安装 Workbench 或 Node.js。

程序使用固定库名 `cinemaflow` 和 `cinemaflow_test`。请使用独立空库或专用实例，避免与其他项目同名。无需手动导入 SQL。

在 Windows 可以双击 `start.cmd`。也可以在 PyCharm 打开项目根目录，用终端执行以下命令。已有可用的虚拟环境时，直接执行最后一行。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

macOS 或 Linux 使用 `.venv/bin/python` 替代 Windows 的虚拟环境解释器。PyCharm 也可以选中该项目自己的解释器，直接运行根目录的 `run.py`。

1. 在本机提示框或终端输入 MySQL 密码。首次启动会创建 `cinemaflow` 库，建表并写入虚构影片、影厅和未来场次。
2. 首次创建演示账号时，另设一个 8 至 128 位的本地演示密码，三个账号共用。请勿复用数据库密码。再次启动保留已有账号。
3. 打开 [http://127.0.0.1:5088/](http://127.0.0.1:5088/)。终端启动时用 Ctrl+C 停止。

同一时间只用一种方式启动。关闭浏览器后后台服务仍可能在运行。如果要在 PyCharm 里调试，先停止之前的服务，再运行 `run.py`。遇到端口占用提示时，请先核对已有服务。更新代码后需要重启服务才能加载新版表单。

| 身份 | 演示账号 | 适合体验的操作 |
| --- | --- | --- |
| 观众 | `screen_guest` | 选座、用券支付、查看票码、整单退款 |
| 售票员 | `screen_staff` | 柜台代购、按票码核销 |
| 管理员 | `screen_admin` | 影片、影厅、排片、会员、发券及报表 |

首次初始化会为每部演示影片创建一场放映。场次到期后，用管理员进入「影院管理 → 排片」添加未来场次。演示数据不会在重启时覆盖已有交易。

## 系统架构

```mermaid
flowchart TD
    web["浏览器 · 观众 / 售票员 / 管理员"] -->|HTTP| app["Waitress + Flask"]
    web --- seats["JavaScript · 同行选座"]
    app --> booking["订单与核销"]
    app --> picks["影片推荐"]
    app --> admin["影院管理与报表"]
    booking & picks & admin --> db["PyMySQL"]
    db --> mysql[("MySQL 8.0 · 表、视图、触发器、存储过程")]
    classDef dark fill:#172438,stroke:#6787a5,color:#f1f5fc
    classDef gold fill:#392c21,stroke:#ffbd65,color:#ffda98
    class web,app,booking,admin,db,mysql dark
    class picks,seats gold
```

浏览器推荐连座，服务器重新核对价格和余座。两个会话同时提交同一个座位时，MySQL 按座位编号依次加锁。有一个座位冲突，整组申请就会回滚。

<details>
<summary><strong>购票与库存规则 · 锁座、退票复售与检票</strong></summary>

- **同一座位能卖几次？** 不同场次独立管理。支付后同场同座只能有一张有效票，退票后新票可售，旧票仍可追溯。
- **两人同时下单会怎样？** 锁座过程按座位编号排序，依次用 `FOR UPDATE` 读最新状态。任一冲突都回滚整组座位。测试还会查询数据库，确认只产生一个待支付订单。
- **等待付款会一直持有行锁吗？** 锁座操作提交后释放行锁，保留期由场次座位的状态、订单号和时间表示。支付会再次校验时限，最长保留 15 分钟。
- **检票和退款同时发生呢？** 两个操作都先锁住同一订单行。任意一张票已经核销时，整单不可退款。

</details>

## 开发文档

| 想做什么 | 从哪里开始 |
| --- | --- |
| 复用选座组件 | [布局和打分示例](docs/seat-finder.md) · [示例页面](examples/seats.html) |
| 跟踪一次购票请求 | [从网页到 SQL](docs/booking.md) · [数据库脚本](sql/business.sql) |
| 核对订单、优惠和退款 | [测试步骤](docs/testing.md) · [Workbench 查询](docs/workbench.sql) |
| 修改或反馈 | [贡献指南](CONTRIBUTING.md) · [提交问题](https://github.com/liuyuetian1/CinemaFlow/issues/new/choose) |

<details>
<summary><strong>上传影片海报与查看数据库</strong></summary>

管理员进入「影院管理 → 影片」，在新增或编辑表单选择本地图片，预览后点「保存影片」。支持 JPG、PNG、静态 WebP，文件不超过 5 MB，像素总数不超过 2000 万。建议使用宽高比 2∶3 的竖图。编辑时留空会保留原图。上架后还需创建排片，观众才可以选座。

海报以 WebP 格式保存在 `static/uploads/posters/`，影片表的 `poster_url` 保存访问路径。此目录不随 Git 提交，迁移或备份时请同时保存数据库和上传目录。

在 MySQL Workbench 连接运行项目的 MySQL 实例，打开 [只读查询脚本](docs/workbench.sql)。把光标放在影片查询语句中，按 Ctrl+Enter。网页保存后再次执行即可核对变化。

</details>

<details>
<summary><strong>运行测试 · 单元测试、并发抢座和完整业务验收</strong></summary>

要核对优惠券、退款金额、座位复售和票码状态，请参考[购票与退款测试示例](docs/testing.md)。

下列两条命令在 Windows 项目根目录执行。另有可选的独立算法测试，安装 Node.js 22 后运行 `node --test tests/seats.test.cjs` 即可，无需 npm 安装依赖。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe run.py verify
```

第一条命令无需启动 MySQL。第二条启动临时 HTTP 服务，仅使用独立库 `cinemaflow_test`，写入新的测试批次并重新生成该测试库的演示密码，完成后退出。请将此库专用于验收，同一实例上一次运行一个批次。测试覆盖权限、海报上传、排片冲突、两档退款、同座重售、重复检票、检票后的个性化推荐、并发抢座、多座回滚及超时释放。

如需在无网页请求时自动释放座位，MySQL 事件调度器需处于 ON 状态。访问选座或订单页也会触发超时检查。`python run.py inspect` 可只读查看已初始化的演示库行数。

</details>

<details>
<summary><strong>环境变量与数据库权限</strong></summary>

| 环境变量 | 作用 | 默认值 |
| --- | --- | --- |
| `CINEMAFLOW_DB_USER` | 本机 MySQL 用户 | root |
| `CINEMAFLOW_DB_PORT` | 本机 MySQL 端口 | 3306 |
| `CINEMAFLOW_DB_PASSWORD` | MySQL 凭据 | 终端或启动器本地输入 |
| `CINEMAFLOW_DEMO_PASSWORD` | 创建缺失的演示账号 | 本地设置 |

程序读取进程环境变量，不自动加载文件。推荐使用本地输入。数据库用户需对目标库具备初始化及读写权限，包括创建临时表、视图、触发器、例程和事件。若没有建库权限，可先由数据库管理员创建相应库并授予库内权限。启动逻辑只补建缺失的存储过程、触发器和事件，修改其定义时需单独迁移。

</details>

<details>
<summary><strong>常见问题 · 页面没有更新、没有场次、没有推荐</strong></summary>

- **页面还是旧版？** 确认只运行了一个服务。在 PyCharm 停止旧进程，重新运行 `run.py` 后刷新页面。
- **上架了却无法选座？** 影片上架和创建场次是两个步骤。请检查管理员是否安排了未来的在售场次。
- **首页没有推荐？** 先用售票员账号核销一张影票，再切回同一观众账号。清空搜索和筛选条件，确认还有匹配的可售影片。
- **在线示例没有支付按钮？** GitHub Pages 仅展示独立选座组件。要生成订单、支付或检票，请启动本地系统。

</details>

## 开源与复用

采用 [MIT License](LICENSE)。复用代码时请保留版权和许可声明。第三方依赖遵循各自许可。仓库封面、首页横幅与虚构影片海报使用 AI 生成，截图及动图来自实际运行的演示。分享代码前请检查个人配置、数据库导出和上传目录。
