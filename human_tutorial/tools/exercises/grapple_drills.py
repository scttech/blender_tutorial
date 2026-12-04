"""grapple_drills.py - the partner drills, written as keys for grapple.py (read that file first). DRILLS maps a drill's name to its list of keys."""
import math
from mathutils import Vector, Euler

def Rz(yaw): return Euler((0, 0, math.radians(yaw))).to_matrix()
def P3(v): return tuple(float(x) for x in v)

# ---------------------------------------------------------------- the athlete's legs
_HIP0 = Vector(_B["Hips"].head_local)
_FOOT0 = Vector(_B["Foot_IK.L"].head_local) - _HIP0       # the left ankle relative to the hips when standing
_KNEE0 = Vector(_B["Knee_Pole.L"].head_local) - _HIP0

def stand(x, y, yaw=0.0, z=0.97, wide=1.0, fwd=0.0):
    """both feet flat on the floor, the pelvis over them at (x, y, z), the athlete facing yaw degrees from -y (+ to the athlete's left). wide: stance width factor;
    fwd: the whole stance this far ahead of the pelvis (+) or behind it"""
    c = Vector((x, y, 0)); R = Rz(yaw); out = {"hips": (x, y, z), "hips_rot": (0, 0, yaw), "chest_rot": (0, 0, yaw), "head_rot": (0, 0, 0)}
    for s, sg in (("L", 1), ("R", -1)):
        f = Vector((sg * _FOOT0.x * wide, _FOOT0.y - fwd, 0.1 - z)); k = Vector((sg * _KNEE0.x * wide, _KNEE0.y, -0.42 * (z / 0.97)))
        out[f"foot{s}"] = P3(c + R @ f + Vector((0, 0, z))); out[f"foot{s}_rot"] = (0, 0, yaw); out[f"knee{s}"] = P3(c + R @ k + Vector((0, 0, z))); out[f"toes{s}"] = 0.0
    return out

DRILLS = {}

def pingpong(drill, hold=0.0):
    """a drill that goes there and comes back the same way: the keys at half speed, a rest of `hold` (a fraction of one trip) at the far end, then the same keys in reverse.
    The first and last key are the same pose, so the loop closes"""
    fk = full_keys(drill); last = fk[-1][0]; total = 2.0 + hold
    fwd = [(t / last / total, s) for t, s in fk]
    mid = [((1.0 + hold) / total, fk[-1][1])] if hold else []
    back = [(1.0 - t / last / total, s) for t, s in reversed(fk[:-1])]
    return [(round(t, 6), s) for t, s in fwd + mid + back]

def _ok(*xs): return xs

# ---------------------------------------------------------------- Dummy Guard Pass
# the dummy lies on its back with its head toward -y (turned 180 degrees), legs straight up in the air; its rest-frame +x (its left) is the world's -x
_UP = dict(root=(0, -1.05, 0.11), rrot=(0, 0, 180), thighL=(90, 0, 0), thighR=(90, 0, 0), shinL=(0, 0, 0), shinR=(0, 0, 0))
def _crouch(x, y, z=0.66, **kw):
    a = stand(x, y, z=z, wide=1.7); a.update(chest_rot=(None, 0, 0), head_rot=(-30, 0, 0), fistL=0.6, fistR=0.6, handL_rot=(0, 0, -90), handR_rot=(0, 0, 90)); a.update(kw); return a
_SHIN = lambda s, d=-0.25: ("near", "Dm_Shin" + s, d)
# ---------------------------------------------------------------- positions (reused by several drills)
# a foot with the instep on the floor and the toes pointing backward (kneeling, or lying prone): the rotation about x and the ankle height that leave the lowest vertex on the floor (found by scanning, see female / tools notes)
TOES_BACK, TOES_BACK_Z = 160, 0.054

def side_control():
    """the athlete across the dummy's chest from its +x side (the dummy lies on its back, head toward -y), chest on chest, hips low, legs spread behind"""
    return {"hips": (0.66, -1.02, 0.17), "hips_rot": (78, 0, -90), "chest_rot": (68, 0, -90), "head_rot": (-30, 0, 0),
            "footL": (1.18, -1.20, TOES_BACK_Z), "footL_rot": (TOES_BACK, 0, -90), "footR": (1.18, -0.84, TOES_BACK_Z), "footR_rot": (TOES_BACK, 0, -90),
            "kneeL": (0.88, -1.13, 0.20), "kneeR": (0.88, -0.91, 0.20), "toesL": 0.0, "toesR": 0.0,
            "handL": ("near", "Dm_Torso", 0.45, "up"), "handR": ("near", "Dummy", 0.0, "up"), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.5, "fistR": 0.5, "settle": 0.15}

