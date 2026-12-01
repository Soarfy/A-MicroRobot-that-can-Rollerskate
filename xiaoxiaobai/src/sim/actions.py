# SPDX-License-Identifier: GPL-3.0-or-later
"""Desktop action selection. Only the scheduler thread changes motion state."""

from copy import deepcopy
from pathlib import Path
from queue import Empty, Queue
import threading
import time

from constants import GYMNASTICS_AGENT, PEEK_AGENT
from gestures import GESTURES
from moves.dance import DanceMove
from moves.move import MoveState
from moves.rotate_head import RotateHeadMove
from moves.upper_body import UpperBodyMove
from moves.walk import WalkMove
from sim.mujoco_input import MuJoCoInputSource


def build_moves(controller, policy=None):
    moves = {"head": RotateHeadMove(),
             "walk": WalkMove(controller=controller, agent_path=policy, inference_threads=1)}
    unavailable = {}
    for name, filename in (("gymnastics", GYMNASTICS_AGENT), ("peek", PEEK_AGENT)):
        path = Path("src/agents") / filename
        try:
            moves[name] = DanceMove(str(path), controller=controller, inference_threads=1)
            if controller is not None:
                moves[name].clock = lambda: controller._data.time
        except Exception as exc:
            unavailable[name] = f"模型加载失败：{exc}"
            print(f"Simulation action {name} unavailable: {exc}", flush=True)
    upper = UpperBodyMove(controller=controller)
    upper.peers.append(moves["walk"])
    upper.yield_to.extend(moves[n] for n in ("gymnastics", "peek") if n in moves)
    moves["upper"] = upper  # Last: its gestures overlay the walking policy.
    return moves, unavailable


