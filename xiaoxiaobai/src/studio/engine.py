# SPDX-License-Identifier: GPL-3.0-or-later
"""Validated, bounded block programs. No generated code is evaluated."""
import math
import threading
import time
from copy import deepcopy

SENSORS = {"height", "roll", "pitch", "x", "y", "upright", "time"}
OPERATORS = {"gt", "lt", "eq"}


def number(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value) or not lo <= value <= hi:
        raise ValueError(f"数值必须在 {lo} 到 {hi} 之间")
    return value


def validate(program, catalog):
    if not isinstance(program, dict) or program.get("version") != 1:
        raise ValueError("不支持的程序格式，请使用版本 1")
    available = {a["id"]: a for a in catalog}
    def walk(steps, depth=0):
        if not isinstance(steps, list) or depth > 4 or len(steps) > 200:
            raise ValueError("程序过大：最多 4 层嵌套、每层 200 块")
        count, seconds = 0, 0
        for step in steps:
            if not isinstance(step, dict):
                raise ValueError("积木格式无效")
            op = step.get("op")
            count += 1
            if op == "action":
                action = available.get(step.get("action"))
                if action is None or action["id"] == "quit":
                    raise ValueError("未知动作")
                if action.get("disabled"):
                    raise ValueError(action["label"] + "：" + action["disabled"])
                seconds += number(step.get("seconds"), 0.1, 90)
            elif op == "wait":
                seconds += number(step.get("seconds"), 0, 90)
            elif op == "repeat":
                n = number(step.get("count"), 1, 30)
                if int(n) != n:
                    raise ValueError("重复次数必须为整数")
                c, s = walk(step.get("body"), depth + 1)
                count += c * n
                seconds += s * n
            elif op == "if":
                if step.get("sensor") not in SENSORS or step.get("compare") not in OPERATORS:
                    raise ValueError("不支持的传感器条件")
                number(step.get("value"), -10000, 10000)
                c, s = walk(step.get("body"), depth + 1)
                c2, s2 = walk(step.get("else", []), depth + 1)
                count += max(c, c2)
                seconds += max(s, s2)
            elif op == "read":
                if step.get("sensor") not in SENSORS:
                    raise ValueError("不支持的传感器")
            elif op == "log":
                if not isinstance(step.get("text"), str) or len(step["text"]) > 200:
                    raise ValueError("记录文字最多 200 字")
            elif op == "hardware":
                raise ValueError("当前是本地仿真。此积木依赖实体机器人/AI 服务，尚未接入工坊运行器；请在能力地图查看源接口。")
            else:
                raise ValueError("未知积木类型")
        if count > 500 or seconds > 600:
            raise ValueError("一次程序最多执行 500 块、累计 600 秒")
        return count, seconds
    count, seconds = walk(program.get("steps"))
    if count == 0:
        raise ValueError("请在开始积木下连接至少一个动作")
    return {"blocks": count, "seconds": round(seconds, 2)}


class ProgramRunner:
    def __init__(self, bridge):
        self.bridge = bridge
        self.lock = threading.RLock()
        self.cancel = threading.Event()
        self.thread = None
        self.state = {"status": "idle", "block": None, "logs": [], "job": 0}

    def snapshot(self):
        with self.lock:
            return deepcopy(self.state)

    def log(self, text, kind="info"):
        with self.lock:
            self.state["logs"].append({"text": text, "kind": kind, "time": time.strftime("%H:%M:%S")})
            self.state["logs"] = self.state["logs"][-100:]

    def start(self, program):
        estimate = validate(program, self.bridge.catalog)
        with self.lock:
            if self.thread and self.thread.is_alive():
                raise ValueError("程序正在运行，请先停止")
            if not self.bridge.ready():
                raise ValueError(self.bridge.error or "仿真正在加载，请稍候")
            self.cancel.clear()
            self.state.update(status="running", block=None, logs=[], job=self.state["job"] + 1)
            self.thread = threading.Thread(target=self._run, args=(deepcopy(program),), daemon=True)
            self.thread.start()
        return estimate

    def stop(self):
        with self.lock:
            self.cancel.set()
            self.bridge.request("stop")
            if self.thread and self.thread.is_alive():
                self.state["status"] = "stopping"

    def check(self):
        if self.cancel.is_set():
            raise InterruptedError
        if self.bridge.error:
            raise RuntimeError(self.bridge.error)
        return self.bridge.snapshot()

    def wait(self, seconds):
        start = self.check().get("elapsed", 0)
        deadline = time.monotonic() + max(30, seconds * 5)
        while self.check().get("elapsed", 0) - start < seconds:
            if time.monotonic() > deadline:
                raise RuntimeError("仿真没有推进，程序已停止")
            self.cancel.wait(0.02)

    def action(self, step):
        with self.lock:
            self.check()
            serial = self.bridge.request(step["action"])
        deadline = time.monotonic() + 60
        while True:
            state = self.check()
            if state.get("ack", -1) >= serial and state.get("phase") == "running":
                break
            if time.monotonic() > deadline:
                raise RuntimeError("动作准备超时，请查看仿真状态")
            self.cancel.wait(0.02)
        self.wait(step["seconds"])
        with self.lock:
            self.check()
            self.bridge.request("stop")

    def steps(self, steps):
        for step in steps:
            self.check()
            with self.lock:
                self.state["block"] = step.get("id")
            op = step["op"]
            if op == "action":
                label = next(a["label"] for a in self.bridge.catalog if a["id"] == step["action"])
                self.log(f"执行 {label} · {step['seconds']} 秒")
                self.action(step)
            elif op == "wait":
                self.wait(step["seconds"])
            elif op == "repeat":
                for _ in range(int(step["count"])):
                    self.steps(step["body"])
            elif op == "if":
                value = self.check()["sensors"][step["sensor"]]
                target = step["value"]
                result = {"gt": value > target, "lt": value < target, "eq": abs(value - target) < 1e-6}[step["compare"]]
                self.log(f"条件判断：{step['sensor']} = {value:.3f} → {'成立' if result else '不成立'}")
                self.steps(step["body"] if result else step.get("else", []))
            elif op == "read":
                value = self.check()["sensors"][step["sensor"]]
                self.log(f"{step['sensor']} = {value:.4f}", "sensor")
            elif op == "log":
                self.log(step["text"])

    def _run(self, program):
        status = "done"
        try:
            self.log("程序开始 · 使用真实物理状态与现有控制策略")
            self.steps(program["steps"])
            self.log("程序完成，已发送停止动作指令")
        except InterruptedError:
            status = "stopped"
            self.log("程序已停止")
        except Exception as exc:
            status = "error"
            self.log(str(exc), "error")
        finally:
            with self.lock:
                self.bridge.request("stop")
                self.state.update(status=status, block=None)
