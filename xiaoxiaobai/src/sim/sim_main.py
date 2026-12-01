# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2026 AI-FanGe

"""Local simulation entry point — never deployed to the robot.

Usage:
    uv run --group sim src/sim/sim_main.py --hz 50
    make sim 
"""

import argparse
from pathlib import Path

import scheduler as scheduler_module
from sim.actions import SimulationActions
from sim.control_panel import ControlPanel
from sim.runtime import SimulationRuntime

def main() -> None:
    parser = argparse.ArgumentParser(description="Run xiaoxiaobai scheduler in MuJoCo simulation.")
    parser.add_argument("--hz", type=float, default=50.0, metavar="FREQ", help="Scheduler frequency in Hz (default: 50)")
    parser.add_argument("--policy", type=str, default=None, help="ONNX policy path (default: src/agents/walk_low_battery_1.onnx)")
    parser.add_argument("--walk", action="store_true", help="Enable the walk policy on startup; use arrow keys to move")
    parser.add_argument("--no-panel", action="store_true", help="Use keyboard controls without the desktop action panel")
    parser.add_argument("--actuator", choices=("bam", "xml"), default="bam", help="bam: the servo BAM motor model as in training; xml: the XML position actuators")
    parser.add_argument("--delay-act", type=int, default=2, metavar="STEPS", help="Actuation delay in simulator steps (1 step = 0.005 s)")
    parser.add_argument("--delay-pos", type=int, default=0, metavar="TICKS", help="Motor position read delay in scheduler ticks (1 tick = 20 ms at 50 Hz)")
    parser.add_argument("--delay-vel", type=int, default=1, metavar="TICKS", help="Motor velocity read delay in ticks")
    parser.add_argument("--delay-gyro", type=int, default=3, metavar="TICKS", help="Gyro read delay in ticks")
    parser.add_argument("--delay-quat", type=int, default=4, metavar="TICKS", help="Quaternion (projected gravity) read delay in ticks")
    parser.add_argument("--trunk-com-offset", type=float, nargs=3, default=[0.0, 0.0, 0.0], metavar=("X", "Y", "Z"), help="CoM offset on trunk body in meters (body frame)")
    args = parser.parse_args()

    runtime_dir = Path(__file__).resolve().parents[2] / "logs" / "sim"
    runtime_dir.mkdir(parents=True, exist_ok=True)
    stop_flag = str(runtime_dir / "scheduler.stop")
    scheduler_module.STATUS_PATH = runtime_dir / "status.json"
    input_source = SimulationActions(stop_flag_path=stop_flag)
    runtime = SimulationRuntime(input_source, frequency_hz=args.hz, policy=args.policy, options=dict(
        delay_act_steps=args.delay_act,
        delay_pos_ticks=args.delay_pos,
        delay_vel_ticks=args.delay_vel,
        delay_gyro_ticks=args.delay_gyro,
        delay_quat_ticks=args.delay_quat,
        trunk_com_offset=tuple(args.trunk_com_offset),
        use_bam=args.actuator == "bam",
    ))
    panel = None if args.no_panel else ControlPanel(input_source)
    if panel:
        panel.run(runtime.run)
    else:
        runtime.run()


if __name__ == "__main__":
    main()
