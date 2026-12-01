# SPDX-License-Identifier: GPL-3.0-or-later
"""Local Tk panel; callbacks enqueue actions and never manipulate physics."""

import threading


class ControlPanel:
    def __init__(self, actions):
        self.actions = actions
        self._closed = threading.Event()
        self._error = None
        self._worker_error = None

    def run(self, run_scheduler):
        # Tk must be created AND destroyed on the main thread. Physics owns a worker;
        # the GUI only enqueues requests and reads immutable snapshots.
        def work():
            try:
                run_scheduler()
            except BaseException as exc:
                self._worker_error = exc
            finally:
                self._closed.set()
        worker = threading.Thread(target=work, name="sim-physics", daemon=True)
        worker.start()
        try:
            self._run()
        finally:
            if worker.is_alive():
                self.actions.request("quit")
            worker.join(timeout=5)
        if worker.is_alive():
            raise RuntimeError("仿真控制线程未能正常退出。")
        if self._error:
            raise RuntimeError(f"控制面板启动失败：{self._error}；可使用 --no-panel。")
        if self._worker_error:
            raise self._worker_error

    def _run(self):
        root = None
        try:
            import tkinter as tk
            from tkinter import ttk
            root = tk.Tk()
            root.title("小小白 · 仿真动作控制")
            root.geometry("700x850")
            root.minsize(680, 680)
            root.configure(bg="#edf2f8")
            style = ttk.Style(root)
            style.theme_use("clam")
            style.configure("TNotebook.Tab", font=("Microsoft YaHei UI", 11), padding=(12, 8))
            style.configure("Action.TButton", font=("Microsoft YaHei UI", 11), padding=(8, 10))
            tk.Label(root, text="小小白动作实验室", font=("Microsoft YaHei UI", 23, "bold"),
                     fg="#192e50", bg="#edf2f8").pack(anchor="w", padx=22, pady=(18, 4))
            tk.Label(root, text="一键准备场景与姿态，再执行动作；准备姿态使用仿真复位", font=("Microsoft YaHei UI", 11),
                     fg="#506784", bg="#edf2f8").pack(anchor="w", padx=22, pady=(0, 14))
            message = tk.StringVar(value="正在连接仿真……")
            detail = tk.StringVar(value="方向按钮会持续移动，点击「停止动作」停下。")
            status = tk.StringVar()
            selection_error = ""
            tk.Label(root, textvariable=message, anchor="w", wraplength=550,
                     font=("Microsoft YaHei UI", 12, "bold"), bg="#dce9fc", fg="#183a6b",
                     padx=14, pady=12).pack(fill="x", padx=20)
            bar = ttk.Frame(root)
            bar.pack(fill="x", padx=20, pady=12)

            def choose(action):
                nonlocal selection_error
                try:
                    self.actions.request(action["id"])
                    selection_error = ""
                    detail.set(action["description"])
                except ValueError as exc:
                    selection_error = f"「{action['label']}」暂不能执行：{exc}"
                    detail.set(str(exc))

            for i, name in enumerate(("reset", "stop", "quit")):
                action = next(a for a in self.actions.catalog if a["id"] == name)
                ttk.Button(bar, text=action["label"], style="Action.TButton",
                           command=lambda a=action: choose(a)).grid(row=0, column=i, sticky="ew", padx=3)
                bar.columnconfigure(i, weight=1)
            tabs = ttk.Notebook(root)
            tabs.pack(fill="both", expand=True, padx=20)
            for group in ("基本控制", "训练动作", "轮滑动作", "地面动作", "上肢动作", "使用条件"):
                frame = ttk.Frame(tabs, padding=10)
                tabs.add(frame, text=group)
                if group == "上肢动作":
                    nod = next(a for a in self.actions.catalog if a["id"] == "gesture:nod")
                    head_note = "当前模型只能左右转头，不能上下点头；" if nod.get("disabled") else ""
                    ttk.Label(frame, text="这些动作只编排手臂和头部，双腿仅维持平衡，不会跺脚或跳跃。\n"
                              + head_note + "表情和语音不在此演示。",
                              wraplength=475, font=("Microsoft YaHei UI", 10),
                              justify="left").pack(fill="x", pady=(0, 10))
                elif group in ("地面动作", "轮滑动作"):
                    ttk.Label(frame, text="点击后自动准备所需场景和初始姿态，再开始真实物理控制。\n"
                              "切换场景时仿真画面会重新打开；停止键可取消待执行动作。",
                              wraplength=580, font=("Microsoft YaHei UI", 10),
                              justify="left").pack(fill="x", pady=(0, 10))
                canvas = tk.Canvas(frame, highlightthickness=0, bg="#f3f5f8")
                scroll = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
                canvas.configure(yscrollcommand=scroll.set)
                scroll.pack(side="right", fill="y")
                canvas.pack(side="left", fill="both", expand=True)
                content = ttk.Frame(canvas)
                item = canvas.create_window((0, 0), window=content, anchor="nw")
                content.bind("<Configure>", lambda event, c=canvas: c.configure(scrollregion=c.bbox("all")))
                canvas.bind("<Configure>", lambda event, c=canvas, item=item: c.itemconfigure(item, width=event.width))
                rows = [a for a in self.actions.catalog if a["group"] == group and a["id"] not in ("reset", "stop", "quit")]
                for index, action in enumerate(rows):
                    if group in ("使用条件", "训练动作", "轮滑动作", "地面动作"):
                        button = ttk.Button(content, text=action["label"], style="Action.TButton",
                                            command=lambda a=action: choose(a))
                        button.pack(fill="x", pady=(6, 2))
                        ttk.Label(content, text=action.get("disabled", action["description"]),
                                  wraplength=475, font=("Microsoft YaHei UI", 10)).pack(fill="x", pady=(0, 10))
                    else:
                        button = ttk.Button(content, text=action["label"], style="Action.TButton",
                                            command=lambda a=action: choose(a))
                        button.grid(row=index // 3, column=index % 3, sticky="ew", padx=3, pady=5)
                    # Unsupported entries remain clickable so the reason is visible on selection.
                if group not in ("使用条件", "训练动作", "轮滑动作", "地面动作"):
                    for col in range(3):
                        content.columnconfigure(col, weight=1, uniform="buttons")
            tk.Label(root, textvariable=status, font=("Microsoft YaHei UI", 10), anchor="w",
                     bg="#edf2f8", fg="#26476d").pack(fill="x", padx=22, pady=(12, 4))
            tk.Label(root, textvariable=detail, font=("Microsoft YaHei UI", 10), wraplength=550,
                     justify="left", anchor="w", bg="#edf2f8", fg="#506784").pack(fill="x", padx=22, pady=(0, 16))
            root.protocol("WM_DELETE_WINDOW", lambda: self.actions.request("quit"))
            keycodes = {"Up": 265, "Down": 264, "Left": 263, "Right": 262}
            def key(event):
                code = keycodes.get(event.keysym)
                if code is None and len(event.char) == 1:
                    code = ord(event.char.upper())
                if code is not None:
                    self.actions.key_callback(code)
            root.bind("<KeyPress>", key)
            def refresh():
                if self._closed.is_set():
                    root.destroy()
                    return
                snap = self.actions.snapshot()
                message.set(selection_error or snap.get("message", "正在连接仿真……"))
                labels = {"walk": "行走平衡", "upper": "上肢动作", "gymnastics": "广播体操", "peek": "偷看",
                          "skate": "轮滑", "propup": "撑起 / 躺下", "hold": "保持姿态",
                          "chill_lie": "躺地休闲", "chill_sit": "坐地休闲", "chill_chair": "坐凳晃腿",
                          "wake_stretch": "仰躺起床伸展"}
                active = " / ".join(labels.get(n, n) for n in snap.get("active", [])) or "动作已停止"
                extra = ""
                for name, data in snap.get("details", {}).items():
                    if "duration_s" in data:
                        extra = f"  {data['t_s']:.1f} / {data['duration_s']:.1f} 秒"
                    elif data.get("gesture"):
                        gesture_id = f"gesture:{data['gesture']}"
                        label = next((a["label"] for a in self.actions.catalog if a["id"] == gesture_id), data["gesture"])
                        extra = f"  {label}"
                    elif "t_s" in data:
                        extra = f"  {data['t_s']:.1f} 秒"
                status.set(f"运行状态：{active}{extra}")
                root.after(150, refresh)
            refresh()
            root.mainloop()
        except Exception as exc:
            self._error = exc
        finally:
            if root is not None:
                try:
                    root.destroy()
                except Exception:
                    pass
