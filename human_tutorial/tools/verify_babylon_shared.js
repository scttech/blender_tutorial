// verify_babylon_shared.js - the female model with the MAN'S animations: load a character GLB (no animations), then import the animations from another GLB onto it (Babylon matches them to the
// bones by name), play each one at three frames and compare the skinned vertices with Blender's.
//   NODE_PATH=<dir>/node_modules node verify_babylon_shared.js human_female_character.glb human_all_animations.glb /tmp/glb_reference_female.json
const BABYLON = require("babylonjs"); require("babylonjs-loaders");
const fs = require("fs");
const uri = p => "data:application/octet-stream;base64," + fs.readFileSync(p).toString("base64");
const ref = JSON.parse(fs.readFileSync(process.argv[4]));
(async () => {
  const engine = new BABYLON.NullEngine(); const scene = new BABYLON.Scene(engine); new BABYLON.FreeCamera("c", new BABYLON.Vector3(0,0,-5), scene);
  BABYLON.SceneLoader.OnPluginActivatedObservable.add(p => { if (p.name === "gltf") p.coordinateSystemMode = 1; });
  const res = await BABYLON.SceneLoader.ImportMeshAsync("", "", uri(process.argv[2]), scene, null, ".glb");
  console.log("character: meshes", res.meshes.length, "bones", res.skeletons[0].bones.length, "animationGroups", res.animationGroups.length, "| scene groups before:", scene.animationGroups.length);
  await BABYLON.SceneLoader.ImportAnimationsAsync("", uri(process.argv[3]), scene, true, BABYLON.SceneLoaderAnimationGroupLoadingMode.NoSync, null, null, null, ".glb");
  const groups = scene.animationGroups; console.log("animation groups after the import:", groups.length, "| meshes in scene:", scene.meshes.length, "skeletons:", scene.skeletons.length);
  const bodies = res.meshes.filter(m => m.skeleton && m.getTotalVertices() > 500); const body = bodies[0];
  for (const g of groups) g.stop();
  const FPS = 30; let all = 0, worstName = "", checked = 0;
  for (const g of groups) {
    if (!ref[g.name]) continue; let worst = 0;
    for (const fs_ of Object.keys(ref[g.name])) {
      const f = +fs_, t = f / FPS; g.start(false, 1.0, g.from, g.to); g.goToFrame(t * 60); scene.render(); body.skeleton.prepare(true);
      let w = 0, off = 0; const R = ref[g.name][fs_];
      for (const b of bodies) { const p = b.getPositionData(true, true), n = p.length / 3; for (let i = 0; i < n; i++) { const r = R[off + i]; w = Math.max(w, Math.hypot(p[3*i]-r[0], p[3*i+1]-r[1], p[3*i+2]-r[2])); } off += n; }
      worst = Math.max(worst, w); g.stop();
    }
    checked++; if (worst > all) { all = worst; worstName = g.name; }
  }
  console.log(`checked ${checked} animations: worst vertex error vs Blender (female, the man's animations) ${(all * 1000).toFixed(3)} mm in ${worstName}`);
  process.exit(0);
})().catch(e => { console.error("ERR", e); process.exit(1); });
