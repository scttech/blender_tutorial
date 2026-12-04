"""check_female_floor.py - run every action on both bodies and compare the lowest vertex with the floor. Run inside Blender: exec(open(...).read(), {}).

The man passes the floor check in every action, so the woman is held to the same: wherever she is more than 2 mm lower than he is, her mesh is
reaching somewhere his does not (the ponytail and the back of her head on the lying exercises, her soles when standing). Prints those actions;
nothing printed under 'worse' means she clears the floor as well as he does. (Arms through the torso cannot be tested this way: look at the poses.)
Samples 14 frames per action. Leaves the scene with the man shown, the woman hidden and no action."""
import bpy
rig = bpy.data.objects["Rig"]; scene = bpy.context.scene; names = ("Body", "Body_F"); low = {n: {} for n in names}
for n in names: bpy.data.objects[n].hide_set(False)
for a in sorted(bpy.data.actions, key=lambda a: a.name):
    rig.animation_data.action = a; f0, f1 = int(a.frame_start), int(a.frame_end)
    for n in names:
        z = 9.0
        for k in range(14):
            scene.frame_set(int(round(f0 + (f1 - f0) * k / 13)))
            m = bpy.data.objects[n].evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); z = min(z, min(v.co.z for v in m.vertices))
        low[n][a.name] = z * 1000
rig.animation_data.action = None; scene.frame_set(1); bpy.data.objects["Body_F"].hide_set(True)
worse = [(low["Body_F"][k] - low["Body"][k], k) for k in low["Body"] if low["Body_F"][k] < low["Body"][k] - 2]
print(f"{len(low['Body'])} actions; she is more than 2 mm lower than he is in {len(worse)}:")
for d, k in sorted(worse): print(f"  {k:26s} she {low['Body_F'][k]:7.1f} mm   he {low['Body'][k]:7.1f} mm")
