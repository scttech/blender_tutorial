"""grapple.py - the pose engine for the partner drills (the athlete and the grappling dummy, which are moved together).

A drill is a list of KEYS  (t, changes): t runs from 0 to 1 over the drill, and `changes` says what is different from the previous key (the first key
starts from a standing athlete and a dummy lying on its back, see build_dummy.py). Everything is in WORLD metres and degrees:

  "dm":  { "root": (x, y, z)  where the dummy's pelvis is,        "rrot": (rx, ry, rz)  the pelvis turned about the world axes through it,
           "torso" "head" "armL" "foreL" "armR" "foreR" "thighL" "shinL" "thighR" "shinR": (rx, ry, rz)  each joint's own rotation, degrees }
  "hips": (x, y, z)         the athlete's pelvis (the Hips bone's head: about 5 cm in front of the tailbone, 0.97 m up when standing)
  "hips_rot", "chest_rot": the world orientation of the pelvis and of the chest, as (rx, ry, rz) degrees about the world axes
        (rx turns the top toward -y, the way the athlete faces: 90 = lying face down; rz turns about the vertical, + to the athlete's left).
        chest_rot = (None, ry, rz) SOLVES rx: the lean at which the hands reach their targets (the closest to "lean", default 60 degrees, among those that do)
  "head_rot": the head's turn RELATIVE to the chest (rx > 0 looks down...up: nods the face toward -y; use a negative rx to look up)
  "footL", "footR": the ankle target;  "footL_rot", "footR_rot": its orientation in the world;  "toesL", "toesR": the toe bend (degrees)
  "kneeL", "kneeR": where the knee points (the knee pole)
  "handL", "handR": the wrist target;  "handL_rot", "handR_rot": the hand's orientation in the world (0,0,0 = the T-pose hand, palm down, fingers out to the side)
  "fistL", "fistR": 0 open .. 1 closed;   "elbowL", "elbowR": where the elbow points (the elbow pole)

A foot, hand, knee or elbow target may also be  ("dm", bone, (dx, dy, dz))  = a point carried by a dummy bone: (dx, dy, dz) is measured from the bone's head,
along the world axes at REST (the dummy lying on its back: +y toward its head, +z up out of its belly). The point turns and moves with the dummy, so a hand
on the dummy's collar stays on its collar however the dummy is pulled.   ("dm", "Dm_Torso", (0, 0.4, 0.11)) is the top of the chest, a hand's width below the neck.

`pose(drill, t)` returns the pose table for the compiler (the generator for the text format: generator = "grapple_pose", args = { drill = "...", t = "=t" }).
Everything is interpolated with a smooth step between keys, then the attachments are resolved on every sample, so key a drill every 3 frames.
"""
import math
import numpy as np
from mathutils import Vector, Euler, Quaternion

DM_JOINT = {"torso": "Dm_Torso", "head": "Dm_Head", "armL": "Dm_ArmL", "foreL": "Dm_ForearmL", "armR": "Dm_ArmR", "foreR": "Dm_ForearmR",
            "thighL": "Dm_ThighL", "shinL": "Dm_ShinL", "thighR": "Dm_ThighR", "shinR": "Dm_ShinR"}
_B = rig.data.bones
START = {"dm": {"root": tuple(_B["Dummy"].head_local), "rrot": (0, 0, 0), **{k: (0, 0, 0) for k in DM_JOINT}},
         "hips": tuple(_B["Hips"].head_local), "hips_rot": (0, 0, 0), "chest_rot": (0, 0, 0), "head_rot": (0, 0, 0), "lean": 60.0, "settle": 0.0, "ground": True, "avoid": False, "floor_only": False, "refine": True, "knee_cap": 0.0}
for _s in "LR":
    START.update({f"foot{_s}": tuple(_B[f"Foot_IK.{_s}"].head_local), f"foot{_s}_rot": (0, 0, 0), f"toes{_s}": 0.0, f"knee{_s}": tuple(_B[f"Knee_Pole.{_s}"].head_local),
                  f"hand{_s}": tuple(_B[f"Hand_IK.{_s}"].head_local), f"hand{_s}_rot": (0, 0, 0), f"fist{_s}": 0.0, f"elbow{_s}": None})
_RR = _B["Spine"].matrix_local.to_3x3()                        # the rest orientation of the spine bones (they all point up the same way)

def _merge(a, b):
    out = dict(a)
    for k, v in b.items(): out[k] = {**a[k], **v} if k == "dm" else v
    return out

def full_keys(drill):
    """[(t, complete spec)]: each key inherits the one before it"""
    cur = START; out = []
    for t, ch in drill:
        cur = _merge(cur, ch); out.append((t, cur))
    return out

