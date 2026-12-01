<p align="center">
  <a href="README.md"><strong>中文</strong></a> | <a href="README.en.md">English</a>
</p>

# 小小白机器人端代码

运行在主控板上的控制代码，以及配套的头部固件、Web UI 和安卓 App。

| 目录 | 内容 |
| :--- | :--- |
| `src/` | 控制循环、各动作（`src/moves/`）、IMU / 舵机驱动、语音、音乐 |
| `src/agents/` | 部署用的 ONNX 策略和参考动作 |
| `src/api/` | 机器人 HTTP API 与 Web UI 后端（`http://<robot-ip>:8000/`） |
| `src/sim/`, `src/debug/` | MuJoCo 仿真运行与 sim-to-real 调试工具 |
| `src/model/mjcf/` | 机器人 MJCF 模型（网格引用 `../mjlab_xiaoxiaobai` 中的同一份文件，仅仿真 / 调试使用） |
| `webui/` | 浏览器控制面板 |
| `console/` | 电脑端多机器人控制台 |
| `firmware/xiao_face/` | 头部表情屏 / 扬声器 / 摄像头固件 |
| `android/` | 小小白安卓 App |
| `systemd/` | 开机自启服务 |
| `image/` | 树莓派 SD 卡镜像的构建脚本（`make image`） |
| `calibration/` | 舵机零位与关节限位标定 |

## 使用

所有操作都在电脑上通过 `Makefile` 经 SSH 完成，默认机器人主机名为 `xiaoxiaobai`（可用 `HOST=...` 覆盖）。机器人上的代码目录是 `~/xiaoxiaobai`。

