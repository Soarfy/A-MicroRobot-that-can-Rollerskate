# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare physical scenes and initial poses before a desktop action starts."""
from dataclasses import dataclass
from pathlib import Path

import mujoco
import numpy as np

from constants import NEUTRAL_POSE, PROPUP_HOLD_S
from sim.scene_geometry import (
    GETUP_JOINT_RANGES_DEG, GETUP_TOTAL_MASS, SKATE_LIFT,
    _add_ground_hulls, _add_skate, chair_scene,
)

PROJECT = Path(__file__).resolve().parents[2]
GROUND_ACTIONS = frozenset(("propup", "propup_down", "chill_lie", "chill_sit", "chill_chair", "wake_stretch"))
SKATE_ACTIONS = frozenset(("skate_glide", "skate_stroke"))


def scene_for(action):
    if action in SKATE_ACTIONS:
        return "skate"
    if action == "propup_down":
        return "propup"
    return action if action in GROUND_ACTIONS else "standing"


@dataclass
class SceneSetup:
    spec: mujoco.MjSpec
    pose: dict
    position: tuple = (0.0, 0.0, 0.181)
    quaternion: tuple = (1.0, 0.0, 0.0, 0.0)


def prepare_scene(action):
    kind = scene_for(action)
    spec = mujoco.MjSpec.from_file(str(PROJECT / "src/model/mjcf/scene.xml"))
    setup = SceneSetup(spec, dict(NEUTRAL_POSE))
    if kind == "standing":
        return setup
    scale = GETUP_TOTAL_MASS / spec.compile().body_subtreemass[1]
    for body in spec.bodies[1:]:
        body.mass *= scale
        body.inertia = body.inertia * scale
        body.fullinertia = body.fullinertia * scale
    if kind == "skate":
        for side in ("right", "left"):
            _add_skate(spec, side)
        for geom in spec.geoms:
            if not geom.name.endswith("_collision"):
                continue
            geom.condim = 1
            if "_wheel_" in geom.name:
                geom.condim, geom.priority = 6, 1
                geom.friction = (0.8, 1e-4, 1e-4)
            elif "_skate_" in geom.name or geom.name in ("left_foot_collision", "right_foot_collision"):
                geom.condim, geom.priority = 3, 1
                geom.friction = (0.5 if "_skate_" in geom.name else 1.0, 0.005, 0.0001)
        setup.position = (0.0, 0.0, 0.181 + SKATE_LIFT)
        return setup
    for joint in spec.joints:
        if joint.name in GETUP_JOINT_RANGES_DEG:
            joint.range = np.deg2rad(GETUP_JOINT_RANGES_DEG[joint.name])
    _add_ground_hulls(spec)
    for geom in spec.geoms:
        if not geom.name.endswith("_collision"):
            continue
        hull = geom.name.endswith("_ground_collision")
        sole = geom.name in ("left_foot_collision", "right_foot_collision")
        geom.contype = 1 if hull else 3 if sole else 2
        geom.conaffinity = 0 if hull else 2
        geom.condim, geom.priority = 3, int(hull or sole)
        geom.friction = (1.0 if sole else 0.6, 0.005, 0.0001)
    agents = PROJECT / "src/agents"
    if kind == "propup":
        with np.load(agents / "propup_ref.npz") as ref:
            frame = round(PROPUP_HOLD_S * float(ref["fps"])) if action == "propup_down" else 0
            setup.pose.update(zip(map(str, ref["joint_names"]), ref["joint_pos"][frame]))
            setup.quaternion = tuple(ref["anchor_quat"][frame])
            if "head_pos" in ref:
                setup.pose["head"] = float(ref["head_pos"][frame])
    else:
        with np.load(agents / f"{kind}.npz") as clip:
            names = list(map(str, clip["joint_names"]))
            setup.pose.update(zip(names, clip["joint_pos"][0]))
            setup.pose["head_pitch"] = float(clip["head_pitch"][0])
            if kind == "chill_chair":
                position, quat, boxes = chair_scene(spec.compile(), names, clip["joint_pos"])
                setup.position, setup.quaternion = tuple(position), tuple(quat)
                for i, box in enumerate(boxes):
                    spec.worldbody.add_geom(name=f"chair_{i}", type=mujoco.mjtGeom.mjGEOM_BOX,
                        pos=box[:3], size=box[3:6], rgba=box[6:10], quat=box[10:14],
                        contype=1, conaffinity=1, friction=(0.8, 0.005, 0.0001))
                return setup
        frame = 220 if kind == "chill_sit" else 0
    # The original training reference retains the root positions omitted by deployment clips.
    raw_path = PROJECT.parent / "mjlab_xiaoxiaobai/data/motions/xiaoxiaobai/propup_fast_50hz.npz"
    with np.load(raw_path) as raw:
        setup.position = tuple(raw["body_pos_w"][frame, 0])
        setup.quaternion = tuple(raw["body_quat_w"][frame, 0])
    return setup