def _ease(u): return u * u * (3 - 2 * u)
def _mix(a, b, s):
    if isinstance(a, (int, float)): return a + (b - a) * s
    return tuple(x + (y - x) * s for x, y in zip(a, b))

def _dm_dict(d):
    out = {"Dummy": {"at": tuple(d["root"]), "rot": tuple(d["rrot"])}}
    for k, b in DM_JOINT.items(): out[b] = {"rot": tuple(d[k])}
    return out

def _apply(spec):
    clear_pose()
    for frame, flat in expand([(1, spec)], True):
        for c, v in flat.items(): write(c, v)
    rig.update_tag(); bpy.context.view_layer.update()

def _point(P, att):
    """the world position of a dummy-carried point; P = the evaluated pose with the dummy posed"""
    _, bone, off = att; B = _B[bone]; D = P[bone].matrix.to_3x3() @ B.matrix_local.to_3x3().inverted()
    return tuple(P[bone].head + D @ Vector(off))

def _near(P, att, hips):
    """("near", bone, y, toward): the point on the SURFACE of a dummy part, y metres along its axis from the bone's head (at rest, +y toward the head), on the side facing `toward`
    ("hips" = the athlete's pelvis, "up" = straight up out of the part, or a world point). A hand placed there is on the part, not in it."""
    _, bone, y, *rest = att; toward = rest[0] if rest else "hips"; dx = rest[1] if len(rest) > 1 else 0.0; margin = rest[2] if len(rest) > 2 else 0.03       # margin: how far off the surface: how far to the side of the part's axis (rest +x), used with "up"
    B = _B[bone]; M = P[bone].matrix.to_3x3(); D = M @ B.matrix_local.to_3x3().inverted()           # rest world -> posed world
    A = P[bone].head + D @ Vector((dx, y, 0))
    if toward == "up" and dx:                                                                           # the top of the part at that distance to the side
        hx, hz = _PARTS[bone][2], _PARTS[bone][3]
        return tuple(A + D @ Vector((0, 0, hz * math.sqrt(max(0.0, 1 - (dx / hx) ** 2)) + margin)))
    w = Vector((0, 0, 1)) if toward == "up" else (Vector(hips) if toward == "hips" else Vector(toward)) - A
    if toward == "up": w = Vector((0, 0, 1))
    r = (D.inverted() @ w)                                                                           # the direction, in the dummy's rest frame
    cy, hl, hx, hz = _PARTS[bone]; r.y = 0.0
    if r.length < 1e-6: r = Vector((0, 0, 1))
    r.normalize(); rad = 1.0 / math.sqrt((r.x / hx) ** 2 + (r.z / hz) ** 2)
    return tuple(A + D @ (r * (rad + margin)))

def _world(v, P, hips=None):
    if v and v[0] == "dm": return _point(P, v)
    if v and v[0] == "near": return _near(P, v, hips)
    return v

def _spec_at(keys, t):
    t = min(max(t, 0.0), 1.0)
    i = max(j for j, (tk, _) in enumerate(keys) if tk <= t) if t < keys[-1][0] else len(keys) - 1
    if i == len(keys) - 1: a = b = keys[-1][1]; s = 0.0
    else:
        a, b = keys[i][1], keys[i + 1][1]; s = _ease((t - keys[i][0]) / (keys[i + 1][0] - keys[i][0]))
    return a, b, s

def _rot3(e): return Euler([math.radians(x) for x in e]).to_matrix()
def _share(R, parts):
    """the rotation matrix R split into `parts` equal turns about its own axis, as XYZ Euler degrees"""
    q = R.to_quaternion(); qs = Quaternion().slerp(q, 1.0 / parts)
    return tuple(math.degrees(x) for x in qs.to_euler('XYZ'))

_FIXED = {}
def _fixed(spec):
    """the key `spec` (a complete spec whose chest_rot is (None, ry, rz)) with the lean solved at that key, so it can be blended with a key that fixes its lean"""
    if id(spec) not in _FIXED:
        _, out = _solve(spec, spec, 0.0); _FIXED[id(spec)] = (spec, {**spec, "chest_rot": tuple(out["chest_rot"])})
    return _FIXED[id(spec)][1]

