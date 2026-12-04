# Partner drills: the grappling dummy

All sixteen of the app's partner exercises are built: **Leg Pummeling** (solo, no dummy) and fifteen dummy drills. The first eight (Guard Pass, Knee Slide Pass, Side Control Transition, Mount Transition, Ground-and-Pound Posture, Bear Hug Squat, Drag and Carry) were tuned until they pass the checks; the last eight (**Armbar, Triangle Setup, Rear Naked Choke, Back Take, Takedown Shot, Fireman's Carry, Sprawl and Reshoot, Guard Pull Burpee**) are **first versions**: they move correctly from one position to the next and pass reach, floor, loop, limits and order, but several still overlap the dummy by up to 5 to 10 cm at their worst frames and stretch the skin (see the end).

## The dummy is a prop, not a second rig
The plan was a second figure. It turned out simpler to make the dummy a **prop with 11 bones in the same armature**, built by `tools/build_dummy.py`:

```
Dummy (the pelvis, the root)  ->  Dm_Torso -> Dm_Head,  Dm_ArmL -> Dm_ForearmL,  Dm_ArmR -> Dm_ForearmR,
                                  Dm_ThighL -> Dm_ShinL,  Dm_ThighR -> Dm_ShinR
```

Each part is a rigid ellipsoid mesh parented to its bone, like the kettlebell, so one action moves the athlete and the dummy together and the export, the checks and the order test need nothing new. It is 1.7 m long and lies on its back 1.2 m to the athlete's left at rest. The bones are named without `.L` / `.R` because `anim_core` mirrors every `.L` entry, which is right for the athlete and wrong for a limp dummy whose two sides are posed independently. They are deform bones only while exporting, like the other props.

How its joints turn (bone axes, from the rest pose lying on its back): a limb's **X lifts it** (hip or shoulder flexion; the knee and elbow flex with a negative X for the shin and a positive X for the forearm), **Z swings it to the side** (about the vertical when the limb is flat), and **Y is the twist along the bone**: for a limb that points along -y, Y turns it the opposite way to what you would guess (a vertical leg tips to the side with a *negative* Y for the dummy's left leg after the dummy is turned 180 degrees). The root `rrot` is about the world axes through the pelvis.

## The engine (`tools/exercises/grapple.py`)
A drill is a list of **keys** `(t, changes)`, `t` running 0 to 1; each key says only what changes from the one before. Everything is in world metres and degrees: the dummy's root and joints, the athlete's pelvis, the orientation of pelvis, chest and head, and the targets for hands, feet, knees and elbows (the full list is at the top of `grapple.py`). The text file for a drill is three lines that call `grapple_pose(drill, t)` every frame; the keys live in `tools/exercises/grapple_drills.py`. The engine is what makes it fast to write:

* **Attachments.** A hand or foot target can be `("dm", bone, offset)` (a point carried by a dummy bone) or `("near", bone, along, toward, sideways, margin)` (a point on the *surface* of a dummy part facing the athlete, or "up"). It is resolved on every frame, so a hand on the dummy's collar stays on its collar however the dummy is pulled. Both ends of the dummy are posed first, then the athlete.
* **Lean.** `chest_rot = (None, ry, rz)` makes the engine find the forward lean at which both hands reach their targets, closest to a preferred lean.
* **Reach clamp.** A hand target the arm cannot reach is pulled back to the reach limit (and out to a minimum) so the arm stays valid; the hand is as near as it can be. The distance is reported as the *gap*.
* **Floor and dummy.** Each foot is lifted out of the floor, the pelvis is raised until the body is out of the dummy (under 3 mm) and off the floor, and knees that would go through the floor are turned up, in proportion to how deep they are.
* **`pingpong`** makes a drill that goes there and comes back the same way, with a rest at the far end, so the first and last pose are the same.
* **Positions** that several drills share are functions in `grapple_drills.py`: `side_control`, `mount`, `knee_on_belly`, `kneel_beside`, `kneeling` (the legs of a kneel from where the pelvis is), `bear_hug`, and `rotate_about` swings a whole position about a point (the north-south turn).

The check `dummy_clear_mm` (in `check_actions.py`) is 15 minus how far the athlete's body (hands excluded) is inside the dummy: a PASS allows 12 mm of overlap, which is soft canvas.

## What was found on the way (so the next drill does not repeat it)
* A foot between two keys goes through the floor when the foot turns from flat to toes-back (the rotation interpolates through the floor): `ground` lifts it, and key a drill **every frame** (the action's own interpolation between keys is not what was checked).
* Knees: a leg with the hips low and the foot far back has its knee bulge **down**, through the floor. Put the feet where the shin can lie flat: `kneeling()` does the arithmetic (the thigh is 0.45 m, the shin 0.42 m).
* A foot flat on the floor with the instep down and the toes back is a rotation of 160 degrees about x with the ankle 5.4 cm up (`TOES_BACK`, `TOES_BACK_Z`; found by scanning).
* A wrist closer than 22 cm to the shoulder would need the elbow bent past its limit; a hand held at the face has to be moved out.

## Checks (`python3 -I tools/check_actions.py`)
All eight pass reach, floor, loop, limits, order and dummy clearance. **Skin stretch** is a WARN on Guard Pass, Side Control Transition and the two others at the pose of side control, and a **FAIL** (over x4) on Knee Slide Pass and Mount Transition for a few frames near side control: the crotch skin stretches when the legs spread behind the pelvis. Side control as built stretches x3.6 to x3.8 on its own. Left for the clean-up.

## First versions: what to improve
* `check_actions.py` marks **dummy clearance FAIL** on all eight and **skin FAIL** on Armbar, Triangle Setup, Rear Naked Choke, Back Take and Sprawl and Reshoot (a WARN on Takedown Shot and Guard Pull Burpee). The overlaps are the athlete's thigh, forearm or head into the dummy's ellipsoids at holds where the two bodies are meant to touch (the legs round the dummy in the triangle, the head at the dummy's belly in the shot). The engine's `avoid` pushes limbs out of the dummy, but it works on knee and elbow poles and the pelvis only.
* **Hands**: in several drills the hand is pulled back to the arm's reach (the *gap*: up to 15 to 40 cm at the worst frames, for instance on the armbar and the guard pull while the athlete falls back), so the hand is near the dummy but not on it.
* The **armbar** finish and the **triangle** are rough: the legs are placed by hand and `avoid`. The armbar is a reclined finish across the dummy's chest with its arm drawn to the chest, not a locked armbar.
* **Drag and Carry** is the carry, in place; the drag along the floor is not shown.
* All of this was done on the man; none of it has been looked at on the woman.

[Contents](README.md)
