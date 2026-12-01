"""Control routing tests; no GUI, hardware or policy inference required."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from moves.move import MoveState
from sim.actions import SimulationActions


class ActionsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.actions = SimulationActions(str(Path(self.temp.name) / "stop"))
        self.moves = {name: SimpleNamespace(state=MoveState.INACTIVE, done=False, fallen=False)
                      for name in ("walk", "upper", "gymnastics", "peek")}
        self.actions.bind(None, self.moves, {})

    def tearDown(self):
        self.temp.cleanup()

    def select(self, action):
        self.actions.request(action)
        return self.actions.read()

    def test_gesture_and_input_snapshot(self):
        state = self.select("gesture:dance")
        self.assertEqual(state.active_moves, {"walk", "upper"})
        self.assertEqual(state.upper["gesture"], "dance")
        state.upper["gesture"] = "bad"
        self.assertEqual(self.actions.read().upper["gesture"], "dance")
        previous = state.upper["seq"]
        self.assertGreater(self.select("gesture:dance").upper["seq"], previous)

    def test_full_body_handover_waits_for_upper(self):
        self.select("gesture:wave")
        self.moves["upper"].state = MoveState.ACTIVE
        self.assertEqual(self.select("gymnastics").active_moves, {"walk"})
        self.moves["upper"].state = MoveState.INACTIVE
        self.assertEqual(self.actions.read().active_moves, {"gymnastics"})

    def test_repeat_routine_restarts(self):
        self.select("peek")
        self.moves["peek"].state = MoveState.ACTIVE
        self.assertEqual(self.select("peek").active_moves, set())
        self.moves["peek"].state = MoveState.INACTIVE
        self.assertEqual(self.actions.read().active_moves, {"peek"})

    def test_completion_returns_to_balance(self):
        self.select("gymnastics")
        self.moves["gymnastics"].state = MoveState.ACTIVE
        self.moves["gymnastics"].done = True
        self.assertEqual(self.actions.read().active_moves, {"walk"})

    def test_stop_cancels_velocity_and_pending_action(self):
        self.assertGreater(self.select("forward").velocity["vx"], 0)
        stopped = self.select("stop")
        self.assertEqual(stopped.active_moves, {"walk"})
        self.assertTrue(all(v == 0 for v in stopped.velocity.values()))
        self.moves["upper"].state = MoveState.ACTIVE
        self.select("peek")
        self.select("stop")
        self.moves["upper"].state = MoveState.INACTIVE
        self.assertEqual(self.actions.read().active_moves, {"walk"})

    def test_reset_waits_for_stop_and_physics_reset(self):
        self.moves["walk"].state = MoveState.ACTIVE
        self.assertEqual(self.select("reset").active_moves, set())
        self.assertFalse(self.actions.consume_reset())
        self.moves["walk"].state = MoveState.INACTIVE
        self.actions.read()
        self.assertTrue(self.actions.consume_reset())
        self.assertEqual(self.actions.read().active_moves, {"walk"})

    def test_unavailable_and_latest_intent(self):
        with self.assertRaises(ValueError):
            self.actions.request("getup")
        self.actions.request("gymnastics")
        self.actions.request("balance")
        self.assertEqual(self.actions.read().active_moves, {"walk"})

    def test_nod_requires_a_physical_head_pitch_joint(self):
        for joints, available in (({"head": 7}, False), ({"head": 7, "head_pitch": 8}, True), ({}, False)):
            with self.subTest(joints=joints):
                controller = SimpleNamespace(_name_to_qpos_idx=joints,
                    _data=SimpleNamespace(qpos=[0, 0, .18, 1, 0, 0, 0]))
                self.actions.bind(controller, self.moves, {})
                if available:
                    self.assertEqual(self.select("gesture:nod").upper["gesture"], "nod")
                else:
                    with self.assertRaises(ValueError):
                        self.actions.request("gesture:nod")

    def test_fallen_robot_and_quit(self):
        self.actions.controller = SimpleNamespace(_data=SimpleNamespace(qpos=[0, 0, .03, 1, 0, 0, 0]))
        self.assertEqual(self.select("peek").active_moves, set())
        self.select("quit")
        self.assertTrue(self.actions._stop_flag_path.exists())

    def test_one_click_prepares_and_resumes_in_new_scene(self):
        self.actions.auto_prepare = True
        state = self.select("skate_glide")
        self.assertEqual(state.active_moves, {"hold"})
        self.assertEqual(self.actions.scene_request, "skate_glide")
        self.moves["skate"] = SimpleNamespace(state=MoveState.INACTIVE)
        self.actions.begin_session("skate_glide", None, self.moves, {})
        state = self.actions.read()
        self.assertEqual(state.active_moves, {"skate"})
        self.assertGreater(state.velocity["vx"], 0)
        self.select("gesture:wave")
        self.assertEqual(self.actions.scene_request, "gesture:wave")
        self.actions.begin_session("gesture:wave", None, self.moves, {})
        self.assertEqual(self.actions.read().upper["gesture"], "wave")

    def test_stop_and_quit_cancel_action_while_scene_is_preparing(self):
        self.moves["skate"] = SimpleNamespace(state=MoveState.INACTIVE)
        for action in ("stop", "quit"):
            with self.subTest(action=action):
                self.actions.request(action)
                self.actions.begin_session("skate_glide", None, self.moves, {})
                state = self.actions.read()
                self.assertTrue(all(v == 0 for v in state.velocity.values()))
                self.assertIsNone(self.actions.scene_request)
                self.assertTrue(all(v == 0 for v in self.actions.read().velocity.values()))

    def test_fallen_robot_prepares_then_runs_original_gesture(self):
        self.actions.auto_prepare = True
        self.actions.controller = SimpleNamespace(_data=SimpleNamespace(qpos=[0, 0, .03, 1, 0, 0, 0]))
        self.select("gesture:wave")
        self.assertTrue(self.actions.consume_reset())
        self.actions.controller._data.qpos[2] = .18
        state = self.actions.read()
        self.assertEqual(state.upper["gesture"], "wave")
        self.assertEqual(state.active_moves, {"walk", "upper"})

    def test_ground_controls_do_not_force_standing(self):
        self.moves["propup"] = SimpleNamespace(state=MoveState.ACTIVE)
        self.actions.auto_prepare = True
        self.actions.scene = "propup"
        self.actions.controller = SimpleNamespace(_data=SimpleNamespace(qpos=[0, 0, .055, 1, 0, 0, 0]))
        self.assertEqual(self.select("propup_down").active_moves, {"propup", "propup_down"})
        self.assertEqual(self.select("stop").active_moves, {"hold"})
        self.assertIsNone(self.actions.scene_request)


if __name__ == "__main__":
    unittest.main()
