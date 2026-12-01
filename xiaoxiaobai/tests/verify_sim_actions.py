"""Run real ONNX + BAM actions without a viewer; use simulation time to run faster."""
import contextlib
import json
import os
from pathlib import Path
import sys
import threading
from unittest.mock import patch

project = Path(__file__).resolve().parents[1]
os.chdir(project)
sys.path.insert(0, str(project / "src"))
os.environ["XIAOXIAOBAI_RECORD"] = "0"

import mujoco
import mujoco.viewer
import numpy as np
import scheduler as scheduler_module
from scheduler import Scheduler
from sim.actions import SimulationActions, build_moves
from sim.mujoco_controller import MuJoCoController


class HeadlessViewer:
    opt = mujoco.MjvOption()
    def is_running(self): return True
    def sync(self): pass
    def lock(self): return threading.Lock()
    def close(self): pass


runtime = project / "logs" / "sim"
runtime.mkdir(parents=True, exist_ok=True)
stop = runtime / "actions_verification.stop"
scheduler_module.STATUS_PATH = runtime / "actions_verification_status.json"
schedule = {0: "balance", 100: "gesture:dance", 650: "balance", 750: "gymnastics",
            3350: "peek", 4400: "gesture:wave", 4700: "gymnastics", 4800: "stop",
            4900: "forward", 5200: "stop", 5300: "reset", 5500: "balance", 5800: "quit"}
samples, history, checkpoints = [], [], {}


class Sequence(SimulationActions):
    def read(self):
        tick = len(samples)
        samples.append(controller._data.qpos.copy())
        if tick in schedule:
            self.request(schedule[tick])
        state = super().read()
        history.append(sorted(state.active_moves))
        if tick in (100, 500, 3200, 4300, 5400):
            checkpoints[tick] = self.snapshot()
        return state


with (runtime / "actions_verification.log").open("w", encoding="utf-8") as log, contextlib.redirect_stdout(log):
    source = Sequence(str(stop))
    with patch.object(mujoco.viewer, "launch_passive", return_value=HeadlessViewer()):
        controller = MuJoCoController(mjcf_path="src/model/mjcf/scene.xml", stop_flag_path=str(stop),
            reset_source=source, root_z=.181, use_bam=True, delay_act_steps=2,
            delay_vel_ticks=1, delay_gyro_ticks=3, delay_quat_ticks=4)
    moves, unavailable = build_moves(controller)
    assert not unavailable, unavailable
    source.bind(controller, moves, unavailable)
    for move in moves.values():
        if hasattr(move, "clock"):
            move.clock = lambda: controller._data.time
    with patch("time.sleep"):
        scheduler = Scheduler(controller=controller, input_source=source, moves=moves, stop_flag_path=str(stop),
                              motion_clock=lambda: controller._data.time)
        scheduler.run()

poses = np.asarray(samples)
np.save(runtime / "actions_verification_poses.npy", poses)
boundaries = list(schedule)
report = {"ticks": len(samples), "physics_seconds": float(controller._data.time),
          "finite": bool(np.isfinite(poses).all()), "minimum_height_m": float(poses[:, 2].min()),
          "stop_reason": scheduler._stop_reason, "checkpoints": checkpoints,
          "dance_joint_range_rad": float(np.ptp(poses[100:600, 7:], axis=0).max()) if len(poses) > 600 else 0,
          "events": schedule,
          "first_low_tick": next((i for i, pose in enumerate(poses) if pose[2] < .10), None),
          "segment_min_height": {str(start) + ":" + schedule[start]: float(poses[start:end, 2].min())
                                 for start, end in zip(boundaries, boundaries[1:]) if len(poses) > end}}
(runtime / "actions_verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
assert len(samples) >= 5801, report
assert report["finite"] and report["minimum_height_m"] > .10, report
assert report["dance_joint_range_rad"] > .2, report
assert history[3200] == ["walk"], checkpoints
assert history[4300] == ["walk"], checkpoints
assert history[5400] == ["walk"], checkpoints
assert any("gymnastics" in row for row in history[750:3200]), report
assert any("peek" in row for row in history[3350:4300]), report