下表中省略 `HOST` 的远程命令，要求先按[主教程的 SSH 配置](../README.md#2-配置-ssh)设置 `xiaoxiaobai` 别名（包含机器人的 IP 和用户名）。不配置别名时，请在电脑的本目录下明确指定目标：

```bash
make setup HOST=user@192.168.1.100
make run HOST=user@192.168.1.100
```

把示例 IP 换成机器人实际 IP；小小白镜像的用户名是 `user`，官方系统使用自己设置的用户名。`HOST=...` 只对当前命令生效，每次运行远程命令都要指定。


| 命令 | 作用 |
| :--- | :--- |
| `make setup` | 同步代码并在机器人上安装依赖（`uv sync --frozen`） |
| `make image` | 打包可直接烧录的树莓派镜像（`build/image/xiaoxiaobai-<日期>.img.xz`，需要 sudo） |
| `make run` | 同步代码，在机器人上启动 API + Web UI，并在本机浏览器打开 |
| `make stop` | 停止控制循环并卸力 |
| `make api-enable` | 开机自启 API 服务 |
| `make api-dev` | 在本机以模拟模式运行 API / Web UI（无需硬件） |
| `make sim` | 在 MuJoCo 中运行控制代码 |
| `make firmware-uart` | 编译头部固件并经主控串口烧录 |
| `make app-apk` | 构建安卓 App（需要 JDK 17+ 和 Android SDK） |
| `make shutdown` | 安全关机（断电前务必执行） |

完整命令见 `Makefile`。

### Windows 桌面仿真

请保留完整仓库目录结构，模型会引用相邻 `mjlab_xiaoxiaobai/` 中的网格文件。本机已用 Python 3.13 验证。

在本目录创建独立环境并安装仿真依赖，无需连接机器人：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-sim.txt
.\start-sim.ps1
```

安装完成后，也可以直接双击仓库根目录的 `start-xiaoxiaobai-sim.cmd` 启动。若 PowerShell 执行策略阻止 `.ps1` 脚本，使用这个 `.cmd` 入口即可。

若环境由 `uv venv` 创建，可用 `uv pip install --python .venv\Scripts\python.exe -r requirements-sim.txt` 安装依赖。已有环境无需重复创建。

启动后同时打开 MuJoCo 画面和中文动作控制面板，默认启用行走策略并保持零速度。在控制面板点击按钮即可运行；键盘快捷键在两个窗口中都可使用。

- **基本控制**：站立复位、站立保持（主动平衡）、前进、后退、左右转向、停止和退出。
- **训练动作**：广播体操、探头偷看，调用仓库已有 ONNX 策略和参考动作；完成后自动回到原地平衡。本入口不播放配乐。
- **上肢动作**：手臂和头部编排，包括上肢舞蹈、挥手、比心、鼓掌、敬礼等，双腿由行走策略保持平衡；不包含面部屏幕和语音。当前模型只能左右转头，无法显示原编排中的头部俯仰。
- **使用条件**：列出当前不能完整演示的动作，并禁用对应按钮。点头缺少可运动的头部俯仰关节；鞠躬编排没有躯干弯腰。自主起身、翻身没有现成的部署模型；轮滑和地面休闲动作需要对应场景。站立复位是重置仿真姿态，不是自主起身策略。

原动作名不一定代表已经实现的全身能力。面板将「激动跺脚」改为「激动摆臂」：原始关键帧只交替摆动双臂，没有抬脚、落脚或跺脚指令。「跳舞」改为「上肢舞蹈」，「伸懒腰」改为「双臂伸展」，「打哈欠」改为「抬手伸展」，「难过」显示为「垂臂摇头」。这些名称描述当前画面能呈现的动作。真正的跺脚需要另行实现和验证腿部动作及平衡控制，不能通过重命名或点击上肢按钮获得。

方向按钮会持续移动，松开不会停止；点击「停止动作」或按 X 停下。动作切换会互斥处理全身策略；上肢动作收回后才开始体操或偷看。再次点击正在运行的体操或偷看会从头开始。跌倒后点击「站立复位」。关闭控制面板也会退出仿真。

表演按物理仿真时间推进，电脑卡顿时演示会变慢。面板的站立保持使用主动平衡策略，未提供容易倾倒的纯位置站立模式。

| 按键 | 操作 |
| :--- | :--- |
| ↑ / ↓ | 低速前进 / 后退 |
| ← / → | 低速左转 / 右转 |
| X | 停止动作和移动，站立时回到原地平衡 |
| R | 停止当前动作，复位站姿并重新开启平衡 |
| 1 / V | 原地平衡 |
| 2 / U | 上肢舞蹈（无腿部舞步） |
| 3 / 4 | 广播体操 / 偷看 |
| 5 / H | 挥手 |
| 6 / 7 | 比心 / 鼓掌 |
| Q | 退出仿真 |

跌倒后先按 X，再按 R。状态文件保存在 `logs/sim/status.json`。此入口运行已有 ONNX 策略；强化学习训练见 `../mjlab_xiaoxiaobai/README.md`。

不需要控制面板时运行 `.\start-sim.ps1 --no-panel`。面板使用 Python 自带的 Tkinter；若 Python 安装未包含 Tcl/Tk，可补装该组件或使用 `--no-panel`。

修改控制逻辑后可在本目录验证：

```powershell
$env:PYTHONPATH = "$PWD\src"
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_sim_actions.py
.\.venv\Scripts\python.exe tests/verify_sim_actions.py
```

第二条验证使用真实 ONNX 策略和 BAM 物理模型，仅替换显示窗口并使用仿真时钟加速，结果保存在 `logs/sim/actions_verification.json`；不代表真实机器人的动作验证。

## 策略模型

| 文件 | Web UI 名称 | 说明 |
| :--- | :--- | :--- |
| `walk_low_battery_1.onnx` | 低电量步态1 | 默认行走策略，在 5-8 V 供电电压范围内训练 |
| `walk_low_battery_2.onnx` | 低电量步态2 | 在 1 的基础上加入行走中电池掉电的训练，电压下降时更稳 |
| `walk_free_arms.onnx` | （走跑·上肢自由） | 上肢自由模式下的行走策略，只控制腿 |
| `skate_glide.onnx` | 双脚滑行 | 默认滑板策略 |
| `skate_single_leg.onnx` | 单脚蹬滑 | 单腿蹬地的滑板策略 |

步态和滑板策略可以在 Web UI「运动」页切换，列表定义在 `src/constants.py` 的 `WALK_AGENTS` / `SKATE_AGENTS`。

## 安卓 App

App 只是机器人 Web UI 的壳（WebView 加载 `http://<robot-ip>:8000`），外加本地 YOLO 姿态识别，所以 Web UI 的改动不需要重新打包。编译好的安装包在仓库根目录的 `release/`。

## License

GNU GPL v3，见 [LICENSE](LICENSE)。`src/fonts/` 中的 Noto Sans SC 字体使用 SIL Open Font License，见 `src/fonts/OFL.txt`。
