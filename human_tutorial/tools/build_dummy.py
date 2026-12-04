"""build_dummy.py - Step 21: a grappling dummy, a jointed mannequin the exercises can move, for the partner drills.

Run in Blender after build_gym_props.py / build_prop_rig.py:   exec(open(".../build_dummy.py").read(), {})        Safe to re-run: it replaces what it made.

The dummy is a prop with 11 bones in the same rig, so one action moves the athlete AND the dummy and nothing needs a second armature:

    Dummy (the pelvis, the root: moved with "at" and turned with "rot")
      Dm_Torso -- Dm_Head
      Dm_ArmL, Dm_ForearmL, Dm_ArmR, Dm_ForearmR          (shoulder and elbow)
      Dm_ThighL, Dm_ShinL, Dm_ThighR, Dm_ShinR            (hip and knee)

Named without .L / .R on purpose: anim_core mirrors every ".L" entry to ".R" (x flips, y and z of "rot" change sign), which is right for the athlete
and wrong for a dummy whose two sides are posed independently.

At rest it lies on its back on the floor, 1.2 m to the athlete's left, head toward +y, 1.7 m long, arms along the sides:
    pelvis (1.2, 0.0, 0.11); the shoulders 0.22 m either side of the torso at y 0.52; the hips 0.09 m either side at y 0.
Each part is a rigid ellipsoid mesh parented to its bone, like the kettlebell (no skin weights, so the athlete's skin is untouched).
Like the other props, the bones are deform bones only while exporting (export_glb.py).
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix

rig = bpy.data.objects["Rig"]; arm = rig.data
DX = 1.2
# name: (parent, head, tail, radii across (x, z), centre offset along the bone as a fraction of its length, the part's half length)
Z = {"trunk": 0.11, "arm": 0.065, "leg": 0.085}
BONES = {
    "Dummy":       ("Root",     (DX, 0.00, Z["trunk"]),        (DX, 0.12, Z["trunk"])),
    "Dm_Torso":    ("Dummy",    (DX, 0.12, Z["trunk"]),        (DX, 0.58, Z["trunk"])),
    "Dm_Head":     ("Dm_Torso", (DX, 0.58, Z["trunk"]),        (DX, 0.84, Z["trunk"])),
    "Dm_ArmL":     ("Dm_Torso", (DX + 0.22, 0.52, Z["arm"]),   (DX + 0.22, 0.22, Z["arm"])),
    "Dm_ForearmL": ("Dm_ArmL",  (DX + 0.22, 0.22, Z["arm"]),   (DX + 0.22, -0.05, Z["arm"])),
    "Dm_ArmR":     ("Dm_Torso", (DX - 0.22, 0.52, Z["arm"]),   (DX - 0.22, 0.22, Z["arm"])),
    "Dm_ForearmR": ("Dm_ArmR",  (DX - 0.22, 0.22, Z["arm"]),   (DX - 0.22, -0.05, Z["arm"])),
    "Dm_ThighL":   ("Dummy",    (DX + 0.09, 0.00, Z["leg"]),   (DX + 0.09, -0.43, Z["leg"])),
    "Dm_ShinL":    ("Dm_ThighL", (DX + 0.09, -0.43, Z["leg"]), (DX + 0.09, -0.86, Z["leg"])),
    "Dm_ThighR":   ("Dummy",    (DX - 0.09, 0.00, Z["leg"]),   (DX - 0.09, -0.43, Z["leg"])),
    "Dm_ShinR":    ("Dm_ThighR", (DX - 0.09, -0.43, Z["leg"]), (DX - 0.09, -0.86, Z["leg"])),
}
# the mesh of each bone: (centre y, half length, half width x, half thickness z) around the bone's own centre line
PARTS = {
    "Dummy":       (0.04, 0.14, 0.175, 0.105),
    "Dm_Torso":    (0.36, 0.27, 0.20, 0.105),
    "Dm_Head":     (0.72, 0.145, 0.095, 0.10),
    "Dm_ArmL":     (0.37, 0.17, 0.055, 0.055),   "Dm_ForearmL": (0.085, 0.165, 0.048, 0.048),
    "Dm_ArmR":     (0.37, 0.17, 0.055, 0.055),   "Dm_ForearmR": (0.085, 0.165, 0.048, 0.048),
    "Dm_ThighL":   (-0.215, 0.235, 0.085, 0.085), "Dm_ShinL":   (-0.645, 0.235, 0.065, 0.065),
    "Dm_ThighR":   (-0.215, 0.235, 0.085, 0.085), "Dm_ShinR":   (-0.645, 0.235, 0.065, 0.065),
}

if rig.animation_data: rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.location = (0, 0, 0); pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
bpy.context.view_layer.update()

# ---------------------------------------------------------------- the bones
for n in BONES:
    o = bpy.data.objects.get(n)
    if o: m = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(m) if m.users == 0 else None
bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
for n in BONES:
    if n in arm.edit_bones: arm.edit_bones.remove(arm.edit_bones[n])
for n, (parent, head, tail) in BONES.items():
    b = arm.edit_bones.new(n); b.head = head; b.tail = tail; b.roll = 0.0; b.parent = arm.edit_bones[parent]; b.use_connect = False; b.use_deform = False
bpy.ops.object.mode_set(mode='OBJECT')
ctrl = arm.collections_all.get("Controls")
for n in BONES:
    if ctrl: ctrl.assign(arm.bones[n])
bpy.context.view_layer.update()

# ---------------------------------------------------------------- the meshes
mat = bpy.data.materials.get("Mat_Dummy") or bpy.data.materials.new("Mat_Dummy")
mat.use_nodes = True; bsdf = mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.10, 0.22, 0.45, 1); bsdf.inputs["Roughness"].default_value = 0.8; bsdf.inputs["Metallic"].default_value = 0.0
coll = bpy.data.collections.get("Props") or bpy.data.collections.new("Props")
if coll.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(coll)
for n, (cy, hl, hx, hz) in PARTS.items():
    head = Vector(BONES[n][1]); tail = Vector(BONES[n][2])
    centre = Vector((head.x, cy, head.z))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * hx, v.co.z * hl, -v.co.y * hz)) + centre         # the sphere's poles (z) point along the body's y
    me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(n, me); ob.data.materials.append(mat); coll.objects.link(ob)
    ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = n; ob.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    ob.matrix_parent_inverse = (rig.matrix_world @ rig.pose.bones[n].matrix @ Matrix.Translation((0, rig.data.bones[n].length, 0))).inverted()
bpy.context.view_layer.update()
print("dummy:", len(BONES), "bones and meshes;", "pelvis at", tuple(rig.data.bones["Dummy"].head_local))