_GP = [
    (0.0, {"dm": _UP, **_crouch(0, -0.55, handL=_SHIN("R"), handR=_SHIN("L"))}),
    (0.2, {"dm": {"thighL": (90, -35, 0), "thighR": (90, -35, 0), "rrot": (0, 10, 180)}, **_crouch(0.22, -0.58, handL=_SHIN("R"), handR=_SHIN("L"), chest_rot=(None, 0, -30))}),
    (0.45, {"dm": {"thighL": (90, -60, 0), "thighR": (90, -60, 0), "rrot": (0, 18, 180)},
            **stand(0.33, -0.86, yaw=-45, z=0.62, wide=1.6), "chest_rot": (None, 0, -45), "head_rot": (-30, 0, 0), "fistL": 0.6, "fistR": 0.6, "handL_rot": (0, 0, -140), "handR_rot": (0, 0, 40),
            "handL": ("near", "Dummy", 0.04, "hips"), "handR": ("near", "Dm_Torso", 0.12, "hips"), "settle": 0.2}),
    (0.56, {"dm": {"thighL": (90, -70, 0), "thighR": (90, -70, 0), "rrot": (0, 20, 180)}, **{**side_control(), "hips": (0.64, -1.00, 0.52), "hips_rot": (40, 0, -75), "chest_rot": (50, 0, -80), "settle": 0.2,
           "footL": (0.80, -1.20, 0.30), "footL_rot": (80, 0, -80), "footR": (0.80, -0.84, 0.30), "footR_rot": (80, 0, -80), "kneeL": (0.20, -1.15, 0.30), "kneeR": (0.20, -0.89, 0.30)}}),
    (0.66, {"dm": {"thighL": (90, -77, 0), "thighR": (90, -77, 0), "rrot": (0, 20, 180)}, **{**side_control(), "hips": (0.76, -1.01, 0.33), "hips_rot": (55, 0, -90), "chest_rot": (64, 0, -90), "settle": 0.3,
           "footL": (0.84, -1.20, TOES_BACK_Z), "footL_rot": (TOES_BACK, 0, -90), "footR": (0.84, -0.84, TOES_BACK_Z), "footR_rot": (TOES_BACK, 0, -90), "kneeL": (0.20, -1.15, 0.10), "kneeR": (0.20, -0.89, 0.10)}}),
    (0.70, {"dm": {"thighL": (90, -79, 0), "thighR": (90, -79, 0), "rrot": (0, 20, 180)}, **{**side_control(), "hips": (0.68, -1.02, 0.22), "hips_rot": (78, 0, -90), "chest_rot": (67, 0, -90), "settle": 0.3,
           "footL": (1.10, -1.20, TOES_BACK_Z), "footR": (1.10, -0.84, TOES_BACK_Z), "kneeL": (0.84, -1.13, 0.20), "kneeR": (0.84, -0.91, 0.20)}}),
    (0.75, {"dm": {"thighL": (90, -80, 0), "thighR": (90, -80, 0), "rrot": (0, 20, 180)}, **side_control()}),
]
DRILLS["DummyGuardPass_wip"] = _GP
DRILLS["DummyGuardPass"] = pingpong(_GP, hold=0.12)


# ---- the gallery: every shared position, for looking at them side by side
def _kneel_feet(x, ys, z=None):
    return {"footL": (x, ys[0], TOES_BACK_Z), "footL_rot": (TOES_BACK, 0, -90), "footR": (x, ys[1], TOES_BACK_Z), "footR_rot": (TOES_BACK, 0, -90)}

def kneeling(hips, yaw, spread=0.30):
    """both knees on the floor under the athlete, the shins flat behind him with the toes pointing back: the legs of a kneel, from where the pelvis is.
    The knee is where a thigh (0.45 m) from the hips reaches the floor, in front of the hips (the direction the athlete faces); the ankle is 0.42 m behind it."""
    hx, hy, hz = hips; f = Rz(yaw) @ Vector((0, -1, 0)); l = Rz(yaw) @ Vector((1, 0, 0)); run = math.sqrt(max(0.45 ** 2 - (hz - 0.07) ** 2, 0.0)); out = {}
    for s_, sg in (("L", 1), ("R", -1)):
        k = Vector((hx, hy, 0.07)) + f * run + l * (sg * spread / 2); a = k - f * 0.42
        out.update({f"foot{s_}": (a.x, a.y, TOES_BACK_Z), f"foot{s_}_rot": (TOES_BACK, 0, yaw), f"knee{s_}": (k.x, k.y, 0.07), f"toes{s_}": 0.0})
    return out

def mount():
    """the athlete sits on the dummy's belly (dummy on its back, head toward -y), knees on the floor either side of its ribs, facing its head"""
    return {"hips": (0.0, -0.93, 0.40), "hips_rot": (14, 0, 0), "chest_rot": (None, 0, 0), "lean": 40, "head_rot": (-25, 0, 0),
            "footL": (0.30, -0.56, TOES_BACK_Z), "footL_rot": (TOES_BACK, 0, 0), "footR": (-0.30, -0.56, TOES_BACK_Z), "footR_rot": (TOES_BACK, 0, 0),
            "kneeL": (0.40, -1.05, 0.02), "kneeR": (-0.40, -1.05, 0.02), "toesL": 0.0, "toesR": 0.0,
            "handL": ("near", "Dm_Torso", 0.34, "up", -0.12), "handR": ("near", "Dm_Torso", 0.34, "up", 0.12), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.3, "fistR": 0.3, "settle": 0.2}

