# 小小白创造工坊

面向四年级及以上学生的浏览器积木编程环境。参考 uCode 的分类积木与舞台布局、Yanshee Pro 教程的循序渐进组织方式，使用小小白自身的控制代码与模型。

![小小白创造工坊界面](studio/preview.png)

## 启动

保留完整仓库目录结构，先按 [README 中的 Windows 仿真环境说明](README.md#windows-桌面仿真)安装依赖。已能运行桌面仿真的环境无需安装 Node.js、npm 或额外 Python 包。

在仓库根目录双击 `start-xiaoxiaobai-studio.cmd`，或在 `xiaoxiaobai` 目录运行：

```powershell
.venv\Scripts\python.exe studio_main.py --open
```

默认地址 `http://127.0.0.1:8766`。可用 `--port 8767` 指定其他端口。服务只监听本机；关闭启动窗口结束服务。网页的「停止」会取消程序并停止动作，仿真仍继续维持平衡或保持当前姿态。

Linux / macOS 可使用已安装相同仿真依赖的 Python：`python studio_main.py --open`。

## 能做什么

| 分类 | 当前实现 |
| --- | --- |
| 事件 | 单一「当点击运行」入口，按连接顺序执行 |
| 运动 | 站立平衡、前进、后退、左右转、停止与仿真复位 |
| 动作 | 从 `SimulationActions.catalog` 获取全部上肢手势、全身策略、轮滑与地面动作，包含未满足条件的动作及原因 |
| 控制 | 等待、有限次数重复、带否则分支的传感器条件判断 |
| 感知 | 真实物理状态的身体高度、位置、俯仰/横滚角、站立判定、累计仿真时间；文字和读数记录 |
| 声光、AI、硬件 | 有明确「待接入」标识的抽象积木；整个程序运行前拒绝执行并解释条件 |
| 能力地图 | 可用动作与限制，以及从仓库 API 路由静态提取的完整接口清单 |
| 项目 | 本机自动保存、JSON 导入/导出、切换示例前备份、撤销、Python 下载 |
| 学习 | 四个可编辑示例、操作指南、传感器单位和物理准备说明 |

声光、相机、音乐、语音、AI 对话、记忆、知识库、提醒、示教、牵手等在仓库中有相关实现，但本工坊运行器尚未连接这些实体硬件/服务。能力地图展示源接口，不表示已经能在工坊运行。没有实体烧录、云端训练、用户账号或在线 AI 生成积木功能。

「激动摆臂」不含跺脚，「上肢舞蹈」不含腿部舞步。缺少部署模型的起身、翻身等动作会被预检查拒绝；新增训练产物不会未经接入验证自动标成可用。

## 执行语义

- 动作持续时间使用**仿真时间**。自动准备好场景/姿态并确认动作后才计时。达到时长后发送停止动作指令；如需完整表演，请给足时长（例如广播体操约 46 秒）。
- 轮滑自动建立轮滑物理场景；坐凳自动放置凳子并准备坐姿；地面动作准备对应初始姿态。这是**仿真复位**，不是学习得到的自主起身/坐下。
- 条件判断读取当前物理状态，高度/位置为米，角度为度；站稳用 `1/0` 表示。侧栏高度转为厘米方便阅读。站稳判定只是当前控制器的简单姿态阈值，不是完整跌倒识别模型。
- 全部积木先校验，存在不支持的动作时不会先执行前半段。最多 4 层嵌套、500 次积木执行、600 仿真秒；单个动作最多 90 秒、重复最多 30 次。
- 一次只运行一个程序。停止取消剩余步骤，包括场景准备期间的后续动作。浏览器关闭不会立即停止已提交程序，已提交程序仍受上述有限时长约束；需要提前结束时请点停止。
- 模型按真实动力学与已有策略执行，可能跌倒。页面不会用动画或自动修正掩盖控制结果。机器人屏幕上的固定脸部图案是模型外观，不是表情服务输出。
- Python 导出使用标准库 HTTP 客户端提交同一份结构化程序，需要本地工坊服务运行。它不是独立的机器人固件，也不会直接执行任意服务端 Python。

## 代码结构

```text
studio_main.py             本地 HTTP 服务、静态文件和源 API 清单
src/studio/engine.py       程序校验、串行解释执行、停止与运行记录
src/studio/bridge.py       物理线程采样、动作确认、内存状态
studio/app.js             Blockly、示例、项目保存、Python 导出
studio/stage.js           CAD 模型 + 实际 qpos + 物理场景道具
studio/style.css           响应式页面
studio/vendor/            固定版本 Blockly 13.5.0，含许可证
```

控制链：`Blockly → JSON 程序 → ProgramRunner → SimulationActions → Scheduler → 原有策略/关节编排 → BAM + MuJoCo → 实时状态 → Three.js`。

原桌面入口保持默认有窗口行为。`MuJoCoController(headless=True)` 只替换显示接口，不替换物理引擎或控制策略。`SimulationRuntime` 可传入调度器工厂；工坊通过内存发布状态，避免 Windows 高频状态文件替换阻塞物理线程。仿真使用与桌面入口一致的默认延迟参数。

本地服务不求值用户代码，不转发任意硬件请求，不读取密钥。POST 要求 JSON、限制请求大小并校验 Host / Origin；静态文件根目录受限，不开放源代码目录和日志目录。第三方脚本本地托管，运行时无需 CDN。

## 检查

```powershell
$env:PYTHONPATH = Join-Path $PWD 'src'
.venv\Scripts\python.exe -m unittest discover -s tests -p test_studio.py -v
.venv\Scripts\python.exe -m unittest discover -s tests -p test_sim_actions.py -v
```

验收建议：运行「你好，小小白」；拖入重复积木；运行「平衡小侦探」；运行中停止；切换到坐凳场景；尝试缺模型的起身动作；导出并重新导入 JSON；查看并运行导出的 Python。确认 3D、运行记录和错误提示一致。

可选浏览器集成检查：启动服务后，使用装有 `playwright` 的 Python 执行 `tests/verify_studio_browser.py`，需要本机 Microsoft Edge。该检查会操作仿真、运行示例并将截图和报告写入 `logs/studio/`，请勿与手工操作同时执行。

## 许可与参考

新增项目代码沿用原仓库 GPL-3.0-or-later。Blockly 13.5.0 来自官方 npm `blockly` 包，Apache-2.0，许可证见 `studio/vendor/LICENSE`。Three.js 和 CAD 模型复用仓库已有资源。

- [uCode 编程参考](https://ucode4.ubtrobot.com/)
- [Yanshee Pro 基础课程教程参考](https://yanpro.ubtrobot.com/#/tutorial)

本工坊独立实现，不复制参考站点品牌、代码或课程素材。