_FULL = {}
def pose(drill, t):
    """the pose table for a drill at t = 0..1: a list of keys (see the top of the file) or the name of one in DRILLS"""
    skin_baseline()                                  # the first call clears the pose: do it before anything is applied (it made the very first frame of an action differ from the last)
    if isinstance(drill, str):
        if drill not in _FULL: _FULL[drill] = full_keys(DRILLS[drill])
        keys = _FULL[drill]
    else: keys = full_keys(drill)
    a, b, s = _spec_at(keys, t)
    if (a["chest_rot"][0] is None) != (b["chest_rot"][0] is None):                       # one key lets the engine find the lean, the other fixes it: the first is solved once, at its own key
        if a["chest_rot"][0] is None: a = _fixed(a)
        else: b = _fixed(b)
    return _solve(a, b, s)[0]

def _deep_flag():
    """1 if the athlete (this pose, hands excluded) is more than 10 mm inside the dummy, else 0: used to choose between leans that reach equally well"""
    v, _c = mesh_state(); w = v.copy(); w[regions() == "hands"] = 1e3
    return 1 if _overlap_cost(w, pose_bones())[1] > 10.0 else 0

def _solve(a, b, s):
    """(the pose table, the resolved spec) between the complete specs a and b, s = 0..1 of the way"""
    dm = {k: _mix(a["dm"][k], b["dm"][k], s) for k in a["dm"]}
    _apply(_dm_dict(dm)); P = pose_bones()                     # the dummy alone, to find the points that ride on it
    out = {}; chest_tail = (0.0, 0.0)
    hips_now = _mix(_world(a["hips"], P), _world(b["hips"], P), s)                               # the pelvis may itself ride on the dummy: ("dm", bone, offset)
    for k in a:
        if k == "dm": continue
        if k == "chest_rot" and (a[k][0] is None or b[k][0] is None):
            chest_tail = _mix(a[k][1:], b[k][1:], s); out[k] = (None,) + tuple(chest_tail); continue
        va, vb = a[k], b[k]
        if isinstance(va, tuple) and va and va[0] in ("dm", "near") or isinstance(vb, tuple) and vb and vb[0] in ("dm", "near"): va, vb = _world(va, P, hips_now), _world(vb, P, hips_now)
        if va is None or vb is None: out[k] = va if vb is None else vb; continue                         # an elbow pole left to the engine (below)
        out[k] = _mix(va, vb, s)
    if out["chest_rot"][0] is not None: return _settle(out, dm), out
    pref = out.get("lean", 60.0); best = None                                                       # "auto": the lean that lets the hands reach (the smallest error; among those that reach, the closest to out["lean"])
    for tilt in range(0, 101, 4):
        out["chest_rot"] = (float(tilt),) + tuple(chest_tail)
        _apply(_build(out, dm)); err = max(reach_errors()[:2]); score = (max(err, 1.0), _deep_flag(), abs(tilt - pref))
        if best is None or score < best[0]: best = (score, tilt)
    for tilt in (best[1] - 3, best[1] - 2, best[1] - 1, best[1] + 1, best[1] + 2, best[1] + 3):           # refine
        out["chest_rot"] = (float(tilt),) + tuple(chest_tail); _apply(_build(out, dm)); err = max(reach_errors()[:2]); score = (max(err, 1.0), _deep_flag(), abs(tilt - pref))
        if score < best[0]: best = (score, tilt)
    out["chest_rot"] = (float(best[1]),) + tuple(chest_tail)
    return _settle(out, dm), out

