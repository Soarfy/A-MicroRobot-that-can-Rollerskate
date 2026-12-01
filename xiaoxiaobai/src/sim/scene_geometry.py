# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2026 AI-FanGe
"""CPU-only geometry from the training robot and chill_motion.py.

Copied from mjlab_xiaoxiaobai/robot/xiaoxiaobai_constants.py and scripts/chill_motion.py
so desktop scene preparation does not import the GPU training stack.
"""
import re
import mujoco
import numpy as np

GETUP_JOINT_RANGES_DEG: dict[str, tuple[float, float]] = {
    "left_ankle_pitch": (-59.4, 37.6),
    "right_ankle_pitch": (-37.6, 59.4),
    "left_shoulder_pitch": (-159.3, 135.4),
    "right_shoulder_pitch": (-135.4, 159.3),
    "left_shoulder_roll": (-137.4, 2.5),
    "right_shoulder_roll": (-2.5, 137.4),
}

def _fibonacci_directions(n: int) -> np.ndarray:
    i = np.arange(n)
    y = 1 - 2 * (i + 0.5) / n
    radius = np.sqrt(np.maximum(0.0, 1 - y * y))
    phi = np.pi * (1 + 5**0.5) * i
    return np.stack([radius * np.cos(phi), y, radius * np.sin(phi)], axis=1)

