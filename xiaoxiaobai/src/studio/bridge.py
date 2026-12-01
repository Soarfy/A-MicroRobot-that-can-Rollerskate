# SPDX-License-Identifier: GPL-3.0-or-later
"""Physics-thread snapshots for the web UI (never reads live qpos over HTTP)."""
import math
import threading
from copy import deepcopy

from sim.actions import SimulationActions
from sim.runtime import SimulationRuntime
from scheduler import Scheduler


class StudioScheduler(Scheduler):
    def _write_status(self, payload):
        # Browser state is already in memory. Replacing a status file at 5 Hz
        # can block the physics thread on Windows antivirus/filesystem hooks.
        self.input_source.diagnostics = {k: payload.get(k) for k in ("loop_ms", "overruns", "stop_reason")}


class StudioBridge(SimulationActions):
    def __init__(self, directory):
        super().__init__(directory / "stop")
        self.error = None
        self.diagnostics = {}
        self._pose_lock = threading.RLock()
        self._pose = {}
        self._desired = (0, "balance")
        self._ack = 0
        self._selected = None
        self._elapsed = 0.0
        self._last_t = 0.0
        self._session = 0

    def launch(self):
        def run():
            try:
                SimulationRuntime(self, {"headless": True, "delay_act_steps": 2,
                    "delay_vel_ticks": 1, "delay_gyro_ticks": 3, "delay_quat_ticks": 4},
                    scheduler_factory=StudioScheduler).run()
                self.error = "仿真已结束，请重新启动工坊"
            except Exception as exc:
                import traceback
                traceback.print_exc()
                self.error = str(exc)
        threading.Thread(target=run, name="studio-physics", daemon=True).start()

    def ready(self):
        return bool(self._pose) and not self.error

    def request(self, action):
        with self._pose_lock:
            seq = self._desired[0] + 1
            self._desired = (seq, action)
            super().request(action)
            return seq

    def _select(self, action):
        super()._select(action)
        if not (self._reset_phase or self._pending_action or self.scene_request):
            self._selected = action

    def begin_session(self, *args, **kwargs):
        super().begin_session(*args, **kwargs)
        self._last_t = 0.0
        self._session += 1

    def read(self):
        result = super().read()
        c = self.controller
        q = c._data.qpos
        w, x, y, z = map(float, q[3:7])
        roll = math.degrees(math.atan2(2*(w*x+y*z), 1-2*(x*x+y*y)))
        pitch = math.degrees(math.asin(max(-1, min(1, 2*(w*y-z*x)))))
        t = float(c._data.time)
        self._elapsed += max(0, t - self._last_t)
        self._last_t = t
        # Scene props use exact physics geom transforms, including skate wheels.
        props = []
        for i in range(c._model.ngeom):
            import mujoco
            name = mujoco.mj_id2name(c._model, mujoco.mjtObj.mjOBJ_GEOM, i) or ""
            if name.startswith("chair_") or ("_skate_" in name or "_wheel_" in name) and not name.endswith("_collision"):
                props.append({"name": name, "type": int(c._model.geom_type[i]),
                              "size": c._model.geom_size[i].tolist(),
                              "pos": c._data.geom_xpos[i].tolist(),
                              "matrix": c._data.geom_xmat[i].tolist(),
                              "color": c._model.geom_rgba[i].tolist()})
        with self._pose_lock:
            seq, action = self._desired
            settled = not (self._reset_phase or self._pending_action or self.scene_request)
            if settled and (self._selected == action or action == "reset" and self._selected == "balance"):
                self._ack = seq
            self._pose = {"root": q[:7].tolist(),
                "joints": {name: float(q[idx]) for name, idx in c._name_to_qpos_idx.items()},
                "sensors": {"height": float(q[2]), "x": float(q[0]), "y": float(q[1]),
                            "roll": roll, "pitch": pitch, "upright": int(self._upright()), "time": self._elapsed},
                "elapsed": self._elapsed, "ack": self._ack, "session": self._session, "props": props}
        return result

    def snapshot(self):
        state = super().snapshot()
        with self._pose_lock:
            state.update(deepcopy(self._pose))
        state["error"] = self.error
        state["diagnostics"] = dict(self.diagnostics)
        return state
