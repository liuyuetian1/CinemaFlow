# 参与 CinemaFlow

欢迎改进选座规则、推荐理由、影院业务和使用文档。复现问题时，尽量给出别人可以重复的操作。

## 从哪里入手

| 想改进的部分 | 第一个文件 | 怎么检查 |
| --- | --- | --- |
| 连座算法 | [seat-finder.js](static/seat-finder.js) | 运行 `node --test tests/seats.test.cjs`，并在[离线示例](examples/seats.html)切换三个场景 |
| 观影推荐 | [recommendations.py](app/services/recommendations.py) | 运行 `python -m unittest tests.test_recommendations -v`，检查推荐原因和排除条件 |
| 锁座、退款与核销 | [booking.md](docs/booking.md) | 在测试库运行 `python run.py verify`，核对[退款与复售结果](docs/testing.md) |
| 界面与文档 | [templates](templates)、[static](static) | 检查桌面和窄屏布局，确认截图、链接和提示与操作一致 |

## 提交修改

1. Fork 仓库，克隆自己的副本并创建分支，例如 `git switch -c improve/seat-selection`。
2. 按 [README 的启动步骤](README.md#快速启动)配置环境。仅修改静态选座示例时，可直接双击 `examples/seats.html`。
3. 运行与改动相关的测试。若修改了 Python 服务，先运行 `python -m unittest discover -v`。涉及数据库时，`verify` 会写入专用库 `cinemaflow_test` 并重设该库的演示密码，请确认目标实例没有同名业务库。
4. 提交前查看 `git diff --cached`。不要加入真实订单、密码、数据库备份、个人图片或含私人信息的截图。
5. 发起 Pull Request，写明要解决的问题、修改内容和验证结果。界面改动建议附上修改前后的截图。

## 反馈问题

[报告错误或提出建议](https://github.com/liuyuetian1/CinemaFlow/issues/new/choose)。例如，选座问题可写清场景、人数、偏好区域、已有座位和预期结果。请勿在公开讨论中粘贴密码、令牌或可用票码。

## 发布范围

GitHub Pages 只发布 [独立选座示例](examples/seats.html)及五个静态依赖。修改引用文件时，同时检查 [Pages 工作流](.github/workflows/pages.yml) 的触发路径和发布清单。完整购票业务需要在本地运行。项目使用 [MIT 许可](LICENSE)。