def knee_on_belly():
    """the athlete beside the dummy facing it (-x), his knee on its belly, the other foot planted wide on the floor toward its head, hands on its collar"""
    return {"hips": (0.50, -0.95, 0.48), "hips_rot": (45, 0, -90), "chest_rot": (None, 0, -90), "lean": 70, "head_rot": (-35, 0, 0),
            "footL": (0.62, -1.38, 0.10), "footL_rot": (0, 0, -90), "kneeL": (0.20, -1.40, 0.45),
            "footR": (0.78, -0.62, 0.15), "footR_rot": (70, 0, -90), "kneeR": (0.0, -0.95, 0.45), "toesR": 0.0,
            "handL": ("near", "Dm_Torso", 0.42, "up", -0.10), "handR": ("near", "Dm_Torso", 0.36, "up", 0.10), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.7, "fistR": 0.7, "settle": 0.2}

def kneel_beside():
    """kneeling at the dummy's +x side level with its hips, one hand on its far hip, the other on its collar"""
    return {"hips": (0.74, -0.78, 0.36), "hips_rot": (40, 0, -85), "chest_rot": (62, 0, -75), "head_rot": (-30, 0, 0), **kneeling((0.74, -0.78, 0.36), -85, 0.40),
            "handL": ("near", "Dm_Torso", 0.50, "up", -0.1), "handR": ("near", "Dummy", 0.0, "up", -0.12), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.6, "fistR": 0.6, "settle": 0.2}

def north_south():
    """across the dummy's chest the other way round: the athlete's head toward the dummy's legs, hips toward its head"""
    return {"hips": (0.10, -1.62, 0.20), "hips_rot": (80, 0, -180), "chest_rot": (66, 0, -180), "head_rot": (-30, 0, 0),
            "footL": (0.22, -2.10, TOES_BACK_Z), "footL_rot": (TOES_BACK, 0, -180), "footR": (-0.05, -2.10, TOES_BACK_Z), "footR_rot": (TOES_BACK, 0, -180),
            "kneeL": (0.30, -1.85, 0.20), "kneeR": (-0.20, -1.85, 0.20),
            "handL": ("near", "Dm_Torso", 0.20, "up", 0.15), "handR": ("near", "Dm_Torso", 0.20, "up", -0.15), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.5, "fistR": 0.5, "settle": 0.2}

_LYING = dict(root=(0, -0.7, 0.11), rrot=(0, 0, 180))
DRILLS["_gallery"] = [(0.0, {"dm": _LYING, **mount()}), (0.2, {"dm": _LYING, **knee_on_belly()}), (0.4, {"dm": _LYING, **kneel_beside()}), (0.6, {"dm": _LYING, **north_south()}), (0.8, {"dm": _LYING, **side_control()})]

# ---------------------------------------------------------------- moving a whole position
def rotate_about(spec, centre, ang):
    """the athlete's position `spec` swung ang degrees (counterclockwise seen from above) about the world point `centre`: every position moves round it and every
    heading turns by the same angle (hand and foot targets that are plain numbers; targets carried by the dummy stay where they are)"""
    c = Vector((centre[0], centre[1], 0.0)); R = Rz(ang); out = dict(spec)
    for k, v in spec.items():
        if k in ("hips", "footL", "footR", "kneeL", "kneeR", "elbowL", "elbowR", "handL", "handR") and isinstance(v, tuple) and v and isinstance(v[0], (int, float)):
            w = Vector(v) - c; out[k] = P3(c + R @ Vector((w.x, w.y, 0.0)) + Vector((0, 0, w.z)))
        if k in ("hips_rot", "chest_rot", "footL_rot", "footR_rot", "handL_rot", "handR_rot"): out[k] = (v[0], v[1], v[2] + ang)
    return out

def _lyingdm(**kw): return {**_LYING, **kw}

# ---------------------------------------------------------------- Dummy Knee Slide Pass: kneel beside it, slide the knee across its thighs, finish in side control
_KS = [(0.0, {"dm": _lyingdm(), **kneel_beside()}),
       (0.5, {"dm": _lyingdm(), **{**kneel_beside(), "hips": (0.68, -0.90, 0.42), "hips_rot": (50, 0, -82), "chest_rot": (None, 0, -84), "settle": 0.3, **kneeling((0.68, -0.90, 0.42), -83, 0.28)}}),
       (1.0, {"dm": _lyingdm(), **side_control()})]
DRILLS["DummyKneeSlidePass"] = pingpong(_KS, hold=0.15)

