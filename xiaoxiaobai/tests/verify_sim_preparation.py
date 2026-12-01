"""Exercise one-click scene transitions with real ONNX/BAM physics, without windows."""
import contextlib
import argparse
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
import numpy as np
import scheduler as scheduler_module
from sim.actions import SimulationActions
from sim.runtime import SimulationRuntime


class HeadlessViewer:
    def __init__(self):
        self.opt, self.cam = mujoco.MjvOption(), mujoco.MjvCamera()
    def is_running(self): return True
    def sync(self): pass
    def lock(self): return threading.Lock()
    def close(self): pass


# All entries are selected once; the runtime must handle every prerequisite itself.
plan = [("balance", 2), ("skate_glide", 10), ("skate_stroke", 12),
        ("propup", 7), ("propup_down", 6), ("chill_lie", 12), ("chill_sit", 12),
        ("chill_chair", 42), ("wake_stretch", 12), ("gesture:wave", 5), ("peek", 18)]
parser = argparse.ArgumentParser()
parser.add_argument("--action", choices=[n for n, _ in plan] + ["gymnastics"])
args = parser.parse_args()
if args.action:
    plan = [(args.action, 48 if args.action == "gymnastics" else dict(plan)[args.action])]
suffix = f"_{args.action.replace(':', '_')}" if args.action else ""
runtime_dir = project / "logs/sim"
runtime_dir.mkdir(parents=True, exist_ok=True)
scheduler_module.STATUS_PATH = runtime_dir / "preparation_verification_status.json"
rows = {name: [] for name, _ in plan}
states = {name: [] for name, _ in plan}


class Sequence(SimulationActions):
    stage = 0
    elapsed = 0
    total = 0
    def read(self):
        action, seconds = plan[self.stage]
        if self.elapsed >= round(seconds * 50):
            self.stage += 1
            self.elapsed = 0
            if self.stage == len(plan):
                self.request("quit")
                self.stage -= 1
            else:
                self.request(plan[self.stage][0])
        state = super().read()
        self.total += 1
        assert self.total < 12000, "Preparation failed to finish"
        if self.scene_request or self._reset_phase:
            return state
        name = plan[self.stage][0]
        self.elapsed += 1
        data = self.controller._data
        # Store only common coordinates: skate scenes also contain eight passive wheel joints.
        rows[name].append([*data.qpos[:7], *[data.qpos[self.controller._name_to_qpos_idx[n]]
                          for n in ("right_knee", "left_knee", "right_ankle_pitch", "left_ankle_pitch")]])
        states[name].append(self.snapshot())
        return state


actions = Sequence(str(runtime_dir / "preparation_verification.stop"))
with (runtime_dir / "preparation_verification.log").open("w", encoding="utf-8") as log:
    with contextlib.redirect_stdout(log), patch("mujoco.viewer.launch_passive", side_effect=lambda *a, **k: HeadlessViewer()), patch("time.sleep"):
        SimulationRuntime(actions, options=dict(use_bam=True, delay_act_steps=2,
            delay_vel_ticks=1, delay_gyro_ticks=3, delay_quat_ticks=4)).run(initial_action=plan[0][0])

report = {}
for name, seconds in plan:
    poses = np.asarray(rows[name])
    assert len(poses) >= seconds * 50, (name, len(poses), actions.snapshot())
    details = [d for s in states[name] for d in s.get("details", {}).values()]
    assert not any(d.get("refused") for d in details), (name, details[-1:])
    assert np.isfinite(poses).all(), name
    tilt = np.degrees(np.arccos(np.clip(1 - 2 * (poses[:, 4]**2 + poses[:, 5]**2), -1, 1)))
    report[name] = dict(ticks=len(poses), minimum_height_m=float(poses[:, 2].min()),
        distance_m=float(np.linalg.norm(poses[-1, :2] - poses[0, :2])),
        leg_range_rad=float(np.ptp(poses[:, 7:], axis=0).max()),
        tilt_start_deg=float(tilt[0]), tilt_end_deg=float(tilt[-1]),
        details=states[name][-1].get("details", {}))
    if name in ("balance", "skate_glide", "skate_stroke", "gesture:wave", "peek", "gymnastics"):
        assert poses[:, 2].min() > .10 and tilt.max() < 60, (name, report[name])
    if name in ("skate_glide", "skate_stroke"):
        assert report[name]["distance_m"] > .2, (name, report[name])
    if name == "propup":
        assert tilt[-1] < 45, report[name]
    if name == "propup_down":
        assert tilt[-1] > 65, report[name]
    if name in ("chill_lie", "chill_sit", "chill_chair", "wake_stretch"):
        assert report[name]["leg_range_rad"] > .05, (name, report[name])
        assert abs(tilt[-1] - tilt[0]) < 35, (name, report[name])
report_path = runtime_dir / f"preparation_verification{suffix}.json"
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
