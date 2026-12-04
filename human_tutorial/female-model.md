# A second body (the woman) on the same animations

The Meshy model `Meshy_AI_Athletic_Female_Gym_Model_…image-to-3d-texture.glb` now rides on the **same skeleton** as the man, so every animation plays on her unchanged. Nothing in `tools/exercises/` was touched.

## The answer for the app: replace the skin, keep one set of animations
A glTF animation is a list of tracks, each aimed at a bone **by name** (`Thigh.L`, `Hips`, …). The man's and the woman's GLB files have the same 58 joints with the same names, the same hierarchy and the same rest transforms (checked by comparing the two files), so a track recorded on one drives the other. In Babylon.js you load a character, then import the animations onto it:

```js
// the woman (swap the file for human_male_character.glb to get the man)
const res = await BABYLON.SceneLoader.ImportMeshAsync("", "exports/", "human_female_character.glb", scene);
await BABYLON.SceneLoader.ImportAnimationsAsync("exports/", "human_all_animations.glb", scene, true,
        BABYLON.SceneLoaderAnimationGroupLoadingMode.NoSync);      // scene.animationGroups now holds all 117, retargeted by bone name
```
That is what `viewer/index.html?model=female` does. We checked it in Node: with the man's animation file imported onto the woman's character, all 117 animations match Blender to **0.067 mm** (`tools/verify_babylon_shared.js`).

| File | Size | What it is |
|---|---|---|
| `exports/human_all_animations.glb` | 7.9 MB | the man, the props and all 117 animations (this is the animation file for both) |
| `exports/human_male_character.glb` | 2.9 MB | the man, the props and the bench, **no animations** |
| `exports/human_female_character.glb` | 3.3 MB | the woman, the same props (the grappling dummy included), **no animations** |
| `exports/human_female_all_animations.glb` | 8.3 MB | the woman with all 117 animations inside, if you would rather ship one self-contained file per model |

Download-wise the first three are the efficient choice (7.9 + 3.3 MB once, instead of 8 MB per model). Both models name their materials `Skin` and `ClothesHairEyes` and their mesh `Body`, so the skin-tone code (`scene.getMaterialByName("Skin").albedoColor`) works for either, with no changes. The props (kettlebell, mace, dumbbells, barbell, bench) are in each character file because the animations move them by name too.

## Why the skeleton had to stay the same
Hands, feet and props in the exercises are placed at coordinates measured on this skeleton (the shoulder at z = 1.45 m, an arm 0.52 m long, a bench pad 0.475 m up). A different skeleton would put the hands off the bar and the feet through the floor. So her mesh was **fitted to the existing joints**, not the other way round.

## How she was built (`tools/build_female.py`)
1. **Import** the GLB (the importer turns Meshy's Y-up into Blender's Z-up facing −Y). 191,640 vertices, 326,000 triangles, no skeleton: the same kind of file as the man's.
2. **Fit**, baked into the vertices, by comparing slices of her mesh with the man's: feet on the floor, scaled 0.9936 so the head top matches (she is almost exactly his height, which is why this worked), shifted back 3.5 cm so the torso sits over the spine bones, the arms lowered 5.3 cm and moved back 3 to 6 cm (Meshy holds her arms higher and further forward than his), and the arms lengthened 5% so her fingertips reach the finger bones. After this her arm centre line is within 1 to 2 cm of the man's at every point.
3. **Decimate** with the man's own script (`decimate_body.py`, the same detail mask): 13,984 triangles against his 15,536.
4. **Bind and weight** with the man's own script (`bind_and_weight.py`): automatic weights, then the hands finger by finger. Every deform bone ends with vertices (including the pinkies, which got none until the arms were fitted).
5. **Textures**: `shrink_textures.py` with `BODY = "Body_F"`, `TAG = "_F"`: base 2048, normal 1024, small maps 512, as for the man.
6. **Skin split**: `split_skin.py` with `V_MIN = 0.55`. Her hair is the same orange as her skin but darker, so the man's cut-off (0.35) turned her hair into skin; at 0.55 the face, neck, arms and legs are skin and the hair, shirt and shorts are not. Only the eyes (a few faces) stay on the skin material.
7. **Clearance fix**: `female_clearance_fix.py` (see below), run once on the rest mesh before the export.
8. **Export**: `export_glb.py` with `BODY = "Body_F"`, once with and once without animations (`ANIMATE`).

Everything lives in `human_rig.blend` next to the man (`Body_F` hidden, `Skin_F` and `ClothesHairEyes_F` materials), 50 MB in all.

## Clearance against the floor (`tools/female_clearance_fix.py`, `tools/check_female_floor.py`)
Every action was run on both bodies and the lowest vertex compared. The man clears the floor everywhere; she did not:
* **Standing**: her soles were 5.4 mm below the floor in every standing exercise. The foot vertices near the ground are lifted 5.6 mm.
* **Lying on the back** (Dead Bug, Leg Raise, Sit-up, Glute Bridge, Flutter Kicks, V-Up, Crunch) and **Pike Push-up**: her skull and high ponytail reach 9 cm further back than his, so the back of her head went 34 to 87 mm into the floor, and the top-back of her head 57 mm in the Pike Push-up. The mesh behind his head line is now pulled in (the ponytail keeps 30% of its depth and lies on her back like a ribbon; squeezing it harder broke it into jagged slivers), and the back-top of the head is rounded to his profile. This changes how she looks from the side: the ponytail is flatter and her head is about 1 cm shallower at the back.

Result: in 115 of 117 actions she is within 2 mm of his lowest point. The other two: Pike Push-up (she −6.1 mm, he −3.7 mm) and Leg Press (a false alarm: that exercise is 23 cm off the floor). Run `check_female_floor.py` again after any change to her mesh.

**Arms and legs through the body could not be measured reliably** (a ray test against the skinned torso gave false hits on the man too), so those were judged by eye: incline press, cable crossover, squat and the push-ups look clean, but that is not all 117.

## Checks
* Her skinned mesh matches Blender over all 117 animations to **0.16 mm** (`verify_glb.py` with `BODY = "Body_F"`).
* Same joints, names and rest transforms as the man's file: identical.
* Her animation file imported by name in Babylon: **0.067 mm**.

## What is not done, and may need a look
* **Arm and leg clearance was checked by eye on a few poses only** (see above), in Blender's grey view. Look at her in the viewer with textures (`viewer/?model=female`): her chest, hips and thighs are not his, so an arm can touch the torso in a push-up or a hand can pass through a thigh where his did not. The 28 or so WARN lines in `check_actions.py` were measured on him only.
* The fingers share the man's finger bones; her hand has a wider spread, so a closed fist may look a little different from his.
* The viewer change is untested in a browser (the same calls were tested in Node).
* Skin colour: her default skin tone is read from her texture (`SkinTone` in `Skin_F`); the tone list in the viewer works on her too.