# ---------------------------------------------------------------- Dummy Side Control Transition: side control -> north-south -> side control
_C = (0.18, -0.86)                                   # the chest stays where it is: the hips swing round it
def _nsarc(theta): return {"dm": _lyingdm(), **rotate_about(side_control(), _C, -theta)}
DRILLS["DummySideControlTransition"] = pingpong([(0.0, _nsarc(0)), (0.33, _nsarc(30)), (0.66, _nsarc(60)), (1.0, _nsarc(90))], hold=0.2)

# ---------------------------------------------------------------- Dummy Mount Transition: side control -> knee on belly -> mount, and back
_swing = {**knee_on_belly(), "hips": (0.26, -0.95, 0.74), "hips_rot": (28, 0, -48), "chest_rot": (None, 0, -48), "lean": 50, "settle": 0.3,
          "footL": (0.46, -1.10, 0.10), "footL_rot": (0, 0, -48), "kneeL": (0.40, -1.35, 0.45),
          "footR": (0.10, -0.66, 0.58), "footR_rot": (50, 0, -40), "kneeR": (0.10, -0.80, 0.85)}
DRILLS["DummyMountTransition"] = pingpong([(0.0, {"dm": _lyingdm(), **side_control()}), (0.4, {"dm": _lyingdm(), **knee_on_belly()}), (0.7, {"dm": _lyingdm(), **_swing}),
                                                  (0.86, {"dm": _lyingdm(), **{**mount(), "hips": (0.06, -0.95, 0.62), "hips_rot": (20, 0, -15), "chest_rot": (None, 0, -10), "lean": 40, "settle": 0.3,
                                                          "footR": (-0.34, -0.58, 0.34), "footR_rot": (100, 0, 0), "kneeR": (-0.45, -1.0, 0.45), "footL": (0.30, -0.58, TOES_BACK_Z), "footL_rot": (TOES_BACK, 0, 0)}}),
                                                  (1.0, {"dm": _lyingdm(), **mount()})], hold=0.25)

# ---------------------------------------------------------------- Dummy Ground-and-Pound Posture Drill: in mount, posture up and down
def _gp_up(): return {**mount(), "hips_rot": (6, 0, 0), "chest_rot": (4, 0, 0), "head_rot": (0, 0, 0), "settle": 0.1, "fistL": 1.0, "fistR": 1.0,
                      "handL": (0.16, -1.12, 1.18), "handR": (-0.16, -1.12, 1.18), "handL_rot": (0, 0, 0), "handR_rot": (0, 0, 0)}
def _gp_down(side): return {**mount(), "hips_rot": (24, 0, 0), "chest_rot": (36, 0, 0), "head_rot": (-20, 0, 0), "settle": 0.1, "fistL": 1.0, "fistR": 1.0,
                            "handL": ("near", "Dm_Head", 0.20, "up", -0.05) if side == "L" else (0.17, -1.34, 1.0), "handR": ("near", "Dm_Head", 0.20, "up", 0.05) if side == "R" else (-0.17, -1.34, 1.0)}
DRILLS["DummyGroundAndPoundPosture"] = [(0.0, {"dm": _lyingdm(), **_gp_up()}), (0.25, {"dm": _lyingdm(), **_gp_down("L")}), (0.5, {"dm": _lyingdm(), **_gp_up()}),
                                         (0.75, {"dm": _lyingdm(), **_gp_down("R")}), (1.0, {"dm": _lyingdm(), **_gp_up()})]

# ---------------------------------------------------------------- the dummy held upright against the athlete's chest (bear hug)
_HANG = dict(rrot=(90, 0, 180), thighL=(-40, 0, 0), thighR=(-40, 0, 0), shinL=(-25, 0, 0), shinR=(-25, 0, 0), armL=(-35, 0, 0), armR=(-35, 0, 0), foreL=(-10, 0, 0), foreR=(-10, 0, 0), head=(-45, 0, 0), torso=(-6, 0, 0))
def bear_hug(hips, lean, hz_off=0.0):
    """the athlete (hips at `hips`) holding the dummy upright against his chest, belly to belly, its feet just off the floor. lean: the chest's forward lean in degrees"""
    hx, hy, hz = hips
    dmy = {"root": (hx, hy - 0.318 - 0.40 * math.sin(math.radians(lean)), hz + 0.05 + hz_off), **_HANG}
    return dmy
def _hug_arms(): return {"handL": ("near", "Dm_Torso", 0.24, (4, -1.2, 1.3), 0.0, 0.07), "handR": ("near", "Dm_Torso", 0.24, (-4, -1.2, 1.3), 0.0, 0.07), "handL_rot": (0, 0, -60), "handR_rot": (0, 0, 60), "fistL": 0.9, "fistR": 0.9}
_BH_TOP = {**stand(0, 0.06, z=0.97), "chest_rot": (6, 0, 0), "head_rot": (0, 0, 0), **_hug_arms()}
_BH_BOT = {**{k: v for k, v in _BH_TOP.items() if k.startswith(("foot", "knee", "toes"))}, "hips": (0, 0.30, 0.60), "hips_rot": (32, 0, 0), "chest_rot": (22, 0, 0), "head_rot": (-30, 0, 0), **_hug_arms(),
           "kneeL": (0.20, -0.45, 0.50), "kneeR": (-0.20, -0.45, 0.50)}
