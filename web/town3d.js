/* Hollow Hearth — the isometric town (Babylon.js).
   A pure view: it builds the procedurally generated valley from the engine's
   place coordinates and lanes, and animates the folk the player can SEE (the
   engine applies fog-of-war before anything reaches us). It never decides
   anything; clicks are handed back to app.js, which turns them into the same
   commands the text game uses.

   Art: KayKit Medieval Hexagon, Halloween Bits and Adventurers (CC0, Kay Lousberg).
*/
(function () {
  "use strict";
  const B = window.BABYLON;
  const S = 7;                      // world units per engine unit
  const WALK_SPEED = 10;            // world units / second when animating a walk
  const CHAR_MODELS = ["rogue", "rogue_hooded", "mage", "barbarian"];

  const T = {
    engine: null, scene: null, camera: null, shadow: null,
    town: null,                     // AssetContainer: buildings & props
    chars: {},                      // name -> AssetContainer
    placeNodes: {},                 // place name -> root TransformNode
    places: {},                     // place name -> {x,z,kind,radius}
    roads: [],                      // [[a,b], ...] place names
    adj: {},                        // road adjacency
    folk: {},                       // rid -> actor
    me: null,                       // the player's actor
    built: false,
    cb: { place() {}, person() {}, hover() {} },
    view: null,
    camTarget: new B.Vector3(0, 0, 0),
    follow: true,
    hourShown: -1,
  };
  window.Town3D = T;

  /* ------------------------------------------------------------ helpers */
  function hash(str) {
    let h = 2166136261;
    for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); }
    return h >>> 0;
  }
  function rng(seed) {             // mulberry32: deterministic scatter per town
    let a = seed >>> 0;
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  const wx = (x) => x * S;
  const wz = (y) => -y * S;         // engine +y is "north" = away from the camera

  function setMeta(node, meta) {
    node.metadata = meta;
    node.getChildMeshes(false).forEach((m) => { m.metadata = meta; m.isPickable = true; });
  }
  function findMeta(mesh) {
    let n = mesh;
    while (n) { if (n.metadata && n.metadata.kind) return n.metadata; n = n.parent; }
    return null;
  }

  /* ------------------------------------------------------------- set-up */
  T.init = function (canvas, callbacks) {
    Object.assign(T.cb, callbacks || {});
    const engine = new B.Engine(canvas, true, { stencil: true, preserveDrawingBuffer: true }, true);
    const scene = new B.Scene(engine);
    scene.useRightHandedSystem = true;
    scene.setRenderingAutoClearDepthStencil(1, true, true, false);   // group 1 (you) draws over the town
    scene.clearColor = new B.Color4(0.55, 0.68, 0.74, 1);
    scene.ambientColor = new B.Color3(0.3, 0.3, 0.3);
    scene.fogMode = B.Scene.FOGMODE_LINEAR;
    scene.fogStart = 140; scene.fogEnd = 260;
    scene.fogColor = new B.Color3(0.55, 0.68, 0.74);
    T.engine = engine; T.scene = scene;

    // the iso camera: orthographic, fixed pitch, yaw in 90° steps
    const cam = new B.ArcRotateCamera("cam", -Math.PI / 4, 0.98, 120, B.Vector3.Zero(), scene);
    cam.mode = B.Camera.ORTHOGRAPHIC_CAMERA;
    cam.minZ = -500; cam.maxZ = 1000;
    cam.inputs.clear();               // we drive it ourselves
    T.camera = cam; T.zoom = 30; T.yaw = -Math.PI / 4; T.yawGoal = T.yaw;
    fitOrtho();

    const hemi = new B.HemisphericLight("hemi", new B.Vector3(0.2, 1, 0.1), scene);
    hemi.intensity = 0.6;
    hemi.groundColor = new B.Color3(0.35, 0.32, 0.3);
    const sun = new B.DirectionalLight("sun", new B.Vector3(-0.6, -1, -0.35), scene);
    sun.position = new B.Vector3(60, 120, 40);
    sun.intensity = 1.0;
    T.hemi = hemi; T.sun = sun;
    const sg = new B.ShadowGenerator(2048, sun);
    sg.usePercentageCloserFiltering = true;
    sg.bias = 0.002; sg.normalBias = 0.02;
    sg.darkness = 0.35;
    T.shadow = sg;

    engine.runRenderLoop(() => { tick(engine.getDeltaTime() / 1000); scene.render(); });
    window.addEventListener("resize", () => { engine.resize(); fitOrtho(); });
    bindInput(canvas);
  };

  function fitOrtho() {
    const c = T.camera, e = T.engine;
    const ar = e.getRenderWidth() / Math.max(1, e.getRenderHeight());
    c.orthoTop = T.zoom; c.orthoBottom = -T.zoom;
    c.orthoLeft = -T.zoom * ar; c.orthoRight = T.zoom * ar;
  }

  T.load = async function (onProgress) {
    const scene = T.scene;
    const load = (url) => B.LoadAssetContainerAsync(url, scene);
    let done = 0;
    const total = 1 + CHAR_MODELS.length;
    const step = (x) => { done++; if (onProgress) onProgress(done / total); return x; };
    const jobs = [load("assets/town.glb").then(step)]
      .concat(CHAR_MODELS.map((m) => load(`assets/chars/${m}.glb`).then(step)));
    const [town, ...chars] = await Promise.all(jobs);
    T.town = town;
    // the source models live in the scene far below the valley, so instances
    // of them can render; nobody ever sees the originals.
    town.addAllToScene();
    const root = town.meshes.find((m) => m.name === "__root__");
    if (root) { root.position.y = -1000; root.setEnabled(true); }
    town.meshes.forEach((m) => { m.isPickable = false; m.alwaysSelectAsActiveMesh = false; });
    CHAR_MODELS.forEach((m, i) => { T.chars[m] = chars[i]; });
  };

  /* -------------------------------------------------------- model kit */
  function modelNode(key) {
    return T.town.transformNodes.find((n) => n.name === key)
      || T.town.meshes.find((n) => n.name === key);
  }
  // place a copy of a kit model; size = target footprint (largest of x/z)
  function spawn(key, x, z, opts) {
    opts = opts || {};
    const src = modelNode(key);
    if (!src) { console.warn("missing model", key); return null; }
    const holder = new B.TransformNode(key + "@", T.scene);
    holder.parent = T.townRoot;
    const inst = src.instantiateHierarchy(holder, { doNotInstantiate: false });
    inst.position.set(0, 0, 0);
    // normalise to the wanted footprint, base on the ground
    const { min, max } = holder.getHierarchyBoundingVectors(true);
    const span = Math.max(max.x - min.x, max.z - min.z) || 1;
    const k = opts.size ? opts.size / span : (opts.scale || 1);
    holder.scaling.setAll(k);
    holder.position.set(x, 0, z);
    holder.computeWorldMatrix(true);
    const bb = holder.getHierarchyBoundingVectors(true);
    holder.position.y = -bb.min.y + (opts.lift || 0);
    holder.position.x += x - (bb.min.x + bb.max.x) / 2;
    holder.position.z += z - (bb.min.z + bb.max.z) / 2;
    if (opts.rot !== undefined) {
      // rotate about the footprint centre
      holder.rotation.y = opts.rot;
      holder.computeWorldMatrix(true);
      const b2 = holder.getHierarchyBoundingVectors(true);
      holder.position.x += x - (b2.min.x + b2.max.x) / 2;
      holder.position.z += z - (b2.min.z + b2.max.z) / 2;
    }
    holder.getChildMeshes(false).forEach((m) => {
      m.receiveShadows = true;
      if (opts.shadow !== false) T.shadow.addShadowCaster(m, false);
      m.isPickable = !!opts.pick;
    });
    return holder;
  }

  // which models dress which place (by engine name, falling back on kind)
  const DRESS = {
    "the Market Square": [["market", 6.5], ["well", 2.2, 4, 3], ["crate_A_big", 1, -4, 3],
      ["barrel", 0.8, -3.2, 3.8], ["sack", 0.8, -4.6, 2], ["wheelbarrow", 1.4, 3.6, -3.2]],
    "the Tavern": [["tavern", 6], ["barrel", 0.8, 3.2, 2.6], ["barrel", 0.8, 3.9, 2.0], ["hw_bench", 1.8, -3.4, 2.8]],
    "the Church": [["church", 6.5]],
    "the Churchyard": "churchyard",
    "the General Store": [["home_B_green", 5], ["crate_A_big", 1, 2.8, 2.5], ["crate_B_small", 0.7, 3.4, 1.6], ["sack", 0.8, 2.4, 3.3]],
    "the Post Office": [["home_A_red", 4.6], ["flag_red", 1.2, 2.6, 2.2], ["crate_open", 0.8, -2.6, 2.4]],
    "the Surgery": [["home_B_blue", 4.6], ["bucket_water", 0.6, 2.4, 2.2]],
    "the Smithy": [["blacksmith", 5.5], ["resource_lumber", 1.4, 3.4, 2.6]],
    "the Schoolhouse": [["home_B_yellow", 5.2], ["hw_bench", 1.8, 3.2, 3], ["fence_wood", 2.4, -3, 3]],
    "the Bakery": [["home_A_yellow", 4.6], ["sack", 0.8, 2.6, 2.2], ["sack", 0.8, 3.2, 2.8]],
    "the Mill": [["watermill", 6]],
    "the Draper's": [["home_B_red", 4.6], ["tent", 2.4, 3.2, 1.4]],
    "the Watch House": [["tower", 4.2], ["hw_lantern_standing", 0.9, 2.4, 2.2]],
    "the Fields": "fields",
    "the old bridge": "bridge",
    "the millpond": "pond",
    "the crossroads": [["hw_post_lantern", 1.0, 1.2, 1.2], ["hw_plaque", 1.0, -1.2, 1.3], ["rock_single_A", 1.2, 2.2, -1.6]],
  };
  const HOMES = ["home_A_blue", "home_B_blue", "home_A_red", "home_B_red",
    "home_A_green", "home_B_green", "home_A_yellow", "home_B_yellow"];

  function faceAngle(name) {
    // turn a building's front towards the lane it hangs off
    const n = (T.adj[name] || [])[0];
    const p = T.places[name];
    if (!n || !p) return 0;
    const q = T.places[n];
    return Math.atan2(q.x - p.x, q.z - p.z);
  }

  function dressPlace(pl) {
    const x = wx(pl.x), z = wz(pl.y);
    const root = new B.TransformNode("place:" + pl.name, T.scene);
    root.parent = T.townRoot;
    const meta = { kind: "place", name: pl.name, pkind: pl.kind };
    const rot = faceAngle(pl.name);
    const cs = Math.cos(rot), sn = Math.sin(rot);
    const local = (dx, dz) => [x + dx * cs + dz * sn, z - dx * sn + dz * cs];
    let radius = 3;
    const add = (key, size, dx, dz, extra) => {
      const [px, pz] = local(dx || 0, dz || 0);
      const h = spawn(key, px, pz, Object.assign({ size, rot, pick: true }, extra || {}));
      if (h) { h.parent = root; }
      return h;
    };
    let plan = DRESS[pl.name];
    if (!plan && pl.kind === "home") {
      const key = HOMES[hash(pl.name) % HOMES.length];
      plan = [[key, 4.0]];
      const r = rng(hash(pl.name));
      if (r() < 0.6) plan.push(["fence_wood", 2.2, 2.6, 2.6]);
      if (r() < 0.5) plan.push([r() < 0.5 ? "barrel" : "bucket_water", 0.7, -2.4, 2.2]);
      radius = 2.8;
    }
    if (plan === "churchyard") {
      const r = rng(hash(pl.name));
      for (let i = 0; i < 4; i++) for (let j = 0; j < 3; j++) {
        const k = ["hw_gravestone", "hw_grave_A", "hw_gravemarker_A", "hw_grave_B", "hw_gravemarker_B"][Math.floor(r() * 5)];
        add(k, 0.9, -3 + i * 2, -2 + j * 2);
      }
      add("hw_tree_dead_large", 3, 4.2, -2.5);
      add("hw_shrine", 1.4, 4, 2.4);
      for (let i = 0; i < 4; i++) add("hw_fence", 2, -3.5 + i * 2.2, -4);
      radius = 3.5;
    } else if (plan === "fields") {
      for (let i = 0; i < 3; i++) for (let j = 0; j < 2; j++) add("grain", 3, -4 + i * 3.6, -3 + j * 3.6);
      add("fence_wood", 3, -5.5, 3.5); add("fence_wood_gate", 3, -2.5, 3.5);
      add("wheelbarrow", 1.4, 3.8, 3.2);
      radius = 4;
    } else if (plan === "bridge") {
      // a stream runs under the old bridge
      const w = B.MeshBuilder.CreateGround("stream:" + pl.name, { width: 3.2, height: 46 }, T.scene);
      w.material = T.waterMat; w.position.set(x, 0.03, z); w.rotation.y = rot;
      w.receiveShadows = true; w.parent = root;
      add("bridge", 4.6, 0, 0, { rot: rot + Math.PI / 2 });
      add("waterplant_A", 0.8, 1.2, 5); add("rock_single_C", 1, -1.5, -6);
      radius = 3;
    } else if (plan === "pond") {
      const w = B.MeshBuilder.CreateDisc("pond:" + pl.name, { radius: 4.6, tessellation: 28 }, T.scene);
      w.rotation.x = Math.PI / 2; w.material = T.waterMat; w.position.set(x, 0.04, z);
      w.receiveShadows = true; w.parent = root;
      add("waterlily_A", 0.9, 1.5, 1); add("waterlily_B", 0.9, -2, -1.3);
      add("waterplant_A", 0.9, 4.4, 1.2); add("rock_single_E", 1.1, -4.6, 1.5);
      radius = 5;
    } else if (Array.isArray(plan)) {
      plan.forEach(([key, size, dx, dz]) => add(key, size, dx, dz));
      radius = Math.max(2.6, (plan[0][1] || 4) * 0.62);
    }
    // a worn patch of earth at the door — also the click target for open ground
    const pad = B.MeshBuilder.CreateDisc("pad:" + pl.name, { radius: radius + 1.2, tessellation: 24 }, T.scene);
    pad.rotation.x = Math.PI / 2; pad.position.set(x, 0.015, z);
    pad.material = pl.kind === "home" ? T.yardMat : T.dirtMat;
    pad.receiveShadows = true; pad.parent = root;
    setMeta(root, meta);
    pad.metadata = meta; pad.isPickable = true;
    T.placeNodes[pl.name] = root;
    T.places[pl.name].radius = radius;
    T.places[pl.name].face = rot;
  }

  function buildTown(sc) {
    const scene = T.scene;
    T.townRoot = new B.TransformNode("town", scene);
    T.places = {}; T.adj = {};
    sc.places.forEach((p) => { T.places[p.name] = { x: wx(p.x), z: wz(p.y), kind: p.kind, raw: p }; T.adj[p.name] = []; });
    sc.roads.forEach(([a, b]) => { T.adj[a].push(b); T.adj[b].push(a); });
    T.roads = sc.roads.slice();

    const mat = (name, r, g, b) => {
      const m = new B.StandardMaterial(name, scene);
      m.diffuseColor = new B.Color3(r, g, b); m.specularColor = new B.Color3(0.04, 0.04, 0.04);
      return m;
    };
    T.grassMat = mat("grass", 0.33, 0.5, 0.24);
    T.dirtMat = mat("dirt", 0.52, 0.42, 0.29);
    T.yardMat = mat("yard", 0.4, 0.5, 0.27);
    T.laneMat = mat("lane", 0.58, 0.48, 0.34);
    T.waterMat = mat("water", 0.32, 0.55, 0.68);
    T.waterMat.specularColor = new B.Color3(0.5, 0.5, 0.5); T.waterMat.alpha = 0.92;
    T.markMat = mat("mark", 0.95, 0.78, 0.3); T.markMat.emissiveColor = new B.Color3(0.85, 0.62, 0.2); T.markMat.disableLighting = true;

    const xs = sc.places.map((p) => wx(p.x)), zs = sc.places.map((p) => wz(p.y));
    const cx = (Math.min(...xs) + Math.max(...xs)) / 2, cz = (Math.min(...zs) + Math.max(...zs)) / 2;
    const ground = B.MeshBuilder.CreateGround("ground", { width: 420, height: 420 }, scene);
    ground.position.set(cx, 0, cz); ground.material = T.grassMat; ground.receiveShadows = true;
    ground.metadata = { kind: "ground" }; ground.parent = T.townRoot;

    // lanes
    sc.roads.forEach(([a, b]) => {
      const pa = T.places[a], pb = T.places[b];
      const dx = pb.x - pa.x, dz = pb.z - pa.z, len = Math.hypot(dx, dz);
      const lane = B.MeshBuilder.CreateGround(`lane:${a}|${b}`, { width: 1.9, height: len }, scene);
      lane.position.set((pa.x + pb.x) / 2, 0.01, (pa.z + pb.z) / 2);
      lane.rotation.y = Math.atan2(dx, dz);
      lane.material = T.laneMat; lane.receiveShadows = true; lane.isPickable = false;
      lane.parent = T.townRoot;
    });

    sc.places.forEach(dressPlace);
    scatterNature(sc, cx, cz);
    T.built = true;
  }

  function scatterNature(sc, cx, cz) {
    // trees & rocks fill the ground away from lanes and doorsteps
    const r = rng(hash(sc.places.map((p) => p.name).join("|")));
    const clear = (x, z) => {
      for (const n in T.places) {
        const p = T.places[n];
        if (Math.hypot(p.x - x, p.z - z) < (p.radius || 3) + 4) return false;
      }
      for (const [a, b] of T.roads) {
        const pa = T.places[a], pb = T.places[b];
        const vx = pb.x - pa.x, vz = pb.z - pa.z, L2 = vx * vx + vz * vz || 1;
        const t = Math.max(0, Math.min(1, ((x - pa.x) * vx + (z - pa.z) * vz) / L2));
        if (Math.hypot(pa.x + vx * t - x, pa.z + vz * t - z) < 3) return false;
      }
      return true;
    };
    const kinds = ["tree_single_A", "tree_single_B", "trees_A_medium", "trees_B_medium", "trees_A_small", "trees_B_small"];
    let placed = 0;
    for (let i = 0; i < 900 && placed < 170; i++) {
      const x = cx + (r() - 0.5) * 170, z = cz + (r() - 0.5) * 170;
      if (!clear(x, z)) continue;
      const k = r() < 0.86 ? kinds[Math.floor(r() * kinds.length)] : ["rock_single_A", "rock_single_C", "hill_single_A"][Math.floor(r() * 3)];
      const sz = k.startsWith("trees") ? 3 + r() * 1.6 : k.startsWith("tree") ? 1.8 + r() * 1.2 : 1 + r() * 1.5;
      spawn(k, x, z, { size: sz, rot: r() * Math.PI * 2 });
      placed++;
    }
  }

  /* ------------------------------------------------------------- folk */
  function pathBetween(a, b) {
    if (!a || !b || a === b || !T.adj[a] || !T.adj[b]) return null;
    const prev = { [a]: null }, q = [a];
    while (q.length) {
      const n = q.shift();
      if (n === b) break;
      for (const m of T.adj[n]) if (!(m in prev)) { prev[m] = n; q.push(m); }
    }
    if (!(b in prev)) return null;
    const out = [];
    for (let n = b; n; n = prev[n]) out.unshift(n);
    return out.map((n) => new B.Vector3(T.places[n].x, 0, T.places[n].z));
  }

  // where a person stands at a place: a ring outside the building, stable per rid
  function standSpot(place, rid) {
    const p = T.places[place];
    if (!p) return null;
    const h = hash("stand" + rid);
    const face = p.face === undefined ? 0 : p.face;          // toward the lane
    const ang = Math.atan2(Math.cos(face), Math.sin(face)) + ((h % 150) - 75) * Math.PI / 180;
    const rad = (p.radius || 3) + 0.6 + ((h >> 9) % 100) / 100 * 1.4;
    return new B.Vector3(p.x + Math.cos(ang) * rad, 0, p.z + Math.sin(ang) * rad);
  }

  function makeActor(key, opts) {
    const model = T.chars[CHAR_MODELS[hash(key) % CHAR_MODELS.length]];
    const pick = opts.model ? T.chars[opts.model] : model;
    const inst = pick.instantiateModelsToScene((n) => n + "#" + key, true, { doNotInstantiate: true });
    const root = new B.TransformNode("actor#" + key, T.scene);
    inst.rootNodes.forEach((n) => { n.parent = root; });
    const sc = opts.child ? 0.62 : opts.old ? 0.92 : 1;
    const H = 1.2;                                   // read well beside 4-6 unit cottages
    root.scaling.setAll(sc * H);
    // a gentle per-person tint so a town of four models still reads as many folk
    const r = rng(hash("tint" + key));
    const tint = opts.tint || new B.Color3(0.78 + r() * 0.22, 0.78 + r() * 0.22, 0.78 + r() * 0.22);
    root.getChildMeshes(false).forEach((m) => {
      if (m.material && m.material.albedoColor) m.material.albedoColor = tint;
      T.shadow.addShadowCaster(m, false);
      m.isPickable = false;          // skinned meshes pick unreliably: use the box
    });
    // an invisible, generous click target
    const hit = B.MeshBuilder.CreateBox("hit#" + key, { width: 1.3, height: 2.6, depth: 1.3 }, T.scene);
    hit.parent = root; hit.position.y = 1.3; hit.isVisible = false; hit.isPickable = true;
    const anims = {};
    inst.animationGroups.forEach((g) => { anims[g.name.split("#")[0]] = g; g.stop(); });
    const a = { key, root, anims, cur: null, path: null, t: 0, segLen: [], total: 0,
      pos: new B.Vector3(0, 0, 0), heading: 0, mode: "idle", meta: opts.meta };
    a.hit = hit;
    if (opts.meta) { root.metadata = opts.meta; hit.metadata = opts.meta; }
    if (opts.onTop) root.getChildMeshes(false).forEach((m) => { m.renderingGroupId = 1; });
    play(a, "Idle");
    return a;
  }
  function play(a, name) {
    if (a.cur === name || !a.anims[name]) return;
    Object.values(a.anims).forEach((g) => g.stop());
    a.anims[name].start(true, 1.0);
    a.cur = name;
  }
  function placeActor(a, v) { a.pos.copyFrom(v); a.root.position.copyFrom(v); }
  function walkActor(a, pts, minDur) {
    const path = [a.pos.clone()].concat(pts);
    const seg = [];
    let total = 0;
    for (let i = 1; i < path.length; i++) { const d = B.Vector3.Distance(path[i - 1], path[i]); seg.push(d); total += d; }
    if (total < 0.05) { a.path = null; return 0; }
    a.path = path; a.segLen = seg; a.total = total; a.t = 0;
    a.dur = Math.max(minDur || 0.4, Math.min(3.2, total / WALK_SPEED));
    play(a, "Walking_A");
    return a.dur;
  }
  function stepActor(a, dt) {
    if (!a.path) return;
    a.t = Math.min(1, a.t + dt / a.dur);
    let d = a.t * a.total, i = 0;
    while (i < a.segLen.length - 1 && d > a.segLen[i]) { d -= a.segLen[i]; i++; }
    const p0 = a.path[i], p1 = a.path[i + 1];
    const f = a.segLen[i] ? Math.min(1, d / a.segLen[i]) : 1;
    a.pos.copyFrom(B.Vector3.Lerp(p0, p1, f));
    a.root.position.copyFrom(a.pos);
    const dx = p1.x - p0.x, dz = p1.z - p0.z;
    if (Math.hypot(dx, dz) > 0.01) a.heading = Math.atan2(dx, dz);
    a.root.rotation.y = a.heading;
    if (a.t >= 1) { a.path = null; settle(a); }
  }
  function settle(a) {
    if (a.walkingOn) { play(a, "Walking_A"); return; }
    const act = a.action || "";
    if (/work|labor|tend|garden|forage|fish/.test(act)) play(a, "Interact");
    else if (/drink|eat|rest|pray|church|read/.test(act)) play(a, "Sit_Floor_Idle");
    else if (/festival|celebr|dance/.test(act)) play(a, "Cheer");
    else play(a, "Idle");
    // face the middle of the place
    const p = T.places[a.place];
    if (p) { a.heading = Math.atan2(p.x - a.pos.x, p.z - a.pos.z); a.root.rotation.y = a.heading; }
  }
  function removeActor(a) {
    Object.values(a.anims).forEach((g) => g.dispose());
    a.root.getChildMeshes(false).forEach((m) => T.shadow.removeShadowCaster(m));
    a.root.dispose(false, true);
  }

  // a loaded save may be a different town: tear the valley down and rebuild
  T.reset = function () {
    Object.values(T.folk).forEach(removeActor); T.folk = {};
    if (T.me) { removeActor(T.me); T.me = null; }
    if (T.townRoot) { T.townRoot.dispose(false, false); T.townRoot = null; }
    T.placeNodes = {}; T.places = {}; T.adj = {}; T.roads = []; T.built = false;
  };

  /* --------------------------------------------------------- the update */
  T.update = function (v) {
    if (!T.town || !v || !v.scene) return;
    const sc = v.scene;
    if (!T.built) buildTown(sc);
    else {
      // newcomers move into new cottages mid-game
      sc.places.forEach((p) => {
        if (!T.places[p.name]) {
          T.places[p.name] = { x: wx(p.x), z: wz(p.y), kind: p.kind, raw: p };
          T.adj[p.name] = T.adj[p.name] || [];
          dressPlace(p);
        }
      });
    }
    T.view = v;
    let moveDur = 0;

    // the player
    const me = sc.me;
    const myAt = me.at;
    if (!T.me) {
      T.me = makeActor("player", { model: "rogue", tint: new B.Color3(1, 0.96, 0.88),
        meta: { kind: "me" }, onTop: true });
      placeActor(T.me, standSpot(myAt, "me") || new B.Vector3(wx(me.x), 0, wz(me.y)));
      T.me.place = myAt;
      const ring = B.MeshBuilder.CreateTorus("me-ring", { diameter: 1.9, thickness: 0.16, tessellation: 32 }, T.scene);
      ring.material = T.markMat; ring.parent = T.me.root; ring.position.y = 0.05; ring.isPickable = false;
      ring.scaling.setAll(1 / T.me.root.scaling.x); ring.renderingGroupId = 1;
      settle(T.me);
      snapCamera();
    } else if (T.me.place !== myAt) {
      const via = pathBetween(T.me.place, myAt) || [];
      const pts = via.slice(1, -1).concat([standSpot(myAt, "me")]);
      moveDur = walkActor(T.me, pts, 0.8);
      T.me.place = myAt;
      T.follow = true;
    }
    T.me.action = "";

    // the folk you can see
    const seen = new Set();
    sc.folk.forEach((f) => {
      if (f.action === "sleep" && !f.walking) return;      // abed, indoors
      seen.add(f.rid);
      const meta = { kind: "person", name: f.name, full: f.full, role: f.role, rid: f.rid,
        at: f.walking ? null : f.to, walking: f.walking };
      let a = T.folk[f.rid];
      const target = f.walking ? new B.Vector3(wx(f.x), 0, wz(f.y)) : standSpot(f.to, f.rid);
      if (!a) {
        a = makeActor("rid" + f.rid, { child: f.child, old: f.age >= 65, meta });
        T.folk[f.rid] = a;
        placeActor(a, target);
      } else if (B.Vector3.Distance(a.pos, target) > 0.3) {
        let pts = [target];
        const from = a.place || f.from;
        if (!f.walking && from && from !== f.to) {
          const via = pathBetween(from, f.to);
          if (via) pts = via.slice(1, -1).concat([target]);
        }
        walkActor(a, pts, Math.max(0.6, moveDur));
      }
      a.meta = meta; a.root.metadata = meta; a.hit.metadata = meta;
      a.walkingOn = f.walking;
      a.action = f.action;
      a.place = f.walking ? null : f.to;
      if (!a.path) settle(a);
    });
    Object.keys(T.folk).forEach((rid) => {
      if (!seen.has(+rid)) { removeActor(T.folk[rid]); delete T.folk[rid]; }
    });

    setTimeOfDay(v.clock);
  };

  /* --------------------------------------------------- day, night, storm */
  function setTimeOfDay(clock) {
    const h = clock.hour + 0;
    const storm = !!clock.storm;
    // daylight 0..1: dawn 5-7, dusk 18-20
    let day = 1;
    if (h < 5 || h >= 21) day = 0;
    else if (h < 7) day = (h - 5) / 2;
    else if (h >= 18) day = 1 - (h - 18) / 3;
    if (storm) day *= 0.55;
    const lerp = (a, b, t) => a + (b - a) * t;
    const sky = [lerp(0.08, 0.55, day), lerp(0.1, 0.68, day), lerp(0.2, 0.76, day)];
    if (h >= 17 && h < 20 && !storm) { sky[0] += 0.15 * (1 - Math.abs(h - 18.5) / 1.5); }
    T.scene.clearColor = new B.Color4(sky[0], sky[1], sky[2], 1);
    T.scene.fogColor = new B.Color3(sky[0], sky[1], sky[2]);
    T.hemi.intensity = lerp(0.25, 0.62, day);
    T.hemi.diffuse = new B.Color3(lerp(0.5, 1, day), lerp(0.55, 1, day), lerp(0.85, 0.95, day));
    T.sun.intensity = lerp(0.04, 1.05, day);
    T.sun.diffuse = (h >= 17 && h < 20) ? new B.Color3(1, 0.78, 0.55) : new B.Color3(1, 0.97, 0.9);
    T.shadow.darkness = lerp(0.85, 0.35, day);
    T.night = day < 0.3;
  }

  /* ------------------------------------------------------------- camera */
  function snapCamera() {
    if (T.me) T.camTarget.copyFrom(T.me.pos);
    T.camera.target.copyFrom(T.camTarget);
  }
  T.rotate = function (dir) { T.yawGoal += dir * Math.PI / 2; };
  T.zoomBy = function (f) { T.zoom = Math.max(10, Math.min(90, T.zoom * f)); fitOrtho(); };
  T.recenter = function () { T.follow = true; };

  const keys = {};
  function tick(dt) {
    dt = Math.min(dt, 0.1);
    if (T.me) stepActor(T.me, dt);
    Object.values(T.folk).forEach((a) => stepActor(a, dt));
    // keyboard pan, relative to the current view
    const c = T.camera;
    let px = 0, pz = 0;
    if (keys.w || keys.arrowup) pz += 1;
    if (keys.s || keys.arrowdown) pz -= 1;
    if (keys.a || keys.arrowleft) px -= 1;
    if (keys.d || keys.arrowright) px += 1;
    if (px || pz) {
      T.follow = false;
      const sp = T.zoom * 1.4 * dt;
      panBy(px * sp, pz * sp);
    }
    if (T.follow && T.me) T.camTarget = B.Vector3.Lerp(T.camTarget, T.me.pos, Math.min(1, dt * 4));
    c.target = B.Vector3.Lerp(c.target, T.camTarget, Math.min(1, dt * 8));
    T.yaw += (T.yawGoal - T.yaw) * Math.min(1, dt * 7);
    c.alpha = T.yaw;
  }
  function panBy(right, fwd) {
    // camera-relative axes on the ground plane
    const a = T.camera.alpha;
    const fx = -Math.cos(a), fz = -Math.sin(a);   // toward where the camera looks
    const rx = -fz, rz = fx;                      // screen-right on the ground
    T.camTarget.x += rx * right * PAN_SIGN + fx * fwd;
    T.camTarget.z += rz * right * PAN_SIGN + fz * fwd;
  }
  const PAN_SIGN = 1;

  function bindInput(canvas) {
    const scene = T.scene;
    window.addEventListener("keydown", (e) => {
      if (e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA")) return;
      const k = e.key.toLowerCase();
      keys[k] = true;
      if (k === "q") T.rotate(-1);
      if (k === "e") T.rotate(1);
      if (k === " ") { T.recenter(); e.preventDefault(); }
    });
    window.addEventListener("keyup", (e) => { keys[e.key.toLowerCase()] = false; });
    window.addEventListener("blur", () => { for (const k in keys) keys[k] = false; });
    canvas.addEventListener("wheel", (e) => { e.preventDefault(); T.zoomBy(e.deltaY > 0 ? 1.12 : 1 / 1.12); }, { passive: false });

    // right/middle-drag pans; left-click acts
    let drag = null;
    canvas.addEventListener("contextmenu", (e) => e.preventDefault());
    canvas.addEventListener("pointerdown", (e) => {
      drag = { x: e.clientX, y: e.clientY, button: e.button, moved: false };
    });
    window.addEventListener("pointerup", (e) => {
      const d = drag; drag = null;
      if (!d || d.moved || d.button !== 0 || e.target !== canvas) return;
      const meta = pickAt(e);
      if (!meta) return;
      if (meta.kind === "place") T.cb.place(meta.name, e);
      else if (meta.kind === "person") T.cb.person(meta.name, e, meta);
      else if (meta.kind === "me") T.cb.self(e);
    });
    canvas.addEventListener("pointermove", (e) => {
      if (drag) {
        const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
        if (Math.abs(dx) + Math.abs(dy) > 4) drag.moved = true;
        if (drag.moved) {
          T.follow = false;
          const k = (2 * T.zoom) / canvas.clientHeight;
          panBy(-dx * k, dy * k * 1.3);
          drag.x = e.clientX; drag.y = e.clientY;
        }
        return;
      }
      const meta = pickAt(e);
      canvas.style.cursor = meta && meta.kind !== "ground" ? "pointer" : "default";
      T.cb.hover(meta, e);
    });
  }
  function pickAt(e) {
    const r = T.engine.getRenderingCanvas().getBoundingClientRect();
    // people stand in front of buildings: prefer a person anywhere under the cursor
    const hits = T.scene.multiPick(e.clientX - r.left, e.clientY - r.top, (m) => m.isPickable) || [];
    hits.sort((a, b) => a.distance - b.distance);
    let first = null;
    for (const h of hits) {
      const m = findMeta(h.pickedMesh);
      if (!m) continue;
      if (m.kind === "person" || m.kind === "me") return m;
      if (!first) first = m;
    }
    return first;
  }

  // where a place is on screen (tests & screenshots)
  T.screenOf = function (name) {
    const p = T.places[name]; if (!p) return null;
    const e = T.engine, c = T.camera;
    const v = B.Vector3.Project(new B.Vector3(p.x, 1.5, p.z), B.Matrix.Identity(), T.scene.getTransformMatrix(),
      c.viewport.toGlobal(e.getRenderWidth(), e.getRenderHeight()));
    const k = e.getRenderingCanvas().clientWidth / e.getRenderWidth();
    return [v.x * k, v.y * k];
  };
  // for tests & screenshots
  T.debug = () => ({ places: Object.keys(T.places).length, folk: Object.keys(T.folk).length,
    me: T.me && T.me.pos.asArray(), meshes: T.scene.meshes.length });
})();
