"""female_clearance_fix.py - small shape corrections to Body_F so she clears the floor the way the man does.

Run it once in Blender after build_female.py (the armature at its rest pose). Found by scanning every action on both bodies:

  * her soles sat 5.4 mm below the floor in every standing pose  -> the foot/toe vertices near the ground are lifted
  * her skull + high ponytail reach 9 cm further back than his (y 0.20 against 0.11), so on every lying-on-the-back exercise
    (Dead Bug, Leg Raise, Sit-up, Glute Bridge, Flutter Kicks, V-Up, Crunch) the back of her head went 34-87 mm into the floor
                                                                 -> everything behind the man's head line is flattened toward it

The face points to -y, so "back" is +y.  The corrections are done on the rest mesh, so every animation gets them for free.
"""
import bpy, numpy as np

BODY = globals().get("BODY", "Body_F")
HEAD_BACK_Y = 0.075        # behind this line the back of the head / ponytail root is compressed (his head reaches y 0.113 with the hair)
UPPER_BACK_Y = 0.120       # lower down, the ponytail is tucked to about the man's back (y 0.15)
K_HEAD = 0.25              # how much of the distance behind that line is kept at the head ...
K_TAIL = 0.30              # ... and along the tail (squeezing the tail harder turns it into jagged slivers)
CROWN_ROUND = 9.8          # drop of the crown = this * (distance behind y 0.03)^2
SOLE_LIFT = 0.0056         # m, a little more than the 5.4 mm the sole sank
FADE = 0.045               # the lift fades out over this height above the floor

o = bpy.data.objects[BODY]
if o.get("clearance_fixed"):
    raise SystemExit("already applied to " + BODY)
vg = [g.name for g in o.vertex_groups]
me = o.data
V = np.array([tuple(v.co) for v in me.vertices])
dom = np.array([vg[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in me.vertices])

# 1. back of the head and ponytail
t = np.clip((V[:, 2] - 1.50) / 0.10, 0, 1)                     # 0 at shoulder height (z 1.50) ... 1 at the head (z 1.60 and up)
y0 = UPPER_BACK_Y + (HEAD_BACK_Y - UPPER_BACK_Y) * t
hair_zone = V[:, 2] > 1.33
head_w = np.isin(np.array([d.split(".")[0] for d in dom]), ["Head", "Neck"])      # only what moves with the head: not her back, shoulders or clothes
behind = hair_zone & head_w & (V[:, 1] > y0)
K = K_TAIL + (K_HEAD - K_TAIL) * t
V[behind, 1] = y0[behind] + (V[behind, 1] - y0[behind]) * K[behind]

# 1b. her crown stays flat towards the back where his rounds off (his top falls from z 1.887 at y 0.03 to 1.839 at y 0.10): when the head is
#     upside down (Pike Push-up, Glute Bridge) that back-top corner is what touches the floor, so it is rounded to his profile
w = np.clip((V[:, 2] - 1.65) / 0.10, 0, 1) * head_w
V[:, 2] -= w * CROWN_ROUND * np.maximum(0, V[:, 1] - 0.03) ** 2

# 2. soles
foot = np.isin(np.array([d.split(".")[0] for d in dom]), ["Foot", "Toes"])
lift = SOLE_LIFT * np.clip((0.04 - V[:, 2]) / FADE, 0, 1)
V[foot, 2] += lift[foot]

for v, p in zip(me.vertices, V): v.co = p.tolist()
me.update(); o["clearance_fixed"] = True
print(f"{BODY}: {int(behind.sum())} vertices pulled in at the back, {int((foot & (lift > 0)).sum())} foot vertices lifted, lowest z now {V[:, 2].min() * 1000:.1f} mm")