DRILLS["DummyBearHugSquat"] = pingpong([(0.0, {"dm": bear_hug((0, 0.06, 0.97), 6), **_BH_TOP}), (1.0, {"dm": bear_hug((0, 0.30, 0.60), 24), **_BH_BOT})], hold=0.12)

# ---------------------------------------------------------------- armbar: the athlete reclined beside the dummy's shoulder, its near arm held straight to his chest between his thighs
_AB_WRIST = (0.80, -1.27, 0.66)
def _ab_dm(): return _lyingdm(armR=aim_arm(_lyingdm(), "R", _AB_WRIST))
def armbar():
    return {"hips": (0.52, -1.28, 0.105), "hips_rot": (-62, 0, -90), "chest_rot": (-54, 0, -90), "head_rot": (28, 0, 0), "settle": 0.0, "avoid": True,
            "footL": (-0.32, -1.60, 0.10), "footL_rot": (0, 0, 90), "kneeL": (0.10, -1.62, 0.95),
            "footR": (-0.32, -0.96, 0.10), "footR_rot": (0, 0, 90), "kneeR": (0.10, -0.94, 0.95),
            "handL": ("near", "Dm_ForearmR", 0.22, (0.8, -1.2, 1.5), 0.0, 0.09), "handR": ("near", "Dm_ForearmR", 0.14, (0.8, -1.2, 1.5), 0.0, 0.09), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.8, "fistR": 0.8}
DRILLS["_armbar"] = [(0.0, {"dm": _ab_dm(), **armbar()})]

_MA_WRIST = (0.12, -1.02, 0.62)
_ma_dm = lambda: _lyingdm(armR=aim_arm(_lyingdm(), "R", _MA_WRIST))
_wrist_hands = {"handL": ("near", "Dm_ForearmR", 0.22, (0.8, -1.2, 1.5), 0.0, 0.09), "handR": ("near", "Dm_ForearmR", 0.14, (0.8, -1.2, 1.5), 0.0, 0.09), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.8, "fistR": 0.8}
_AB = [(0.0, {"dm": _lyingdm(), **mount()}),
       (0.25, {"dm": _ma_dm(), **{**mount(), **_wrist_hands, "chest_rot": (None, 0, 0), "lean": 45}}),
       (0.6, {"dm": _ma_dm(), **{**mount(), **_wrist_hands, "hips": (0.28, -1.10, 0.36), "hips_rot": (20, 0, -55), "chest_rot": (10, 0, -60), "head_rot": (0, 0, 0), "settle": 0.1, "avoid": True,
              "footL": (0.42, -0.62, TOES_BACK_Z), "footL_rot": (TOES_BACK, 0, -50), "footR": (-0.10, -0.62, TOES_BACK_Z), "footR_rot": (TOES_BACK, 0, -50), "kneeL": (0.15, -1.0, 0.1), "kneeR": (-0.20, -0.9, 0.1)}}),
       (1.0, {"dm": _ab_dm(), **armbar()})]
DRILLS["DummyArmbarDrill"] = pingpong(_AB, hold=0.2)

# ---------------------------------------------------------------- back control: the dummy sits on the floor facing -y, the athlete sits behind it
_SIT = dict(root=(0, -0.30, 0.11), rrot=(0, 0, 0), torso=(90, 0, 0), head=(0, 0, 0), thighL=(0, 0, 40), thighR=(0, 0, -40), armL=(-65, 0, 10), armR=(-65, 0, -10), foreL=(0, 0, 0), foreR=(0, 0, 0))
def back_control(choke=True):
    """the athlete reclined behind the sitting dummy, his feet hooked inside its thighs, one arm round its neck (the choke) and the other hand behind its head"""
    return {"hips": (0.0, 0.05, 0.08), "hips_rot": (-24, 0, 0), "chest_rot": (-18, 0, 0), "head_rot": (10, 0, 0), "settle": 0.1, "floor_only": True, "avoid": True,
            "footL": (0.28, -0.56, 0.12), "footL_rot": (20, 0, 0), "footR": (-0.28, -0.56, 0.12), "footR_rot": (20, 0, 0), "kneeL": (0.50, -0.34, 0.46), "kneeR": (-0.50, -0.34, 0.46),
            "handL": ("near", "Dm_Head", 0.0, (0, -5, -0.3), 0.0, 0.07) if choke else ("near", "Dm_Torso", 0.45, (3, -1.5, 0.6), 0.0, 0.08),
            "handR": ("near", "Dm_Head", 0.10, (0, 5, 1.0), 0.0, 0.05), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.6, "fistR": 0.6}