_FOOT_MASK = {}
def _foot_masks():
    if not _FOOT_MASK:
        names = {g.index: g.name for g in body.vertex_groups}
        dom = [names[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in body.data.vertices]
        for sd in "LR": _FOOT_MASK[sd] = np.array([d in (f"Foot.{sd}", f"Toes.{sd}") for d in dom])
    return _FOOT_MASK

def _ground(out, dm):
    """each foot target is lifted by however far that foot's skin has sunk through the floor (two passes), so a foot never goes through the floor between two keys"""
    m = _foot_masks()
    for _ in range(2):
        _apply(_build(out, dm)); v, _c = mesh_state(); moved = False
        fl = _female_lows()
        for sd in "LR":
            low = float(v[m[sd], 2].min())
            if fl is not None: low = min(low, fl[1 if sd == "L" else 2])
            if low < -0.001: p = out[f"foot{sd}"]; out[f"foot{sd}"] = (p[0], p[1], p[2] - low + 0.001); moved = True
        if not moved: break

def _settle(out, dm):
    """with out["settle"] = h > 0: lift the pelvis (and so the whole trunk) the least amount, up to h metres, that takes the athlete out of the dummy (under 3 mm) and off the floor (the body, not the feet)"""
    h = out.get("settle", 0.0)
    if out.get("ground", True): _ground(out, dm)
    if h > 0:
        base = out["hips"]
        for k in range(int(round(h / 0.01)) + 1):
            out["hips"] = (base[0], base[1], base[2] + 0.01 * k); _apply(_build(out, dm))
            v, _ = mesh_state(); fl = _female_lows(); low = float(v[regions() == "body", 2].min())
            if fl is not None: low = min(low, fl[0])
            if (out.get("floor_only", False) or dummy_penetration(v)[0] <= 3.0) and low > -0.002: break              # out of the dummy and off the floor
        q0 = {sd: out[f"knee{sd}"] for sd in "LR"}                  # still through the floor (the knees: a bent leg bulges down): turn the knees up and forward, in proportion to how deep they are
        for _ in range(6):
            sink = -float(v[regions() == "body", 2].min())
            if sink < 0.002: break
            for sd in "LR": q = q0[sd]; out[f"knee{sd}"] = (q[0], q[1], out[f"knee{sd}"][2] + 5.0 * (sink - 0.002))
            _apply(_build(out, dm)); v, _ = mesh_state()
    if out.get("avoid", False): _avoid(out, dm)
    if out.get("refine", False): _refine(out, dm); _ground(out, dm)
    cap = out.get("knee_cap", 0.0)
    if cap > 0:                                                  # the searches above can throw a knee pole far away at one sample: keep it within `cap` metres of the pelvis
        h = Vector(out["hips"])
        for sd in "LR":
            d = Vector(out[f"knee{sd}"]) - h
            if d.length > cap: out[f"knee{sd}"] = tuple(h + d.normalized() * cap)
    _apply(_build(out, dm)); v, _c = mesh_state(); sink = -float(v[regions() != "hands", 2].min())          # a safety for a solve that went wrong at one sample: never leave the body more than 4 mm in the floor
    if sink > 0.004: h = out["hips"]; out["hips"] = (h[0], h[1], h[2] + sink)
    return _clamp_reach(out, dm)

ARM_REACH = 0.96 * ((_B["UpperArm.L"].tail_local - _B["UpperArm.L"].head_local).length + (_B["ForeArm.L"].tail_local - _B["ForeArm.L"].head_local).length)
ARM_MIN = 0.22                                    # a wrist closer to the shoulder than this would need the elbow bent past its limit
GAP = {"L": 0.0, "R": 0.0}                        # how far (mm) each hand was pulled back from its target by the reach limit, for the last pose built
def _clamp_reach(out, dm):
    """a hand target farther than the arm can reach is pulled back along the line to the shoulder (so the arm stays valid and the hand is as near as it can get)"""
    _apply(_build(out, dm)); P = pose_bones()
    for sd in "LR":
        sh = P[f"UpperArm.{sd}"].head.copy(); hd = Vector(out[f"hand{sd}"]); d = hd - sh; GAP[sd] = 0.0
        if d.length > ARM_REACH:
            GAP[sd] = round((d.length - ARM_REACH) * 1000, 1); out[f"hand{sd}"] = tuple(sh + d.normalized() * ARM_REACH)
        elif d.length < ARM_MIN and d.length > 1e-6:
            GAP[sd] = round((ARM_MIN - d.length) * 1000, 1); out[f"hand{sd}"] = tuple(sh + d.normalized() * ARM_MIN)
    return _build(out, dm)

def _auto_elbow(out, sd, Rc):
    """out to the side of the chest and a little down, from about where the shoulder is"""
    sg = 1 if sd == "L" else -1; sh = Vector(out["hips"]) + Rc @ Vector((sg * 0.19, 0.0, 0.52)); hd = Vector(out[f"hand{sd}"])
    return tuple((sh + hd) / 2 + Rc @ Vector((sg * 0.45, 0.10, -0.10)))

_LIMB_MASK = {}
def _limb_masks():
    if not _LIMB_MASK:
        names = {g.index: g.name for g in body.vertex_groups}
        dom = [names[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in body.data.vertices]
        for sd in "LR":
            _LIMB_MASK["leg" + sd] = np.array([d in (f"Thigh.{sd}", f"Shin.{sd}", f"Foot.{sd}", f"Toes.{sd}") for d in dom])
            _LIMB_MASK["arm" + sd] = np.array([d in (f"UpperArm.{sd}", f"ForeArm.{sd}") for d in dom])
        _LIMB_MASK["trunk"] = np.array([d.startswith(("Hips", "Spine", "Clavicle", "Neck", "Head")) for d in dom])
    return _LIMB_MASK

def _avoid(out, dm, iters=14):
    """push the athlete out of the dummy: where a leg is inside it, move that knee (and the foot, if the foot is the part inside) away from it; the same for an arm's elbow; where the
    trunk is inside, move the pelvis. Each pass moves by the depth of the overlap; stops when the overlap is under 3 mm"""
    masks = _limb_masks()
    for _ in range(iters):
        _apply(_build(out, dm)); v, _c = mesh_state(); v = v.copy(); v[regions() == "hands"] = 1e3; P = pose_bones()
        push = {k: [Vector((0, 0, 0)), 0.0] for k in masks}; deepest = 0.0
        for bone, (cy, hl, hx, hz) in _PARTS.items():
            A = np.array((_B[bone].matrix_local @ P[bone].matrix.inverted())[:3]); q = v @ A[:, :3].T + A[:, 3]
            c = np.array([_B[bone].head_local.x, cy, _B[bone].head_local.z]); ax = np.array([hx, hl, hz]); u = (q - c) / ax; n = np.sqrt((u * u).sum(axis=1)); idx = np.where(n < 1)[0]
            if not len(idx): continue
            Dm = P[bone].matrix.to_3x3() @ _B[bone].matrix_local.to_3x3().inverted()
            for i in idx:
                depth = (1 - n[i]) * min(hx, hz)
                if depth < 0.002: continue
                nr = u[i] / ax; nr = Vector(nr / (np.linalg.norm(nr) + 1e-9)); wd = Dm @ nr
                for k, m in masks.items():
                    if m[i]: push[k][0] += wd * depth; push[k][1] += depth; deepest = max(deepest, depth)
        if deepest <= 0.003: break
        for sd in "LR":
            vec, w = push["leg" + sd]
            if w > 0:
                d = vec / w; amt = min(0.5, w * 0.004 + deepest)                                 # the mean direction out of the dummy, by about the depth
                q = out[f"knee{sd}"]; out[f"knee{sd}"] = tuple(Vector(q) + d * amt * 3.0)
                f = out[f"foot{sd}"]; out[f"foot{sd}"] = tuple(Vector(f) + Vector((d.x, d.y, max(d.z, 0.0))) * amt * 0.5)
            vec, w = push["arm" + sd]
            if w > 0:
                Rc = _rot3(out["chest_rot"]) if out["chest_rot"][0] is not None else _rot3((0, 0, 0)); el = out[f"elbow{sd}"] or _auto_elbow(out, sd, Rc)
                d = vec / w; out[f"elbow{sd}"] = tuple(Vector(el) + d * min(0.5, deepest) * 3.0)
        vec, w = push["trunk"]
        if w > 0:
            d = vec / w; d.z = 0.0; hp = Vector(out["hips"]) + d * min(0.2, w * 0.002 + deepest) * 0.8; out["hips"] = tuple(hp)       # sideways only: lifting is settle's job

_FEM = {}
if bpy.data.objects.get("Body_F") is not None and bpy.data.objects["Body_F"].hide_get():       # visible from the start, so her skinned mesh is evaluated the same way on every call
    bpy.data.objects["Body_F"].hide_set(False); bpy.context.view_layer.update()
def _female_verts():
    """the woman's skin (hands blanked out), if she is in the file: refine keeps BOTH bodies out of the dummy, since the two share one animation"""
    ob = bpy.data.objects.get("Body_F")
    if ob is None: return None
    if not _FEM:
        names = {g.index: g.name for g in ob.vertex_groups}
        dom = [names[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in ob.data.vertices]
        _FEM["hands"] = np.array([d.startswith(("Hand.", "Index", "Middle", "Ring", "Pinky", "Thumb")) for d in dom])
        _FEM["feet"] = {sd: np.array([d in (f"Foot.{sd}", f"Toes.{sd}") for d in dom]) for sd in "LR"}; _FEM["body"] = ~_FEM["hands"] & ~(_FEM["feet"]["L"] | _FEM["feet"]["R"])
    if ob.hide_get(): ob.hide_set(False); bpy.context.view_layer.update()
    m = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); n = len(m.vertices)
    v = np.empty(n * 3); m.vertices.foreach_get("co", v); v = v.reshape(n, 3); ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    v = v.copy(); v[_FEM["hands"]] = 1e3; return v

def _female_lows():
    """(lowest body vertex z, lowest left foot, lowest right foot) of the woman, or None"""
    vf = _female_verts()
    if vf is None: return None
    return float(vf[_FEM["body"], 2].min()), float(vf[_FEM["feet"]["L"], 2].min()), float(vf[_FEM["feet"]["R"], 2].min())

def _overlap_only(v, P):
    total = 0.0; deepest = 0.0
    for bone, (cy, hl, hx, hz) in _PARTS.items():
        A = np.array((_B[bone].matrix_local @ P[bone].matrix.inverted())[:3]); q = v @ A[:, :3].T + A[:, 3]
        c = np.array([_B[bone].head_local.x, cy, _B[bone].head_local.z]); u = (q - c) / np.array([hx, hl, hz]); n = np.sqrt((u * u).sum(axis=1)); idx = np.where(n < 1)[0]
        if len(idx): d = (1 - n[idx]) * min(hx, hz) * 100.0; total += float((d ** 2).sum()); deepest = max(deepest, float(d.max()) * 10)
    return total, deepest

def _overlap_cost(v, P):
    """(sum of squared overlap depths in cm^2, deepest mm, the limbs involved) of the athlete's skin (hands excluded) inside the dummy"""
    masks = _limb_masks(); total = 0.0; deepest = 0.0; hit = set()
    for bone, (cy, hl, hx, hz) in _PARTS.items():
        A = np.array((_B[bone].matrix_local @ P[bone].matrix.inverted())[:3]); q = v @ A[:, :3].T + A[:, 3]
        c = np.array([_B[bone].head_local.x, cy, _B[bone].head_local.z]); u = (q - c) / np.array([hx, hl, hz]); n = np.sqrt((u * u).sum(axis=1)); idx = np.where(n < 1)[0]
        if not len(idx): continue
        depth = (1 - n[idx]) * min(hx, hz) * 100.0                       # cm
        total += float((depth ** 2).sum()); deepest = max(deepest, float(depth.max()) * 10)
        for k, m in masks.items():
            if m[idx].any(): hit.add(k)
    return total, deepest, hit

def _stretch(v):
    """the largest stretch of any body edge (hands excluded) against the T-pose, as check_actions measures it"""
    e, L0, body_ok, hand_ok, V0 = skin_baseline(); R = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1) / np.where(L0 > 0, L0, 1)
    return float(R[body_ok].max())

def _refine(out, dm, iters=7):
    """polish a pose that still overlaps the dummy or stretches the skin: a small pattern search over the pelvis, the lean and the knee and elbow poles of the limbs that are inside the dummy
    (and, for a stretched crotch, the knees and the pelvis tilt), trading the overlap and the stretch against how far each value moves from the key's, how far the floor is breached and
    how much the hands fall short"""
    for sd in "LR":
        if out[f"elbow{sd}"] is None: out[f"elbow{sd}"] = _auto_elbow(out, sd, _rot3(out["chest_rot"]))
    body_mask = regions() == "body"; feet_mask = regions() == "feet"
    def cost(o, x0):
        _apply(_build(o, dm)); v, _c = mesh_state(); st = _stretch(v); w = v.copy(); w[regions() == "hands"] = 1e3; P = pose_bones()
        ov, deep, hit = _overlap_cost(w, P); body_low = float(v[body_mask, 2].min()); feet_low = float(v[feet_mask, 2].min())
        vf = _female_verts()
        if vf is not None: ovf, deepf = _overlap_only(vf, P); ov += ovf; deep = max(deep, deepf)
        floor = max(0.0, -(min(body_low, feet_low) + 0.002)) * 1000; reach = max(reach_errors()[:2]); reg = 0.0
        for (k, i, scale) in x0: reg += ((o[k][i] - x0[(k, i, scale)]) / scale) ** 2
        return ov + 0.05 * floor ** 2 + 0.02 * reach ** 2 + 0.25 * reg + 40.0 * max(0.0, st - 3.2) ** 2, deep, hit, st
    _apply(_build(out, dm)); v, _c = mesh_state(); st = _stretch(v); w = v.copy(); w[regions() == "hands"] = 1e3
    ov, deep, hit = _overlap_cost(w, pose_bones()); vf = _female_verts()
    if vf is not None: deep = max(deep, _overlap_only(vf, pose_bones())[1])
    if deep < 8.0 and st < 3.7: return
    params = []
    if "trunk" in hit: params += [("hips", 0, 0.05), ("hips", 1, 0.05), ("chest_rot", 0, 8.0), ("chest_rot", 2, 8.0), ("head_rot", 0, 10.0), ("head_rot", 2, 10.0)]
    for sd in "LR":
        if "leg" + sd in hit or st >= 3.7: params += [(f"knee{sd}", i, 0.15) for i in range(3)]
        if "leg" + sd in hit: params += [(f"foot{sd}", i, 0.10) for i in range(3)]
        if "arm" + sd in hit: params += [(f"elbow{sd}", i, 0.15) for i in range(3)]
    if st >= 3.7: params += [("hips_rot", 0, 8.0), ("hips", 2, 0.04)]
    if not params:                                                                         # only the other body overlaps: let every limb and the trunk move
        hit = {"trunk", "legL", "legR", "armL", "armR"}
        params = [("hips", 0, 0.05), ("hips", 1, 0.05), ("chest_rot", 0, 8.0), ("chest_rot", 2, 8.0)] + [(f"{k}{sd}", i, 0.15) for sd in "LR" for k in ("knee", "elbow") for i in range(3)]
    params = list(dict.fromkeys(params))
    x0 = {(k, i, sc): out[k][i] for (k, i, sc) in params}; cur = cost(out, x0)[0]; steps = {p: p[2] * 0.6 for p in params}
    for _ in range(iters):
        for p in params:
            k, i, sc = p
            for sign in (1, -1):
                trial = dict(out); t = list(trial[k])
                if t[i] is None: continue
                t[i] = t[i] + sign * steps[p]; trial[k] = tuple(t); c = cost(trial, x0)[0]
                if c < cur - 1e-9: cur = c; out.update({k: trial[k]}); break
        steps = {p: st_ * 0.5 for p, st_ in steps.items()}

def _build(out, dm):
    """the pose table from a resolved spec"""
    tbl = _dm_dict(dm)
    h0 = _B["Hips"].head_local
    Rh, Rc = _rot3(out["hips_rot"]), _rot3(out["chest_rot"]); Rd = Rc @ _rot3(out["head_rot"])
    tbl["Hips"] = {"move": tuple(Vector(out["hips"]) - h0), "wrot": tuple(out["hips_rot"])}
    sp = _share(_RR.inverted() @ (Rh.inverted() @ Rc) @ _RR, 3)
    for n in ("Spine", "Spine1", "Spine2"): tbl[n] = {"rot": sp}
    nk = _share(_RR.inverted() @ (Rc.inverted() @ Rd) @ _RR, 2)
    for n in ("Neck", "Head"): tbl[n] = {"rot": nk}
    for sd in "LR":
        el = out[f"elbow{sd}"]
        if el is None: el = _auto_elbow(out, sd, Rc)
        tbl[f"Foot_IK.{sd}"] = {"at": out[f"foot{sd}"], "wrot": out[f"foot{sd}_rot"]}; tbl[f"Knee_Pole.{sd}"] = {"at": out[f"knee{sd}"]}; tbl[f"Toes.{sd}"] = {"rot": (out[f"toes{sd}"], 0, 0)}
        tbl[f"Hand_IK.{sd}"] = {"at": out[f"hand{sd}"], "wrot": out[f"hand{sd}_rot"], "props": {"fist": out[f"fist{sd}"]}}; tbl[f"Elbow_Pole.{sd}"] = {"at": el}
    return tbl

def grapple_pose(drill, t):
    """generator for the text format: the drill's name is looked up in DRILLS (grapple_drills.py)"""
    return pose(drill, t)

def show(drill, t, view=None):
    """pose the rig for a drill at t (for looking at it in Blender)"""
    _apply(pose(drill, t))

def reach_errors():
    """how far each wrist and ankle is from its target (mm): (left hand, right hand, left foot, right foot). Anything over 1 mm means the pose asks for more than the limb can reach"""
    P = pose_bones()
    return tuple(round((P[a].tail - P[b].head).length * 1000, 1) for a, b in (("ForeArm.L", "Hand_IK.L"), ("ForeArm.R", "Hand_IK.R"), ("Shin.L", "Foot_IK.L"), ("Shin.R", "Foot_IK.R")))

# ---------------------------------------------------------------- how far the athlete's body is inside the dummy (the same ellipsoids that build_dummy.py makes)
_PARTS = {"Dummy": (0.04, 0.14, 0.175, 0.105), "Dm_Torso": (0.36, 0.27, 0.20, 0.105), "Dm_Head": (0.72, 0.145, 0.095, 0.10),
          "Dm_ArmL": (0.37, 0.17, 0.055, 0.055), "Dm_ForearmL": (0.085, 0.165, 0.048, 0.048), "Dm_ArmR": (0.37, 0.17, 0.055, 0.055), "Dm_ForearmR": (0.085, 0.165, 0.048, 0.048),
          "Dm_ThighL": (-0.215, 0.235, 0.085, 0.085), "Dm_ShinL": (-0.645, 0.235, 0.065, 0.065), "Dm_ThighR": (-0.215, 0.235, 0.085, 0.085), "Dm_ShinR": (-0.645, 0.235, 0.065, 0.065)}

def dummy_penetration(verts=None):
    """how deep the athlete's skin goes into the dummy, mm: (deepest, bone). `verts` = the Body's vertex positions (default: the current pose)"""
    import numpy as _np
    if verts is None: verts, _ = mesh_state()
    verts = verts[regions() != "hands"]                      # hands may rest on the dummy; the check is for the rest of the body
    P = pose_bones(); worst = (0.0, None)
    for bone, (cy, hl, hx, hz) in _PARTS.items():
        T = P[bone].matrix.inverted(); M0 = _B[bone].matrix_local; A = _np.array((M0 @ T)[:3]); q = verts @ A[:, :3].T + A[:, 3]
        c = _np.array([_B[bone].head_local.x, cy, _B[bone].head_local.z]); u = (q - c) / _np.array([hx, hl, hz]); n = _np.sqrt((u * u).sum(axis=1))
        if (n < 1).any():
            d = float(((1 - n[n < 1]) * min(hx, hz)).max()) * 1000
            if d > worst[0]: worst = (d, bone)
    return round(worst[0], 1), worst[1]

def dummy_extra():
    """for measure(): 15 - (how far the athlete body, hands excluded, is inside the dummy, mm): 3 or more is a PASS (up to 12 mm of overlap is allowed: it is soft canvas), 0 to 3 a WARN"""
    def extra(P, f): return {"dummy_clear_mm": 15.0 - dummy_penetration()[0]}
    return extra

def hug_dummy(pose, ahead=0.37, below=0.45, grip=0.24):
    """a POST HOOK: the athlete's pose (any standing motion) plus the dummy held upright against the chest in a bear hug: the dummy hangs belly to belly, its feet off the floor,
    and rides on the chest wherever the chest goes; both hands take its sides"""
    _apply(pose); P = pose_bones(); ch = P["Spine2"]; D = ch.matrix.to_3x3() @ _B["Spine2"].matrix_local.to_3x3().inverted()
    yaw = math.degrees(D.to_euler('XYZ').z); c = ch.head + D @ Vector((0, -ahead, -below))
    dm = {**START["dm"], "root": tuple(c), "rrot": (90.0, 0.0, 180.0 + yaw), "armL": (-35, 0, 0), "armR": (-35, 0, 0), "foreL": (-10, 0, 0), "foreR": (-10, 0, 0), "head": (-45, 0, 0), "torso": (-6, 0, 0), "thighL": (-40, 0, 0), "thighR": (-40, 0, 0), "shinL": (-25, 0, 0), "shinR": (-25, 0, 0)}
    out = _dm_dict(dm); _apply({**pose, **out}); P2 = pose_bones(); R = Euler((0, 0, math.radians(yaw))).to_matrix()
    for sd, sg in (("L", 1), ("R", -1)):
        pt = _near(P2, ("near", "Dm_Torso", grip, tuple(Vector(c) + R @ Vector((sg * 4.0, -1.2, 1.3 - c[2]))), 0.0, 0.07), None)
        sh = P2[f"UpperArm.{sd}"].head; out[f"Hand_IK.{sd}"] = {"at": pt, "wrot": (0, 0, -sg * 60 + yaw), "props": {"fist": 0.9}}
        out[f"Elbow_Pole.{sd}"] = {"at": tuple(sh + R @ Vector((sg * 0.45, 0.10, -0.10)))}
    return out

_AIM = {}
def aim_arm(dm, side, target, fore=(0.0, 0.0, 0.0)):
    """the shoulder rotation (x, 0, z) that points the dummy's straight arm `side` ("L" or "R") at the world point `target` (the wrist ends nearest it); `dm` = the dummy's other joints.
    Searched once and remembered: use it when a drill needs the dummy's wrist at a particular place (an armbar)"""
    key = (side, tuple(round(v, 3) for v in target), repr(sorted(dm.items())))
    if key in _AIM: return _AIM[key]
    base = {**START["dm"], **dm, f"fore{side}": fore}; best = None; tgt = Vector(target)
    def cost(x, z):
        _apply(_dm_dict({**base, f"arm{side}": (x, 0.0, z)})); P = pose_bones(); return (P[f"Dm_Forearm{side}"].tail - tgt).length
    for x in range(-30, 91, 10):
        for z in range(-180, 181, 15):
            c = cost(x, z)
            if best is None or c < best[0]: best = (c, x, z)
    _, bx, bz = best
    for step in (5, 2, 1):
        for x in (bx - step, bx, bx + step):
            for z in (bz - step, bz, bz + step):
                c = cost(x, z)
                if c < best[0]: best = (c, x, z)
        _, bx, bz = best
    _AIM[key] = (float(bx), 0.0, float(bz)); return _AIM[key]