class SimulationActions(MuJoCoInputSource):
    def __init__(self, stop_flag_path):
        super().__init__({"v": "walk", "h": "head", "u": "upper"}, stop_flag_path)
        self.moves = {}
        self.controller = None
        self._queue = Queue(maxsize=32)
        self._snapshot_lock = threading.Lock()
        self._snapshot = {}
        self._reset_phase = None
        self._pending_action = None
        self._sequence = 0
        self.message = "点击动作按钮开始；跌倒后点击「站立复位」。"
        self.catalog = [
            dict(id=name, label=label, group="基本控制", description=description)
            for name, label, description in (
                ("reset", "站立复位 [R]", "把仿真模型重置到初始站姿，然后开启平衡；不是摔倒后自主起身。"),
                ("balance", "站立保持 [1]", "运行已有行走策略，速度为零，主动维持身体平衡。"),
                ("forward", "前进 ↑", "持续低速前进；点击停止或按 X 停下。"),
                ("backward", "后退 ↓", "持续低速后退；点击停止或按 X 停下。"),
                ("left", "左转 ←", "持续原地左转；点击停止或按 X 停下。"),
                ("right", "右转 →", "持续原地右转；点击停止或按 X 停下。"),
                ("stop", "停止动作 [X]", "取消表演和移动，站立时回到原地平衡。"),
                ("quit", "退出仿真 [Q]", "关闭控制面板和仿真窗口。"),
            )]
        self.catalog += [
            dict(id="gymnastics", label="广播体操 [3]", group="训练动作",
                 description="已有 ONNX 全身动作跟踪策略；做完回到原地平衡，不播放音乐。"),
            dict(id="peek", label="探头偷看 [4]", group="训练动作",
                 description="已有 ONNX 全身动作跟踪策略；做完回到原地平衡。"),
        ]
        # These keyframes command arms/head only. Upstream expressive names can
        # imply leg, torso or facial motion that this desktop scene cannot show.
        gesture_labels = {
            "excited": "激动摆臂", "dance": "上肢舞蹈", "yawn": "抬手伸展",
            "stretch": "双臂伸展", "stretch_shiver": "伸臂抖动", "sad": "垂臂摇头",
        }
        gesture_notes = {
            "excited": "双臂交替前后摆动；原名「激动跺脚」，实际没有抬脚或跺脚指令。",
            "dance": "双臂与头部左右转动的节奏编排，没有腿部舞步。",
            "yawn": "抬手后伸展双臂，模拟打哈欠的手势；没有张嘴动画。",
            "stretch": "抬起、展开双臂，没有腰部伸展。",
            "stretch_shiver": "双臂抬起并小幅抖动，没有全身抖动。",
            "sad": "垂下双臂并缓慢左右转头；当前模型无法显示原动作的低头部分。",
        }
        for name, gesture in GESTURES.items():
            description = gesture_notes.get(name, "已有手臂和头部动作编排。")
            self.catalog.append(dict(
                id=f"gesture:{name}", label=gesture_labels.get(name, gesture.label), group="上肢动作",
                description=description + " 双腿仅维持平衡；不含面部表情和语音。"))
        for name, reason in (
            ("nod", "需要可运动的头部俯仰关节；当前模型尚未确认支持，不能演示点头。"),
            ("bow", "原编排只有手臂和低头，没有躯干弯腰，不能演示完整鞠躬。"),
        ):
            entry = next(a for a in self.catalog if a["id"] == f"gesture:{name}")
            entry.update(group="使用条件", description=reason, disabled=reason)
        for name, label, reason in (
            ("getup", "摔倒后自主起身", "仓库有训练任务，当前没有配套的可部署起身模型。"),
            ("rollover", "自主翻身", "仓库有训练任务，当前没有配套的可部署翻身模型。"),
            ("stomp", "真正的跺脚", "当前上肢编排不控制腿，也没有接入跺脚控制器或训练策略；「激动摆臂」不会跺脚。"),
            ("trained_dance", "全身舞蹈训练策略", "当前没有舞蹈 ONNX 模型和配套参考文件；「上肢舞蹈」只有手臂和转头动作。"),
            ("skate", "滑板 / 轮滑", "已有模型，但当前是普通双足场景，需要带滑轮的专用仿真场景。"),
            ("ground", "撑起 / 躺坐休闲", "已有部分动作模型，需仰躺、坐姿或凳子场景，当前站立面板尚未接入。"),
        ):
            self.catalog.append(dict(id=name, label=label, group="使用条件", description=reason, disabled=reason))

    def bind(self, controller, moves, unavailable):
        self.controller, self.moves = controller, moves
        head_pitch_available = "head_pitch" in getattr(controller, "_name_to_qpos_idx", {})
        for action in self.catalog:
            if action["id"] == "gesture:nod":
                if head_pitch_available:
                    action.pop("disabled", None)
                    action.update(group="上肢动作", description="通过头部俯仰关节上下点头；双腿维持平衡。")
                else:
                    reason = "当前仿真模型没有头部俯仰关节，无法演示上下点头。"
                    action.update(group="使用条件", description=reason, disabled=reason)
            if action["id"] in unavailable:
                action["disabled"] = unavailable[action["id"]]

    def request(self, action):
        entry = next((a for a in self.catalog if a["id"] == action), None)
        if entry is None or entry.get("disabled"):
            raise ValueError(entry.get("disabled") if entry else f"Unknown action: {action}")
        # The newest click replaces queued intent; no delayed choreography after rapid clicks.
        while True:
            try:
                self._queue.get_nowait()
            except Empty:
                break
        self._queue.put_nowait(action)

    def key_callback(self, keycode):
        keys = {ord("1"): "balance", ord("2"): "gesture:dance", ord("3"): "gymnastics",
                ord("4"): "peek", ord("5"): "gesture:wave", ord("6"): "gesture:heart",
                ord("7"): "gesture:clap", ord("R"): "reset", ord("X"): "stop",
                ord("Q"): "quit", ord("V"): "balance", ord("U"): "gesture:dance",
                ord("H"): "gesture:wave", 265: "forward", 264: "backward",
                263: "left", 262: "right"}
        if keycode in keys:
            try:
                self.request(keys[keycode])
            except ValueError as exc:
                print(exc, flush=True)
        else:
            super().key_callback(keycode)

    def start(self):
        print("Simulation controls: 1 balance, 2 dance, 3 gymnastics, 4 peek, "
              "5 wave, 6 heart, 7 clap; arrows move, X stop, R reset, Q quit.", flush=True)

    def _upright(self):
        if self.controller is None:
            return True
        q = self.controller._data.qpos
        return bool(q[2] > 0.10 and 1 - 2 * (q[4] ** 2 + q[5] ** 2) > 0.5)

    def _select(self, action):
        self._state.velocity = {"vx": 0.0, "vy": 0.0, "vtheta": 0.0}
        self._state.upper = None
        if action == "quit":
            self._stop_flag_path.write_text("stop\n", encoding="ascii")
            return
        if action == "reset":
            self._pending_action = None
            self._state.active_moves = set()
            self._reset_phase = "stopping"
            self.message = "正在停止动作并复位到站姿……"
            return
        if self._reset_phase:
            self.message = "复位进行中，请稍后再选动作。"
            return
        if not self._upright():
            self._state.active_moves = set()
            self.message = "机器人未站稳，请先点击「站立复位」。"
            return
        if action in ("gymnastics", "peek"):
            # Let the upper body finish its fade / KP restoration before a full-body
            # policy starts. Clicking a running routine again restarts it from frame 1.
            if self.moves["upper"].state != MoveState.INACTIVE:
                self._state.active_moves = {"walk"}
                self._pending_action = action
                self.message = "正在收回上肢动作，随后开始表演……"
                return
            if self.moves[action].state != MoveState.INACTIVE:
                self._state.active_moves = set()
                self._pending_action = action
                self.message = "正在重新开始动作……"
                return
            self._state.active_moves = {action}
        else:
            self._state.active_moves = {"walk"}
            if action.startswith("gesture:"):
                self._sequence += 1
                self._state.active_moves.add("upper")
                self._state.upper = {"seq": self._sequence, "gesture": action.split(":", 1)[1],
                                     "gesture_ts": time.time(), "size": 0.7, "auto": False}
            directions = {"forward": ("vx", 0.3), "backward": ("vx", -0.2),
                          "left": ("vtheta", 0.3), "right": ("vtheta", -0.3)}
            if action in directions:
                axis, value = directions[action]
                self._state.velocity[axis] = value
        self.message = next(a["label"] for a in self.catalog if a["id"] == action)

    def read(self):
        # Called by Scheduler: GUI and GLFW callbacks only enqueue commands.
        with self._lock:
            try:
                action = self._queue.get_nowait()
            except Empty:
                action = None
            if action:
                self._pending_action = None
                self._select(action)
            elif self._pending_action:
                pending = self._pending_action
                if (self.moves["upper"].state == MoveState.INACTIVE
                        and self.moves[pending].state == MoveState.INACTIVE):
                    self._pending_action = None
                    self._select(pending)
            elif not self._reset_phase:
                for name in ("gymnastics", "peek"):
                    move = self.moves.get(name)
                    if name in self._state.active_moves and move and move.state == MoveState.ACTIVE and move.done:
                        fallen = move.fallen
                        self._select("stop" if fallen else "balance")
                        self.message = "动作中跌倒，请点击「站立复位」。" if fallen else "动作完成，已回到原地平衡。"
            if self._reset_phase == "stopping" and all(m.state == MoveState.INACTIVE for m in self.moves.values()):
                self._reset_requested.set()
                self._reset_phase = "resetting"
            elif self._reset_phase == "resetting" and not self._reset_requested.is_set():
                self._reset_phase = None
                self._select("balance")
                self.message = "站立复位完成，已开启原地平衡。"
            snapshot = {"message": self.message, "upright": self._upright(),
                        "active": [n for n, m in self.moves.items() if m.state == MoveState.ACTIVE],
                        "velocity": dict(self._state.velocity),
                        "details": {n: m.status() for n, m in self.moves.items()
                                    if m.state == MoveState.ACTIVE and callable(getattr(m, "status", None))}}
        with self._snapshot_lock:
            self._snapshot = snapshot
        return super().read()

    def snapshot(self):
        with self._snapshot_lock:
            return deepcopy(self._snapshot)