def _rnc(choke): return {**back_control(choke), "hips": (0.0, 0.07, 0.08), "hips_rot": (-6, 0, 0), "chest_rot": (6, 0, 0), "head_rot": (0, 0, 0)}
_RNC_OPEN = {**_rnc(False), "handL": ("near", "Dm_Head", 0.10, (2.5, -2, 0.3), 0.0, 0.10), "handR": ("near", "Dm_Head", 0.10, (-2.5, -2, 0.3), 0.0, 0.10), "fistL": 0.3, "fistR": 0.3}
DRILLS["DummyRearNakedChokeDrill"] = pingpong([(0.0, {"dm": _SIT, **_RNC_OPEN}), (0.5, {"dm": _SIT, **_rnc(True)}), (1.0, {"dm": {**_SIT, "head": (-15, 0, 0)}, **{**_rnc(True), "chest_rot": (10, 0, 0)}})], hold=0.3)

def _side_start():
    """kneeling beside the sitting dummy (at its +x side, level with its hips), a hand on its far shoulder and the other on its near hip"""
    return {**kneeling((0.66, -0.34, 0.40), -90, 0.34), "hips": (0.66, -0.34, 0.40), "hips_rot": (35, 0, -90), "chest_rot": (None, 0, -90), "lean": 50, "head_rot": (-30, 0, 0), "settle": 0.1, "floor_only": True, "avoid": True, "knee_cap": 0.6,
            "handL": ("near", "Dm_Torso", 0.46, (3, -0.8, 0.8), 0.0, 0.10), "handR": ("near", "Dm_Torso", 0.20, (3, -0.3, 0.3), 0.0, 0.10), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.5, "fistR": 0.5}
def _mid_back():
    return {**kneeling((0.40, 0.06, 0.38), -50, 0.34), "hips": (0.40, 0.06, 0.38), "hips_rot": (30, 0, -50), "chest_rot": (None, 0, -50), "lean": 40, "head_rot": (-25, 0, 0), "settle": 0.1, "floor_only": True, "avoid": True,
            "handL": ("near", "Dm_Torso", 0.46, (3, 1.2, 0.8), 0.0, 0.10), "handR": ("near", "Dm_Torso", 0.30, (3, 1.5, 0.4), 0.0, 0.10), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.6, "fistR": 0.6}
_SIT_N = {**_SIT, "thighL": (0, 0, 8), "thighR": (0, 0, -8), "armL": (45, 0, -25), "armR": (45, 0, 25)}          # the dummy's legs together until the hooks go in
DRILLS["DummyBackTake"] = pingpong([(0.0, {"dm": _SIT_N, **_side_start()}), (0.5, {"dm": _SIT_N, **_mid_back()}), (0.65, {"dm": _SIT_N, **back_control(False), "hips": (0.0, 0.12, 0.16), "footL": (0.62, -0.18, 0.14), "footR": (-0.62, -0.18, 0.14), "kneeL": (0.66, -0.02, 0.42), "kneeR": (-0.66, -0.02, 0.42), "avoid": True, "refine": True}), (0.8, {"dm": _SIT_N, **back_control(False)}), (1.0, {"dm": {**_SIT, "armL": _SIT_N["armL"], "armR": _SIT_N["armR"]}, **back_control(False)})], hold=0.3)

# ---------------------------------------------------------------- triangle setup: the athlete on his back, the dummy kneeling over him
_KNL = dict(root=(0, -0.62, 0.52), rrot=(90, 0, 180), torso=(62, 0, 0), head=(10, 0, 0), thighL=(0, 0, 0), thighR=(0, 0, 0), shinL=(-90, 0, 0), shinR=(-90, 0, 0), armL=(30, 0, -8), armR=(30, 0, 8), foreL=(25, 0, 0), foreR=(25, 0, 0))
def _on_back(**kw):
    d = {"hips": (0.0, -0.28, 0.09), "hips_rot": (-86, 0, 0), "chest_rot": (-80, 0, 0), "head_rot": (20, 0, 0), "settle": 0.0, "avoid": True,
         "handL_rot": (0, 0, 0), "handR_rot": (0, 0, 0), "fistL": 0.5, "fistR": 0.5}
    d.update(kw); return d
