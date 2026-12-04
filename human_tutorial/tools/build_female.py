"""build_female.py - a second body (the Meshy female model) on the SAME armature, so every animation plays on her unchanged.

    exec(open(".../build_female.py").read(), {})          run in Blender with human_rig.blend open and the Meshy GLB path in GLB below. Safe to re-run from the import.

The rig is not touched. Her mesh is fitted to the rig's joints instead (a rig can only be shared if the joints are where its bones are):
  1. import the GLB (Y-up -> Blender's Z-up facing -Y happens in the importer), name it Female_HighPoly and hide it
  2. FIT (measured against the man's mesh by comparing slices), baked into the vertices: feet on the floor, scaled so the head top matches the man's, shifted back 3.5 cm so the torso sits over the spine bones (she stands a little forward of him), and the
     arms (|x| > 0.30) lengthened by a few percent so her fingertips reach where the finger bones end
  3. decimate to about the man's triangle count with the SAME mask as the man (tools/decimate_body.py is run with her names), giving Body_F
Binding, weights, the skin split and the export follow (see female-model.md).
"""
import bpy, bmesh, math, numpy as np

HOME = "/Users/chris/blender_tutorial/human_tutorial"
GLB = globals().get("GLB", "/Users/chris/Downloads/Meshy_AI_Athletic_Female_Gym_Model_20261202_image-to-3d-texture.glb")
DY = 0.035                     # metres: shift the whole body back (+y)
ARM_DZ, ARM_DY1, ARM_DY2 = 0.053, 0.03, 0.03   # the arm correction: down, back, and back again at the hand
ARM_START, ARM_TIP = 0.30, 0.945      # beyond |x| = ARM_START the arm is stretched so that the fingertips reach ARM_TIP

# 1. import ---------------------------------------------------------------------------------------------
old = bpy.data.objects.get("Female_HighPoly")
if old is None:
    before = set(bpy.data.objects.keys()); bpy.ops.import_scene.gltf(filepath=GLB)
    new = [o for o in bpy.data.objects if o.name not in before and o.type == 'MESH']; assert len(new) == 1, new
    ob = new[0]; ob.name = ob.data.name = "Female_HighPoly"
    for c in list(ob.users_collection): c.objects.unlink(ob)
    bpy.data.collections["Collection"].objects.link(ob)
    # 2. fit ------------------------------------------------------------------------------------------
    me = ob.data; n = len(me.vertices); a = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", a); a = a.reshape(-1, 3)
    M = np.array(ob.matrix_world); a = a @ M[:3, :3].T + M[:3, 3]; ob.matrix_world.identity()
    ref = bpy.data.objects["Body_HighPoly"]; rz = max(v.co.z for v in ref.data.vertices)
    a[:, 2] -= a[:, 2].min(); s = rz / a[:, 2].max(); a *= s; a[:, 1] += DY
    tip = np.abs(a[:, 0]).max(); k = (ARM_TIP - ARM_START) / (tip - ARM_START); ax = np.abs(a[:, 0])
    a[:, 0] = np.where(ax > ARM_START, np.sign(a[:, 0]) * (ARM_START + (ax - ARM_START) * k), a[:, 0])
    # her arms are held 5 cm higher and 2 to 6 cm further forward than the man's (his hands are at z 1.435, hers at 1.49): bring them to the bone line, fading in from the shoulder to the wrist
    ax = np.abs(a[:, 0]); sm = lambda t: t * t * (3 - 2 * np.clip(t, 0, 1)) * (np.clip(t, 0, 1) ** 0 if False else 1)
    t1 = np.clip((ax - 0.15) / 0.40, 0, 1); t1 = t1 * t1 * (3 - 2 * t1); t2 = np.clip((ax - 0.55) / 0.25, 0, 1); t2 = t2 * t2 * (3 - 2 * t2)
    a[:, 2] -= ARM_DZ * t1; a[:, 1] += ARM_DY1 * t1 + ARM_DY2 * t2
    me.vertices.foreach_set("co", a.astype(np.float32).ravel()); me.update()
    print(f"fit: scale {s:.4f}, arms x{k:.3f}, height {a[:, 2].max():.3f}, fingertips {np.abs(a[:, 0]).max():.3f}")
ob = bpy.data.objects["Female_HighPoly"]; ob.hide_set(True)

# 3. decimate with the man's script, her names ----------------------------------------------------------
tris = len(ob.data.polygons); male_tris = len(bpy.data.objects["Body"].data.polygons)
src = open(f"{HOME}/tools/decimate_body.py").read().replace('"Body_HighPoly"', '"Female_HighPoly"').replace('"Body"', '"Body_F"')
src = src.replace("RATIO = 0.09", f"RATIO = {male_tris / tris * 0.9:.4f}")
exec(src, {"__name__": "decimate"})
print("Body_F tris", len(bpy.data.objects["Body_F"].data.polygons), "(the man's Body:", male_tris, ")")
