# SPDX-License-Identifier: GPL-3.0-or-later
"""Keep one control panel while replacing physical scenes between actions."""
import mujoco

from scheduler import Scheduler
from sim.actions import build_moves
from sim.mujoco_controller import MuJoCoController
from sim.scenes import prepare_scene


class SimulationRuntime:
    def __init__(self, actions, options=None, frequency_hz=50.0, policy=None, scheduler_factory=Scheduler):
        self.actions = actions
        self.options = {"use_bam": True, **(options or {})}
        self.frequency_hz = frequency_hz
        self.policy = policy
        self.scheduler_factory = scheduler_factory

    def run(self, initial_action="balance"):
        action = initial_action
        while action is not None:
            self.actions.preparing(action)
            controller = None
            notice = None
            try:
                try:
                    setup = prepare_scene(action)
                except Exception as exc:
                    if action == "balance":
                        raise
                    entry = next(a for a in self.actions.catalog if a["id"] == action)
                    entry["disabled"] = f"自动准备失败：{exc}"
                    notice = f"「{entry['label']}」准备失败：{exc}；已返回站立场景。"
                    print(f"Scene preparation failed for {action}: {exc}", flush=True)
                    action, setup = "balance", prepare_scene("balance")
                controller = MuJoCoController(
                    mjcf_path="src/model/mjcf/scene.xml", model_spec=setup.spec,
                    initial_pose=setup.pose, root_z=setup.position[2], root_xy=setup.position[:2],
                    root_quat=setup.quaternion, reset_source=self.actions,
                    key_callback=self.actions.key_callback, stop_flag_path=str(self.actions._stop_flag_path),
                    **self.options)
                # Seed delayed sensor values with the actual initial lying/sitting orientation.
                controller.reset()
                self.actions.set_viewer_opt(controller.viewer_opt)
                with controller._viewer.lock():
                    camera = controller._viewer.cam
                    camera.type = mujoco.mjtCamera.mjCAMERA_TRACKING
                    camera.trackbodyid = mujoco.mj_name2id(controller._model, mujoco.mjtObj.mjOBJ_BODY, "trunk")
                    camera.distance, camera.azimuth, camera.elevation = 0.75, 135.0, -20.0
                moves, unavailable = build_moves(controller, self.policy)
                self.actions.begin_session(action, controller, moves, unavailable, notice=notice)
                scheduler = self.scheduler_factory(frequency_hz=self.frequency_hz, controller=controller,
                    input_source=self.actions, moves=moves, stop_flag_path=str(self.actions._stop_flag_path),
                    motion_clock=lambda: controller._data.time)
                scheduler.run()
                action = self.actions.scene_request if scheduler._stop_reason == "stop_flag" else None
            finally:
                if controller is not None:
                    controller._viewer.close()