def _support_hull(points: np.ndarray, directions: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Convex hull of the support points of ``points`` in ``directions``.

    The hull uses only points of the mesh, so it never adds volume outside the part.
    96 directions leaves the real surface a couple of millimetres outside."""
    from scipy.spatial import ConvexHull

    # Only three coordinates: avoid spawning many BLAS threads during a button click.
    support = points[np.einsum("ij,kj->ik", points, directions, optimize=False).argmax(axis=0)]
    support = np.unique(np.round(support, 5), axis=0)
    hull = ConvexHull(support)
    remap = {int(old): new for new, old in enumerate(hull.vertices)}
    faces = np.array([[remap[int(i)] for i in simplex] for simplex in hull.simplices], dtype=np.int32)
    return support[hull.vertices], faces

def _quat_rotate(quat: np.ndarray, vec: np.ndarray) -> np.ndarray:
    quat = np.asarray(quat, dtype=float)
    vec = np.atleast_2d(np.asarray(vec, dtype=float))
    w, xyz = quat[0], quat[1:]
    turned = 2 * np.cross(xyz, vec)
    return np.squeeze(vec + w * turned + np.cross(xyz, turned))

_FOOT_SOLE = r"^(left|right)_foot_collision$"

def _add_ground_hulls(spec: mujoco.MjSpec) -> None:
    """Add ``<body>_ground_collision``: the convex hull of all visual meshes (shell and motors)
    of each body that has a collision box.

    Against a flat floor a body only ever touches its convex hull, so the hull is the exact
    ground shape. It must not touch the other links: the hull fills concave pockets (the trunk
    hull swallows the hips by ~47 mm at the ready pose), so self-contact stays on the boxes.
    GETUP_COLLISION sets the contact bits that keep the two apart."""
    model = spec.compile()
    directions = _fibonacci_directions(96)
    for body in spec.bodies:
        if not any(g.name.endswith("_collision") for g in body.geoms):
            continue
        points = []
        for visual in [g for g in body.geoms if g.name.endswith("_visual") and g.meshname]:
            geom_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, visual.name)
            mesh_id = int(model.geom_dataid[geom_id])
            adr, n = int(model.mesh_vertadr[mesh_id]), int(model.mesh_vertnum[mesh_id])
            local = np.asarray(model.mesh_vert[adr : adr + n])
            pos = np.asarray(model.geom_pos[geom_id])
            points.append(pos + _quat_rotate(np.asarray(model.geom_quat[geom_id]), local))
        if not points:
            continue
        points = np.concatenate(points)
        # Feet: keep the hull above the sole box, so standing touches only the walk's sole.
        sole = next((g for g in body.geoms if re.fullmatch(_FOOT_SOLE, g.name)), None)
        if sole is not None:
            points = points[points[:, 2] > sole.pos[2] + sole.size[2]]
        verts, faces = _support_hull(points, directions)
        mesh = spec.add_mesh()
        mesh.name = f"{body.name}_ground_hull"
        mesh.uservert = verts.reshape(-1)
        mesh.userface = faces.reshape(-1)
        geom = body.add_geom()
        geom.name = f"{body.name}_ground_collision"
        geom.type = mujoco.mjtGeom.mjGEOM_MESH
        geom.meshname = mesh.name
        geom.group = 3
    # spec.geom(name) only finds geoms named after creation once the spec is compiled again,
    # and CollisionCfg looks them up by name.
    spec.compile()

GETUP_TOTAL_MASS = 1.133

SKATE_MASS = 0.0226

SKATE_WHEEL_MASS = 0.0025

SKATE_WHEEL_RADIUS = 0.01015

SKATE_WHEEL_HALF_WIDTH = 0.00325

SKATE_WHEEL_Z = -0.02995

SKATE_WHEELS = {"front": (0.02322, 0.02979), "rear": (-0.04673, 0.03123)}

SKATE_DECK_POS = (-0.01195, 0.0, -0.02717)

SKATE_DECK_HALF = (0.0497, 0.03148, 0.00564)

SKATE_SOLE_Z = SKATE_WHEEL_Z - SKATE_WHEEL_RADIUS

SKATE_LIFT = -0.0274875 - SKATE_SOLE_Z

SKATE_WHEEL_ARMATURE = 1e-7

SKATE_BEARING_FRICTION = 2e-5

SKATE_WHEEL_JOINTS = r".*_wheel_.*"

_SKATE_FEET = {"right": "foot", "left": "foot_2"}

_SKATE_RGBA = {"deck": (0.15, 0.15, 0.18, 1.0), "wheel": (0.9, 0.85, 0.2, 1.0)}

def _add_skate(spec: mujoco.MjSpec, side: str) -> None:
    # spec.body(name) goes stale once bodies are added without recompiling.
    foot = next(b for b in spec.bodies if b.name == _SKATE_FEET[side])
    site = next(s for s in spec.sites if s.name == f"{side}_foot")
    # Foot sites on the wheels' contact line, where the sole sat on the bare robot.
    site.pos = [(SKATE_WHEELS["front"][0] + SKATE_WHEELS["rear"][0]) / 2, 0.0, SKATE_SOLE_Z]

    wheel_mass = 4 * SKATE_WHEEL_MASS
    deck_mass = SKATE_MASS - wheel_mass
    half = np.asarray(SKATE_DECK_HALF)
    skate = foot.add_body(name=f"{side}_skate", pos=[0.0, 0.0, 0.0])
    skate.mass = deck_mass
    skate.ipos = list(SKATE_DECK_POS)
    skate.inertia = [deck_mass / 3 * (half[1] ** 2 + half[2] ** 2),
                     deck_mass / 3 * (half[0] ** 2 + half[2] ** 2),
                     deck_mass / 3 * (half[0] ** 2 + half[1] ** 2)]
    skate.explicitinertial = True
    for suffix, group, contype in (("collision", 3, 1), ("visual", 2, 0)):
        skate.add_geom(
            name=f"{side}_skate_{suffix}", type=mujoco.mjtGeom.mjGEOM_BOX, pos=list(SKATE_DECK_POS),
            size=list(half), group=group, contype=contype, conaffinity=contype,
            rgba=list(_SKATE_RGBA["deck"]),
        )

    m, r, h = SKATE_WHEEL_MASS, SKATE_WHEEL_RADIUS, SKATE_WHEEL_HALF_WIDTH
    axle = 0.5 * m * r**2
    across = m * (3 * r**2 + (2 * h) ** 2) / 12
    # Cylinder axis (z) turned onto the lateral axis.
    on_axle = [np.sqrt(0.5), np.sqrt(0.5), 0.0, 0.0]
    for end, (x, y) in SKATE_WHEELS.items():
        for lateral, sign in (("in", -1.0 if side == "left" else 1.0), ("out", 1.0 if side == "left" else -1.0)):
            name = f"{side}_wheel_{end}_{lateral}"
            wheel = skate.add_body(name=name, pos=[x, sign * y, SKATE_WHEEL_Z])
            # add_body(pos=...) also sets ipos to pos, which would hang the mass off the axle.
            wheel.ipos = [0.0, 0.0, 0.0]
            wheel.mass = m
            wheel.inertia = [across, axle, across]
            wheel.explicitinertial = True
            wheel.add_joint(
                name=name, type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0.0, 1.0, 0.0],
                armature=SKATE_WHEEL_ARMATURE, frictionloss=SKATE_BEARING_FRICTION,
            )
            for suffix, group, contype in (("collision", 3, 1), ("visual", 2, 0)):
                wheel.add_geom(
                    name=f"{name}_{suffix}", type=mujoco.mjtGeom.mjGEOM_CYLINDER, quat=on_axle,
                    size=[r, h, 0.0], group=group, contype=contype, conaffinity=contype,
                    rgba=list(_SKATE_RGBA["wheel"]),
                )
            # The inner wheels clear the sole box by 1 mm sideways.
            spec.add_exclude(bodyname1=foot.name, bodyname2=name)

CHAIR_LEAN = 28.0
FEET_CLEAR = 0.02
SEAT_BOARD = 0.02

def chair_scene(model, names, q):
    """Root pose and the chair (a seat board, its base): the hip blocks on the seat, the feet
    FEET_CLEAR over the floor at their lowest, the board's front edge just behind the hanging
    shins over the whole loop. Measured on the shapes that touch the floor in the prop-up task
    (convex hulls of the shells, the foot soles). Prints the clearances."""
    import mujoco
    from scipy.spatial.transform import Rotation


    data = mujoco.MjData(model)
    qadr = [model.jnt_qposadr[model.joint(nm).id] for nm in names]
    quat = np.roll(Rotation.from_euler("y", -CHAIR_LEAN, degrees=True).as_quat(), 1)
    geoms = {model.geom(g).name: g for g in range(model.ngeom)
             if (model.geom(g).name or "").endswith("_ground_collision") or "foot_collision" in (model.geom(g).name or "")}
    grid = np.stack(np.meshgrid(*[np.linspace(-1, 1, 7)] * 3), -1).reshape(-1, 3)

    def points(frame):
        data.qpos[:] = 0
        data.qpos[3:7] = quat
        data.qpos[qadr] = frame
        mujoco.mj_forward(model, data)
        out = {}
        for nm, g in geoms.items():
            if model.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH:
                mid = model.geom_dataid[g]
                local = model.mesh_vert[model.mesh_vertadr[mid]:model.mesh_vertadr[mid] + model.mesh_vertnum[mid]]
            else:
                local = grid * model.geom_size[g]
            out[nm] = data.geom_xpos[g] + local @ data.geom_xmat[g].reshape(3, 3).T
        return out

    frames = [points(frame) for frame in q[:: 5]]
    feet = [nm for nm in geoms if nm.startswith(("ankle_block", "foot"))]
    seat = [nm for nm in geoms if nm.startswith(("hip_block", "femur"))]
    z = FEET_CLEAR - min(p[nm][:, 2].min() for p in frames for nm in feet)
    p0 = points(q[0])
    seat_low = min(p0[nm][:, 2].min() for nm in seat)
    seat_h = z + seat_low - 0.0005
    hip_front = max(p0[nm][:, 0].max() for nm in seat if nm.startswith("hip_block"))
    hands = [nm for nm in geoms if nm.startswith("radius")]
    hand0 = np.concatenate([p0[nm] for nm in hands])
    hand_x = hand0[hand0[:, 2] < hand0[:, 2].min() + 0.003, 0].mean()
    shin = [nm for nm in geoms if nm.startswith(("tibia", "ankle_block", "foot"))]
    edge = 1.0
    com = []
    for k, frame in enumerate(q[:: 5]):
        p = points(frame)
        com.append(data.subtree_com[1][0])
        for nm in shin:  # the points of the shins and feet level with the seat board
            pz = p[nm][:, 2] + z
            # Vertices only: a band wider than the board catches the hull faces across it.
            inside = (pz > seat_h - SEAT_BOARD - 0.02) & (pz < seat_h + 0.02)
            if inside.any():
                edge = min(edge, p[nm][inside, 0].min())
    edge -= 0.004
    print(f"chair: seat {seat_h * 1000:.0f} mm, front edge {edge * 1000:.0f} mm (hip blocks reach "
          f"{hip_front * 1000:.0f}), hands {(hand0[:, 2].min() - seat_low) * 1000:+.1f} mm on the seat at "
          f"x {hand_x * 1000:.0f}, CoM x {min(com) * 1000:.0f}..{max(com) * 1000:.0f} mm")
    back, post = min(-0.12, hand_x - 0.04), -0.07
    wood = [0.55, 0.42, 0.3, 1.0]
    board = [(edge + back) / 2, 0.0, seat_h - SEAT_BOARD / 2, (edge - back) / 2, 0.14, SEAT_BOARD / 2, *wood, 1, 0, 0, 0]
    base = [(post + back) / 2, 0.0, (seat_h - SEAT_BOARD) / 2, (post - back) / 2, 0.12, (seat_h - SEAT_BOARD) / 2,
            *[c * 0.8 for c in wood[:3]], 1.0, 1, 0, 0, 0]
    return np.array([0.0, 0.0, z]), quat, np.array([board, base], dtype=np.float32)
