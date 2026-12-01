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
| `studio/`, `src/studio/` | [创造工坊：积木编程、实时仿真、Python 导出](STUDIO.md) |
| `console/` | 电脑端多机器人控制台 |
| `firmware/xiao_face/` | 头部表情屏 / 扬声器 / 摄像头固件 |
| `android/` | 小小白安卓 App |
| `systemd/` | 开机自启服务 |
| `image/` | 树莓派 SD 卡镜像的构建脚本（`make image`） |
| `calibration/` | 舵机零位与关节限位标定 |

## 积木编程工坊

已安装本地仿真环境后，在仓库根目录双击 `start-xiaoxiaobai-studio.cmd`，即可打开积木编程网页。在浏览器中拖拽动作、组合循环和条件，并观察真实仿真状态。支持项目导入导出与 Python 下载；硬件 / AI 未接入能力会说明条件。详见 [工坊使用说明](STUDIO.md)。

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

启动后同时打开 MuJoCo 画面和中文动作控制面板，默认启用行走策略并保持零速度。每个动作一个按钮：点击后自动准备场景、道具与初始姿态，随后运行；键盘快捷键在两个窗口中都可使用。

- **基本控制**：站立复位、站立保持（主动平衡）、前进、后退、左右转向、停止和退出。
- **训练动作**：广播体操、探头偷看，调用仓库已有 ONNX 策略和参考动作；完成后自动回到原地平衡。本入口不播放配乐。
- **轮滑动作**：双脚滑行、单脚蹬滑。自动创建带八个自由转动轮子的模型，匹配原训练中的轮子质量、轴承阻力和接触摩擦，复位后运行对应策略。
- **地面动作**：仰躺撑起、撑坐后躺下、躺地休闲、坐地休闲、坐凳晃腿、仰躺起床伸展。自动准备仰躺或撑坐姿态；坐凳动作还会自动放置对应尺寸的凳子。采用原地面任务的关节范围、质量和身体碰撞形状。
- **上肢动作**：手臂和头部编排，包括上肢舞蹈、挥手、比心、鼓掌、敬礼等，双腿由行走策略保持平衡；不包含面部屏幕和语音。当前模型只能左右转头，无法显示原编排中的头部俯仰。
- **使用条件**：保留当前不能执行的动作入口，点击后显示具体原因。自主起身、翻身、坐下、坐起、拖拽和全身舞蹈训练任务缺少对应部署模型；点头缺少可运动的头部俯仰关节；鞠躬和真正的跺脚还没有对应全身控制。不会用参考动画替代控制，也不会自动开始耗时的强化学习训练。

场景准备通过**仿真复位**设置初始位置与姿态，不代表机器人自主完成了坐下、躺下或起身。准备完成后，机器人由已有策略或关节编排驱动，在 MuJoCo/BAM 物理模型中运动。当前模型没有头部俯仰关节，因此地面编排中的头部俯仰也不可见。

例如，站立时点击「坐凳晃腿」，会自动创建凳子、将机器人放到匹配的坐姿，再开始晃腿；随后点击「广播体操」，会自动切回普通双足场景、复位站姿并开始体操。从仰躺撑起到躺下会连续执行，保留当前地面场景。首次点击「撑坐后躺下」也会先准备撑坐姿态，再执行躺下。

原动作名不一定代表已经实现的全身能力。面板将「激动跺脚」改为「激动摆臂」：原始关键帧只交替摆动双臂，没有抬脚、落脚或跺脚指令。「跳舞」改为「上肢舞蹈」，「伸懒腰」改为「双臂伸展」，「打哈欠」改为「抬手伸展」，「难过」显示为「垂臂摇头」。这些名称描述当前画面能呈现的动作。真正的跺脚需要另行实现和验证腿部动作及平衡控制，不能通过重命名或点击上肢按钮获得。

方向和轮滑按钮会持续移动，松开不会停止；点击「停止动作」或按 X 停下。站立时停止后保持平衡；轮滑时减速并保留轮滑场景；地面动作停止后保持当前姿态。准备过程中点击停止或退出会取消待执行动作，连续点击以最后一次选择为准。切换场景时 MuJoCo 窗口会重新打开，控制面板保持打开。

动作切换会互斥处理全身策略；上肢动作收回后才开始体操或偷看。再次点击正在运行的体操、偷看或休闲动作会重新开始。跌倒后直接点击所需站立动作，会先自动复位再执行；也可以单独点击「站立复位」。关闭控制面板会退出仿真。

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

状态文件保存在 `logs/sim/status.json`。此入口运行已有策略及关节编排；强化学习训练见 `../mjlab_xiaoxiaobai/README.md`。

不需要控制面板时运行 `.\start-sim.ps1 --no-panel`。面板使用 Python 自带的 Tkinter；若 Python 安装未包含 Tcl/Tk，可补装该组件或使用 `--no-panel`。

修改控制逻辑后可在本目录验证：

```powershell
$env:PYTHONPATH = "$PWD\src"
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_sim_actions.py
.\.venv\Scripts\python.exe tests/verify_sim_actions.py
.\.venv\Scripts\python.exe tests/verify_sim_preparation.py
```

第二条验证使用真实 ONNX 策略和 BAM 物理模型，仅替换显示窗口并使用仿真时钟加速，结果保存在 `logs/sim/actions_verification.json`；不代表真实机器人的动作验证。

第三条验证覆盖自动切场景、两种轮滑、撑起/躺下、四种休闲编排及返回站立动作，报告位于 `logs/sim/preparation_verification.json`。可加 `--action propup_down` 单独验证直接准备撑坐姿态后躺下，或加 `--action gymnastics` 验证体操完整流程。这些都是物理仿真验证，不代表真机测试。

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