_GUARD_LEGS = dict(footL=(0.26, -0.78, 0.40), footL_rot=(20, 0, 0), footR=(-0.26, -0.78, 0.40), footR_rot=(20, 0, 0), kneeL=(0.34, -0.40, 0.60), kneeR=(-0.34, -0.40, 0.60))
_TRI_LEGS = dict(footL=(-0.16, -0.80, 0.70), footL_rot=(20, 0, 0), footR=(0.10, -0.74, 0.58), footR_rot=(20, 0, 0), kneeL=(0.20, -0.45, 0.70), kneeR=(-0.18, -0.45, 0.62))
_hands_collar = dict(handL=("near", "Dm_Torso", 0.46, "hips", 0.12, 0.05), handR=("near", "Dm_Torso", 0.46, "hips", -0.12, 0.05))
DRILLS["DummyTriangleSetup"] = pingpong([(0.0, {"dm": _KNL, **_on_back(**_GUARD_LEGS, **_hands_collar)}),
                                         (0.5, {"dm": {**_KNL, "torso": (68, 0, 0)}, **_on_back(hips=(0.0, -0.30, 0.09), **_GUARD_LEGS, **_hands_collar)}),
                                         (1.0, {"dm": {**_KNL, "torso": (72, 0, 0), "armL": (50, 0, 40), "armR": (50, 0, -40)}, **_on_back(hips=(0.0, -0.34, 0.075), **_TRI_LEGS, **_hands_collar)})], hold=0.3)

# ---------------------------------------------------------------- the dummy standing upright (held up), facing the athlete, for the takedown, the sprawl and the guard pull
_STAND_DM = dict(root=(0, -0.75, 0.94), rrot=(90, 0, 180), armL=(-12, 0, 8), armR=(-12, 0, -8))
def _stand_hands(): return {"handL": (0.14, -0.35, 1.36), "handR": (-0.14, -0.35, 1.36), "handL_rot": (0, 0, 0), "handR_rot": (0, 0, 0), "fistL": 0.7, "fistR": 0.7}
_thighs = {"handL": ("near", "Dm_ThighR", 0.30, (0, 5, 0.7), 0.0, 0.05), "handR": ("near", "Dm_ThighL", 0.30, (0, 5, 0.7), 0.0, 0.05), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.8, "fistR": 0.8}
def _shoot(hz=0.52, y=-0.24, x=0.32):
    """the penetration step: a deep lunge into the standing dummy, the head beside its hip (not in its belly: x is how far to the side), both hands behind its thighs"""
    return {"hips": (x, y, hz), "hips_rot": (30, 0, 0), "chest_rot": (None, 0, 8), "lean": 70, "head_rot": (-35, 0, 0), "settle": 0.1, "avoid": True,
            "footL": (x + 0.20, y - 0.12, 0.10), "footL_rot": (0, 0, 0), "kneeL": (x + 0.20, y - 0.55, 0.40),
            "footR": (x - 0.16, y + 0.45, 0.17), "footR_rot": (65, 0, 0), "kneeR": (x - 0.16, y - 0.10, 0.20), "toesR": 0.0, **_thighs}
_SH_STAND = {"dm": _STAND_DM, **stand(0, 0.05), "chest_rot": (4, 0, 0), "head_rot": (0, 0, 0), **_stand_hands()}
_SH_LEVEL = {"dm": _STAND_DM, **stand(0, -0.02, z=0.66, wide=1.5), "chest_rot": (None, 0, 0), "lean": 35, "head_rot": (-25, 0, 0), "handL": ("near", "Dummy", 0.0, (0, 5, 1.0), 0.12, 0.05), "handR": ("near", "Dummy", 0.0, (0, 5, 1.0), -0.12, 0.05), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.4, "fistR": 0.4}
DRILLS["DummyTakedownShot"] = pingpong([(0.0, _SH_STAND), (0.25, _SH_LEVEL), (0.5, {"dm": _STAND_DM, **_shoot()}),
                                        (0.75, {"dm": {**_STAND_DM, "root": (0, -0.82, 0.62), "rrot": (48, 0, 180)}, **{**_shoot(0.46, -0.40), "chest_rot": (None, 0, 0), "footR": (-0.50, 0.00, 0.17), "kneeR": (-0.50, -0.25, 0.20)}}),
                                        (1.0, {"dm": _lyingdm(), **mount()})], hold=0.25)

# ---------------------------------------------------------------- sprawl and reshoot: sprawl away from the standing dummy, hips low, then shoot back in and lift it
def _sprawl():
    return {"hips": (0.0, 0.40, 0.34), "hips_rot": (72, 0, 0), "chest_rot": (76, 0, 0), "head_rot": (-35, 0, 0), "settle": 0.0,
            "footL": (0.14, 1.00, 0.26), "footL_rot": (85, 0, 0), "footR": (-0.14, 1.00, 0.26), "footR_rot": (85, 0, 0), "kneeL": (0.14, 0.60, 0.60), "kneeR": (-0.14, 0.60, 0.60),
            "handL": (0.22, -0.08, 0.05), "handR": (-0.22, -0.08, 0.05), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.0, "fistR": 0.0, "elbowL": None, "elbowR": None}
_LIFT = {**stand(0.0, -0.18, z=0.88), "chest_rot": (None, 0, 0), "lean": 20, "head_rot": (-20, 0, 0), "settle": 0.0, **_thighs, "avoid": True}
DRILLS["DummySprawlAndReshoot"] = pingpong([(0.0, _SH_STAND), (0.3, {"dm": _STAND_DM, **_sprawl()}), (0.6, {"dm": _STAND_DM, **_shoot()}),
                                            (1.0, {"dm": {**_STAND_DM, "root": (0, -0.58, 1.18), "rrot": (80, 0, 180)}, **_LIFT})], hold=0.2)

# ---------------------------------------------------------------- guard pull burpee: stand in front of the dummy, hold its collar, drop to the back with the feet on its hips, and come back up
_GP_STAND = {"dm": _STAND_DM, **stand(0, -0.18), "chest_rot": (8, 0, 0), "head_rot": (0, 0, 0), "handL": ("near", "Dm_Torso", 0.42, "hips", 0.14, 0.05), "handR": ("near", "Dm_Torso", 0.42, "hips", -0.14, 0.05), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.9, "fistR": 0.9}
_GP_SIT = {"dm": {**_STAND_DM, "torso": (30, 0, 0), "head": (15, 0, 0)}, **stand(0, -0.14, z=0.45, wide=1.2), "hips_rot": (15, 0, 0), "chest_rot": (None, 0, 0), "lean": 20, "head_rot": (0, 0, 0), "settle": 0.0,
           "handL": ("near", "Dm_Torso", 0.46, "hips", 0.14, 0.05), "handR": ("near", "Dm_Torso", 0.46, "hips", -0.14, 0.05), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.9, "fistR": 0.9}
_GP_MID = {"dm": {**_STAND_DM, "root": (0, -0.70, 0.74), "torso": (30, 0, 0), "head": (12, 0, 0), "shinL": (-40, 0, 0), "shinR": (-40, 0, 0)}, **stand(0, -0.02, z=0.30, wide=1.3), "hips_rot": (-30, 0, 0), "chest_rot": (-30, 0, 0), "head_rot": (20, 0, 0), "settle": 0.0, "avoid": True,
           "handL": ("near", "Dm_Torso", 0.46, "hips", 0.14, 0.05), "handR": ("near", "Dm_Torso", 0.46, "hips", -0.14, 0.05), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.9, "fistR": 0.9}
_GP_BACK = {"dm": _KNL, **_on_back(hips=(0.0, -0.28, 0.095), **_GUARD_LEGS, **_hands_collar)}
DRILLS["DummyGuardPullBurpee"] = pingpong([(0.0, _GP_STAND), (0.3, _GP_SIT), (0.6, _GP_MID), (1.0, _GP_BACK)], hold=0.1)

# ---------------------------------------------------------------- fireman's carry: lift the dummy from the floor onto the shoulders (lowering is the same in reverse)
_FM_FLOOR = dict(root=(0.0, -0.55, 0.11), rrot=(0, 180, -90), armL=(0, 0, 0), armR=(0, 0, 0))
_FM_CHEST = dict(root=(0.0, -0.44, 1.05), rrot=(0, 180, -90), armL=(60, 0, 0), armR=(60, 0, 0))
_FM_SHOULDERS = dict(root=(0.0, 0.36, 1.69), rrot=(0, 180, -90), armL=(75, 0, 0), armR=(75, 0, 0), thighL=(10, 0, 0), thighR=(10, 0, 0))
_fm_hands = {"handL": ("near", "Dummy", 0.0, "hips", 0.10, 0.05), "handR": ("near", "Dm_ThighL", 0.25, "hips", 0.0, 0.05), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.8, "fistR": 0.8}
_fm_hands_up = {"handL": ("near", "Dm_ForearmR", 0.10, "hips", 0.0, 0.10), "handR": ("near", "Dm_ThighL", 0.30, "hips", 0.0, 0.10), "handL_rot": (0, 0, -90), "handR_rot": (0, 0, 90), "fistL": 0.8, "fistR": 0.8}
DRILLS["DummyFiremansCarry"] = pingpong([
    (0.0, {"dm": _FM_FLOOR, **stand(0, -0.02, z=0.62, wide=1.3), "chest_rot": (None, 0, 0), "lean": 70, "head_rot": (-45, 0, 0), "settle": 0.0, **_fm_hands}),
    (0.45, {"dm": _FM_CHEST, **stand(0, 0.08, z=0.80, wide=1.2), "chest_rot": (None, 0, 0), "lean": 30, "head_rot": (-20, 0, 0), **_fm_hands}),
    (0.75, {"dm": {**_FM_CHEST, "root": (0.0, -0.02, 2.02), "armL": (75, 0, 0), "armR": (75, 0, 0)}, **stand(0, 0.02, z=0.95, wide=1.1), "chest_rot": (None, 0, 0), "lean": 12, "head_rot": (-30, 0, 0), **_fm_hands_up}),
    (1.0, {"dm": _FM_SHOULDERS, **stand(0, 0.06, z=0.97), "chest_rot": (None, 0, 0), "lean": 8, "head_rot": (0, 0, 0), **_fm_hands_up})], hold=0.3)
