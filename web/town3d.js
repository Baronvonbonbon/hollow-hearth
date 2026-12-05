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
    T.glow = new B.GlowLayer("glow", scene, { mainTextureSamples: 1, blurKernelSize: 32 });
    T.glow.intensity = 0;
    makePrecip();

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
    const total = 2 + CHAR_MODELS.length;
    const step = (x) => { done++; if (onProgress) onProgress(done / total); return x; };
    const jobs = [load("assets/town.glb").then(step), load("assets/interior.glb").then(step)]
      .concat(CHAR_MODELS.map((m) => load(`assets/chars/${m}.glb`).then(step)));
    const [town, furn, ...chars] = await Promise.all(jobs);
    T.town = town; T.furn = furn;
    // the source models live in the scene far below the valley, so instances
    // of them can render; nobody ever sees the originals.
    [town, furn].forEach((c) => {
      c.addAllToScene();
      const root = c.meshes.find((m) => m.name === "__root__");
      if (root) { root.position.y = -1000; root.setEnabled(true); }
      c.meshes.forEach((m) => { m.isPickable = false; m.alwaysSelectAsActiveMesh = false; });
    });
    CHAR_MODELS.forEach((m, i) => { T.chars[m] = chars[i]; });
  };

  /* -------------------------------------------------------- model kit */
  function modelNode(key) {
    for (const c of [T.town, T.furn]) {
      const n = c && (c.transformNodes.find((x) => x.name === key) || c.meshes.find((x) => x.name === key));
      if (n) return n;
    }
    return null;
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
  const OUTDOOR = new Set(["the Market Square", "the crossroads"]);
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
    const parts = [];
    const add = (key, size, dx, dz, extra) => {
      const [px, pz] = local(dx || 0, dz || 0);
      const h = spawn(key, px, pz, Object.assign({ size, rot, pick: true }, extra || {}));
      if (h) { h.parent = root; parts.push(h); }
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
    T.places[pl.name].parts = parts;
    T.places[pl.name].indoor = Array.isArray(plan) && !OUTDOOR.has(pl.name);
  }

  function buildTown(sc) {
    const scene = T.scene;
    T.townRoot = new B.TransformNode("town", scene);
    T.places = {}; T.adj = {}; T.nature = [];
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
    lightTheValley(sc);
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
      T.nature.push({ node: spawn(k, x, z, { size: sz, rot: r() * Math.PI * 2 }), x, z });
      placed++;
    }
  }

  /* ------------------------------------------------- lanterns & weather */
  // Lanterns at the public doors and along the longer lanes; at dusk their
  // flames glow and throw warm pools on the ground (cheap additive discs, not
  // real lights — a valley of real point lights would swamp the GPU).
  // Lamplit cottages spill a dimmer pool at the door until bedtime.
  function glowTex() {
    if (T.glowTexture) return T.glowTexture;
    const t = new B.DynamicTexture("glowtex", { width: 128, height: 128 }, T.scene, false);
    const c = t.getContext(), g = c.createRadialGradient(64, 64, 2, 64, 64, 64);
    g.addColorStop(0, "rgba(255,190,110,1)"); g.addColorStop(0.35, "rgba(255,160,80,0.55)");
    g.addColorStop(1, "rgba(255,140,60,0)");
    c.fillStyle = g; c.fillRect(0, 0, 128, 128); t.hasAlpha = true; t.update();
    T.glowTexture = t;
    return t;
  }
  function lightMats() {
    if (T.poolMat) return;
    const pm = new B.StandardMaterial("pool", T.scene);
    pm.diffuseTexture = glowTex(); pm.opacityTexture = glowTex();
    pm.emissiveColor = new B.Color3(1, 0.75, 0.45); pm.disableLighting = true;
    pm.alphaMode = B.Engine.ALPHA_ADD; pm.backFaceCulling = false; pm.alpha = 0;
    T.poolMat = pm;
    const hm = pm.clone("homepool"); hm.alpha = 0; T.homePoolMat = hm;
    const fm = new B.StandardMaterial("flame", T.scene);
    fm.disableLighting = true; fm.emissiveColor = new B.Color3(0.25, 0.2, 0.15);
    T.flameMat = fm;
  }
  function pool(x, z, r, mat) {
    const d = B.MeshBuilder.CreateDisc("pool", { radius: r, tessellation: 20 }, T.scene);
    d.rotation.x = Math.PI / 2; d.position.set(x, 0.05, z);
    d.material = mat; d.isPickable = false; d.parent = T.townRoot;
    return d;
  }
  function addLantern(x, z, rot, kind) {
    lightMats();
    const post = kind !== "standing";
    const h = spawn(post ? "hw_post_lantern" : "hw_lantern_standing", x, z,
      { size: post ? 1.6 : 0.9, rot: rot || 0 });
    if (!h) return;
    h.computeWorldMatrix(true);
    let at = null;
    const lamp = h.getChildMeshes(false).find((m) => /lantern_lantern/.test(m.name));
    if (lamp) { lamp.computeWorldMatrix(true); at = lamp.getBoundingInfo().boundingBox.centerWorld.clone(); }
    if (!at) {
      const { min, max } = h.getHierarchyBoundingVectors(true);
      at = new B.Vector3((min.x + max.x) / 2, min.y + (max.y - min.y) * 0.45, (min.z + max.z) / 2);
    }
    const flame = B.MeshBuilder.CreateSphere("flame", { diameter: post ? 0.42 : 0.3, segments: 6 }, T.scene);
    flame.position.copyFrom(at); flame.material = T.flameMat; flame.isPickable = false; flame.parent = T.townRoot;
    T.glow.addIncludedOnlyMesh(flame);
    T.lamps.push({ node: h, flame, pool: pool(at.x, at.z, post ? 4.6 : 3.2, T.poolMat), x, z });
  }
  function lightTheValley(sc) {
    T.lamps = []; T.homePools = [];
    // a lantern by each public door (the lane side, off to the right)
    sc.places.forEach((pl) => {
      const p = T.places[pl.name];
      if (!p || pl.kind === "home" || pl.name === "the crossroads") return;
      const rot = p.face || 0, r = (p.radius || 3) + 1.4;
      const dx = 2.2, dz = r;
      addLantern(p.x + dx * Math.cos(rot) + dz * Math.sin(rot), p.z - dx * Math.sin(rot) + dz * Math.cos(rot),
        rot + Math.PI / 2);
    });
    // and one at the crossroads (its own post is part of the dressing) …
    const cr = T.places["the crossroads"];
    if (cr) { lightMats(); T.lamps.push({ pool: pool(cr.x + 1, cr.z + 1, 4.6, T.poolMat), x: cr.x, z: cr.z }); }
    // … and halfway along any long lane
    T.roads.forEach(([a, b]) => {
      const pa = T.places[a], pb = T.places[b];
      const dx = pb.x - pa.x, dz = pb.z - pa.z, L = Math.hypot(dx, dz);
      if (L < 26) return;
      const nx = -dz / L, nz = dx / L;
      addLantern((pa.x + pb.x) / 2 + nx * 1.9, (pa.z + pb.z) / 2 + nz * 1.9, Math.atan2(-nx, -nz) + Math.PI / 2);
    });
    sc.places.forEach((pl) => { if (pl.kind === "home") homePool(pl.name); });
  }
  function homePool(name) {
    const p = T.places[name];
    if (!p) return;
    lightMats();
    const r = (p.radius || 2.8) + 0.4, rot = p.face || 0;
    T.homePools.push(pool(p.x + Math.sin(rot) * r, p.z + Math.cos(rot) * r, 3.2, T.homePoolMat));
  }

  // 0 by day, 1 by full dark — eased in from late afternoon
  function lampLevel(clock) {
    const h = clock.hour + (clock.minute || 0) / 60;
    if (h >= 21 || h < 5) return 1;
    if (h >= 18) return (h - 18) / 3;
    if (h < 7) return 1 - (h - 5) / 2;
    return 0;
  }
  function setLamps(clock) {
    if (!T.poolMat) return;
    let k = lampLevel(clock);
    if (clock.storm) k = Math.max(k, 0.45);        // a dark afternoon lights the lamps early
    T.poolMat.alpha = 0.6 * k;
    // cottages are lamplit till bedtime, then go dark
    const h = clock.hour, home = (h >= 17 && h < 23) || (h >= 5 && h < 7) ? 1 : 0.0;
    T.homePoolMat.alpha = 0.5 * k * home;
    T.flameMat.emissiveColor = B.Color3.Lerp(new B.Color3(0.25, 0.2, 0.15), new B.Color3(1, 0.68, 0.3), k);
    T.glow.intensity = 0.9 * k;
    if (T.myPool) T.myPool.material.alpha = 0.55 * k;
    T.lampK = k;
  }

  // ---- rain (and snow in winter): follows the engine's storms exactly
  function makePrecip() {
    const scene = T.scene;
    const streak = new B.DynamicTexture("raintex", { width: 8, height: 64 }, scene, false);
    let c = streak.getContext(), g = c.createLinearGradient(0, 0, 0, 64);
    g.addColorStop(0, "rgba(255,255,255,0)"); g.addColorStop(1, "rgba(255,255,255,1)");
    c.fillStyle = g; c.fillRect(2, 0, 4, 64); streak.hasAlpha = true; streak.update();
    const flake = new B.DynamicTexture("snowtex", { width: 32, height: 32 }, scene, false);
    c = flake.getContext(); g = c.createRadialGradient(16, 16, 1, 16, 16, 15);
    g.addColorStop(0, "rgba(255,255,255,1)"); g.addColorStop(1, "rgba(255,255,255,0)");
    c.fillStyle = g; c.fillRect(0, 0, 32, 32); flake.hasAlpha = true; flake.update();

    const rain = new B.ParticleSystem("rain", 9000, scene);
    rain.particleTexture = streak;
    rain.billboardMode = B.ParticleSystem.BILLBOARDMODE_STRETCHED;
    rain.emitter = new B.Vector3(0, 0, 0);
    rain.direction1 = new B.Vector3(-0.05, -1, -0.02); rain.direction2 = new B.Vector3(-0.03, -1, -0.01);
    rain.minEmitPower = 52; rain.maxEmitPower = 60;
    rain.minLifeTime = rain.maxLifeTime = 0.62;
    rain.minSize = 0.07; rain.maxSize = 0.1; rain.minScaleY = 9; rain.maxScaleY = 13;
    rain.color1 = new B.Color4(0.78, 0.84, 0.95, 0.55); rain.color2 = new B.Color4(0.7, 0.76, 0.88, 0.4);
    rain.colorDead = new B.Color4(0.7, 0.76, 0.88, 0.3);
    rain.blendMode = B.ParticleSystem.BLENDMODE_STANDARD;
    rain.updateSpeed = 0.016;

    const snow = new B.ParticleSystem("snow", 6000, scene);
    snow.particleTexture = flake;
    snow.emitter = new B.Vector3(0, 0, 0);
    snow.direction1 = new B.Vector3(-0.5, -1, -0.3); snow.direction2 = new B.Vector3(0.4, -1, 0.3);
    snow.minEmitPower = 5; snow.maxEmitPower = 8;
    snow.minLifeTime = snow.maxLifeTime = 5.5;
    snow.minSize = 0.18; snow.maxSize = 0.34;
    snow.color1 = new B.Color4(1, 1, 1, 0.95); snow.color2 = new B.Color4(0.9, 0.93, 1, 0.8);
    snow.colorDead = new B.Color4(1, 1, 1, 0.6);
    snow.blendMode = B.ParticleSystem.BLENDMODE_STANDARD;
    // drops are born over open ground only: none fall through a room's ceiling
    [rain, snow].forEach((ps) => {
      ps.startPositionFunction = (wm, pos) => {
        const mn = ps.minEmitBox, mx = ps.maxEmitBox, e = ps.emitter;
        pos.set(e.x + mn.x + Math.random() * (mx.x - mn.x), mn.y, e.z + mn.z + Math.random() * (mx.z - mn.z));
        const r = T.room;
        if (r) {
          const c = T.places[r.name], dx = pos.x - c.x, dz = pos.z - c.z;
          const cs = Math.cos(r.rot), sn = Math.sin(r.rot);
          const lx = dx * cs - dz * sn, lz = dx * sn + dz * cs;           // into the room's frame
          if (Math.abs(lx) < r.def.w / 2 + 0.6 && Math.abs(lz) < r.def.d / 2 + 0.6) pos.y = -500;
        }
      };
    });
    T.rain = rain; T.snow = snow; T.precip = null;
  }
  function setWeather(clock) {
    const want = clock.storm ? (clock.season === "winter" ? "snow" : "rain") : null;
    T.weather = want;
    if (want === T.precip) return;
    if (T.precip) T[T.precip].stop();
    if (want) { T[want].reset(); T[want].start(); }
    T.precip = want;
    // wet ground darkens and takes a sheen; snow pales it
    const wet = want === "rain", snowy = want === "snow";
    if (T.grassMat) {
      T.grassMat.diffuseColor = snowy ? new B.Color3(0.62, 0.66, 0.6) : wet ? new B.Color3(0.26, 0.42, 0.2) : new B.Color3(0.33, 0.5, 0.24);
      T.laneMat.diffuseColor = snowy ? new B.Color3(0.66, 0.62, 0.56) : wet ? new B.Color3(0.42, 0.34, 0.24) : new B.Color3(0.58, 0.48, 0.34);
      const sp = wet ? 0.28 : 0.04;
      if (!T.yardBase) T.yardBase = T.yardMat.diffuseColor.clone();
      T.yardMat.diffuseColor = snowy ? new B.Color3(0.7, 0.74, 0.7) : T.yardBase;
      [T.grassMat, T.laneMat, T.dirtMat].forEach((m) => { m.specularColor = new B.Color3(sp, sp, sp); m.specularPower = 24; });
    }
  }
  // the weather box rides with the camera, sized to what's on screen
  function stepWeather(dt) {
    if (!T.precip) return;
    const ps = T[T.precip], t = T.camera.target;
    const half = T.zoom * 2.1 + 10;
    // inside, the sky is shorter: high drops in front of the room would
    // streak across the cut-away and read as rain on the floor
    const top = (T.precip === "rain" ? 32 : 24) * (T.room ? 0.3 : 1);
    ps.minLifeTime = ps.maxLifeTime = T.precip === "rain" ? top / 56 : top / 4.4;
    ps.emitter.set(t.x, 0, t.z);
    ps.minEmitBox = new B.Vector3(-half, top, -half); ps.maxEmitBox = new B.Vector3(half, top, half);
    const area = (2 * half) * (2 * half);
    ps.emitRate = T.precip === "rain" ? Math.min(8500, area * 0.85) : Math.min(1000, area * 0.075);
    // a storm's lightning, now and then
    if (T.precip === "rain") {
      T.boltIn = (T.boltIn === undefined ? 4 : T.boltIn) - dt;
      if (T.boltIn <= 0) { T.bolt = 0.35; T.boltIn = 6 + Math.random() * 10; }
    }
    if (T.bolt > 0) {
      T.bolt -= dt;
      const on = (T.bolt > 0.27) || (T.bolt > 0.1 && T.bolt < 0.17);
      T.hemi.intensity = T.baseHemi + (on ? 1.4 : 0);
    } else if (T.baseHemi !== undefined) T.hemi.intensity = T.baseHemi;
  }

  /* ---------------------------------------------------------- interiors */
  // Step inside and the building lifts away: its room is laid out where it
  // stood — back walls full height, the walls toward the camera cut down to a
  // stub (the doll's-house view), furniture, a hearth, and the folk inside
  // seated, working or abed. Pure dressing: who is inside is the engine's say.
  const FURN = 1.2;                  // furniture shares the characters' scale
  // items: [model, dx, dz, {turn: deg | look: [x,z], size, lift, seats}]
  // local frame: -dz is the back wall, +dz the door side (toward the lane)
  const ROOMS = {
    home: { w: 11, d: 9, hearth: 1.2, items: [
      ["bed_single_A", -3.8, -2.6, { turn: 0, lie: true }],
      ["rug_oval_A", 1.2, 0.9], ["table_medium", 1.2, 0.9],
      ["chair_A_wood", -0.7, 0.9, { look: [1.2, 0.9] }], ["chair_A_wood", 3.1, 0.9, { look: [1.2, 0.9] }],
      ["shelf_B_large_decorated", -5.0, 2.0, { turn: 90 }],
      ["cabinet_small", 4.6, -3.7], ["barrel", 4.6, 3.4, { size: 1.0 }]],
      stand: [[-1.6, 3.0], [3.0, 3.0], [-1.4, -1.6], [3.6, -1.4], [-4.0, 1.4]] },
    tavern: { w: 15, d: 11, hearth: -4.2, items: [
      ["table_medium_long", 3.6, -2.4], ["shelf_B_large_decorated", 3.6, -5.1],
      ["barrel", 6.4, -4.6, { size: 1.1 }], ["barrel", 6.4, -3.3, { size: 1.1 }], ["barrel", 0.9, -4.7, { size: 1.1 }],
      ["rug_rectangle_stripes_A", -3.6, 2.2],
      ["table_medium", -3.6, 2.2],
      ["chair_stool_wood", -5.3, 2.2, { look: [-3.6, 2.2] }], ["chair_stool_wood", -1.9, 2.2, { look: [-3.6, 2.2] }],
      ["chair_stool_wood", -3.6, 0.5, { look: [-3.6, 2.2] }], ["chair_stool_wood", -3.6, 3.9, { look: [-3.6, 2.2] }],
      ["table_medium", 3.0, 2.6],
      ["chair_stool_wood", 1.3, 2.6, { look: [3.0, 2.6] }], ["chair_stool_wood", 4.7, 2.6, { look: [3.0, 2.6] }],
      ["chair_stool_wood", 3.0, 0.9, { look: [3.0, 2.6] }], ["chair_stool_wood", 3.0, 4.3, { look: [3.0, 2.6] }],
      ["hw_bench", -6.6, -1.6, { size: 2.6, turn: 90, seats: 2 }]],
      stand: [[3.6, -3.9, 3.6, 0], [2.4, -0.6, 3.0, -2.4], [4.8, -0.6, 4.2, -2.4], [0.0, 0.6], [-1.0, -2.2], [6.2, 0.8], [0.4, 4.2]] },
    church: { w: 12, d: 15, items: [
      ["table_medium_long", 0, -5.8], ["hw_candle_triple", -1.0, -5.8, { size: 0.55, lift: 1.2 }],
      ["hw_candle_triple", 1.0, -5.8, { size: 0.55, lift: 1.2 }],
      ["hw_lantern_standing", -4.8, -6.4, { size: 0.9 }], ["hw_lantern_standing", 4.8, -6.4, { size: 0.9 }],
      ["rug_rectangle_A", 0, 1.6, { turn: 90 }],
      ...[-2.6, -0.4, 1.8, 4.0].flatMap((z) => [
        ["hw_bench", -2.9, z, { size: 2.8, look: [-2.9, -9], seats: 2 }],
        ["hw_bench", 2.9, z, { size: 2.8, look: [2.9, -9], seats: 2 }]])],
      stand: [[0, -4.2, 0, 4], [0, 5.8, 0, -4], [-4.9, 5.6, 0, 0], [4.9, 5.6, 0, 0], [-4.9, -1.5, 0, 0]] },
    shop: { w: 11, d: 9, hearth: -3.2, items: [
      ["table_medium_long", 0.6, -1.6],
      ["shelf_B_large_decorated", 1.6, -4.2], ["shelf_B_small_decorated", 4.4, -4.2],
      ["crate_A_big", -4.6, 2.4, { size: 1.1 }], ["sack", -3.6, 3.4, { size: 0.9 }],
      ["barrel", 4.6, 2.8, { size: 1.0 }], ["crate_B_small", 4.6, 1.5, { size: 0.8 }],
      ["chair_A_wood", 4.4, -0.6, { look: [0, 1] }]],
      stand: [[0.6, -3.1, 0.6, 3], [-0.6, 0.4, 0.6, -1.6], [1.6, 0.6, 0.6, -1.6], [-2.6, 1.6], [2.4, 2.8], [-1.2, 3.0]] },
    smithy: { w: 11, d: 9, hearth: -2.4, items: [
      ["table_medium_long", 2.8, -3.2], ["barrel", -4.6, -3.6, { size: 1.0 }], ["barrel", -4.6, -2.3, { size: 1.0 }],
      ["resource_lumber", 4.2, 2.6, { size: 1.8 }], ["crate_A_big", -4.4, 2.6, { size: 1.1 }],
      ["chair_stool_wood", 0.0, 1.6, { look: [0, -3] }]],
      stand: [[-2.4, -2.2, -2.4, -5], [2.8, -1.4, 2.8, -3.2], [-1.6, 3.0], [1.8, 2.8], [4.0, 0.2]] },
    surgery: { w: 11, d: 9, items: [
      ["bed_single_A", -3.8, -2.6, { turn: 0, lie: true }], ["bed_single_A", -0.9, -2.6, { turn: 0, lie: true }],
      ["cabinet_medium", 3.4, -3.9], ["shelf_B_small_decorated", 4.9, -1.2, { turn: -90 }],
      ["table_small", 3.4, 1.4], ["chair_A_wood", 2.0, 1.4, { look: [3.4, 1.4] }],
      ["lamp_table", 3.4, 1.4, { lift: 1.15, size: 0.8 }], ["rug_rectangle_A", -2.3, 1.6]],
      stand: [[1.4, -1.6, -0.9, -2.6], [-2.3, 0.4, -2.3, -2.6], [0.4, 3.0], [-3.8, 2.8], [4.0, 3.2]] },
    school: { w: 13, d: 11, hearth: 4.0, items: [
      ["table_medium", -1.0, -3.4], ["chair_A_wood", -1.0, -4.9, { look: [-1, 0] }],
      ["shelf_B_large_decorated", -6.0, -1.0, { turn: 90 }], ["book_set", -1.0, -3.4, { lift: 1.15, size: 0.8 }],
      ...[[-3.2, 0], [0, 0], [3.2, 0], [-3.2, 3], [0, 3], [3.2, 3]].flatMap(([x, z]) => [
        ["table_small", x, z], ["chair_stool_wood", x, z + 1.15, { look: [x, -6] }]])],
      stand: [[1.2, -3.8, 0, 2], [-5.0, 4.0], [5.0, 4.2], [5.0, 1.2], [-5.0, 1.6]] },
    mill: { w: 11, d: 9, items: [
      ["sack", -4.2, -3.6, { size: 0.9 }], ["sack", -3.2, -3.8, { size: 0.9 }], ["sack", -4.0, -2.6, { size: 0.9 }],
      ["crate_A_big", 4.4, -3.6, { size: 1.1 }], ["crate_A_big", 4.4, -2.4, { size: 1.1 }],
      ["barrel", 4.5, 2.8, { size: 1.0 }], ["table_medium", 0.6, 0.6],
      ["chair_stool_wood", -1.1, 0.6, { look: [0.6, 0.6] }], ["chair_stool_wood", 2.3, 0.6, { look: [0.6, 0.6] }]],
      stand: [[-2.4, -2.4, -4, -3.6], [2.6, -2.6, 4.4, -3], [-1.8, 3.0], [2.4, 3.0], [-4.0, 0.8]] },
    watch: { w: 10, d: 9, hearth: 1.4, items: [
      ["bed_single_A", -3.3, -2.6, { turn: 0, lie: true }],
      ["table_medium", 1.2, 1.0], ["chair_A_wood", -0.5, 1.0, { look: [1.2, 1.0] }],
      ["chair_A_wood", 2.9, 1.0, { look: [1.2, 1.0] }],
      ["hw_lantern_standing", 4.0, -3.6, { size: 0.9 }], ["shelf_A_big", -4.6, 1.8, { turn: 90 }]],
      stand: [[1.2, 3.2], [-2.0, 3.0], [3.6, -1.6], [-1.0, -1.8]] },
  };
  const ROOM_OF = {
    "the Tavern": "tavern", "the Church": "church", "the Smithy": "smithy", "the Surgery": "surgery",
    "the Schoolhouse": "school", "the Mill": "mill", "the Watch House": "watch",
    "the General Store": "shop", "the Post Office": "shop", "the Bakery": "shop", "the Draper's": "shop",
  };
  function roomDef(name) {
    const p = T.places[name];
    return ROOMS[ROOM_OF[name] || (p && p.kind === "home" ? "home" : "home")];
  }
  // rooms are turned to the camera, corner-on: the door wall and one side
  // toward you (cut down), the hearth wall and the other side standing
  function roomRot(name) {
    if (T.room && T.room.name === name) return T.room.rot;
    const a = T.yawGoal;
    return Math.atan2(Math.cos(a), Math.sin(a)) + Math.PI / 4;
  }
  function roomFrame(name) {
    const p = T.places[name], rot = roomRot(name), cs = Math.cos(rot), sn = Math.sin(rot);
    return {
      rot,
      at: (dx, dz, y) => new B.Vector3(p.x + dx * cs + dz * sn, y || 0, p.z - dx * sn + dz * cs),
      heading: (lx, lz) => rot + Math.atan2(lx, lz),
    };
  }
  // the two doorway points (inside, outside) of a building, open or not
  function doorway(name) {
    const p = T.places[name];
    if (!p || !p.indoor) return null;
    const d = roomDef(name).d, f = roomFrame(name);
    return [f.at(0, d / 2 - 1.0), f.at(0, d / 2 + 1.4)];
  }

  function roomMats() {
    if (T.floorMat) return;
    const mk = (n, r, g, b) => {
      const m = new B.StandardMaterial(n, T.scene);
      m.diffuseColor = new B.Color3(r, g, b); m.specularColor = new B.Color3(0.03, 0.03, 0.03); return m;
    };
    T.floorMat = mk("floor", 0.46, 0.33, 0.21);
    T.wallMat = mk("plaster", 0.84, 0.77, 0.63);
    T.beamMat = mk("beam", 0.33, 0.22, 0.14);
    T.stoneMat = mk("stone", 0.5, 0.48, 0.46);
    T.sootMat = mk("soot", 0.08, 0.06, 0.05);
    T.fireMat = mk("fire", 1, 0.55, 0.15); T.fireMat.emissiveColor = new B.Color3(1, 0.5, 0.12); T.fireMat.disableLighting = true;
  }

  function openRoom(name) {
    roomMats();
    const p = T.places[name], def = roomDef(name), f = roomFrame(name), rot = f.rot;
    const scene = T.scene, root = new B.TransformNode("room:" + name, scene);
    root.parent = T.townRoot;
    const room = { name, root, rot, walls: [], hidden: [], noPick: [], slots: { sit: [], stand: [], lie: [] }, light: null, def };
    const box = (n, w, h, d, mat, dx, dz, y, turn) => {
      const m = B.MeshBuilder.CreateBox(n, { width: w, height: h, depth: d }, scene);
      m.bakeTransformIntoVertices(B.Matrix.Translation(0, h / 2, 0));      // base on the floor
      m.position = f.at(dx, dz, y || 0); m.rotation.y = rot + (turn || 0);
      m.material = mat; m.receiveShadows = true; m.parent = root;
      return m;
    };
    const W = def.w, D = def.d, H = 3.6, th = 0.32;
    box("floor", W, 0.1, D, T.floorMat, 0, 0, -0.04);
    // walls: [dx, dz, length, along-x?, outward normal]
    const gap = 2.4, seg = (W - gap) / 2;
    [[0, -D / 2, W, 0, [0, -1]], [-W / 2, 0, D + th, 1, [-1, 0]], [W / 2, 0, D + th, 1, [1, 0]],
      [-(gap / 2 + seg / 2), D / 2, seg, 0, [0, 1]], [gap / 2 + seg / 2, D / 2, seg, 0, [0, 1]]]
      .forEach(([dx, dz, len, side, nrm], i) => {
        const m = box("wall" + i, len, H, th, T.wallMat, dx, dz, 0, side ? Math.PI / 2 : 0);
        const beam = box("beam" + i, len + 0.02, 0.35, th + 0.06, T.beamMat, dx, dz, 0, side ? Math.PI / 2 : 0);
        room.noPick.push(m, beam);
        T.shadow.addShadowCaster(m, false);
        const cs = Math.cos(rot), sn = Math.sin(rot);
        room.walls.push({ parts: [m, beam], nx: nrm[0] * cs + nrm[1] * sn, nz: -nrm[0] * sn + nrm[1] * cs, h: 1 });
      });
    // the hearth: stone chimney-breast, sooty mouth, a fire and its light
    if (def.hearth !== undefined) {
      const hx = def.hearth, hz = -D / 2 + 0.6;
      room.walls[0].breast = box("hearth", 2.6, H, 1.0, T.stoneMat, hx, hz);
      room.noPick.push(room.walls[0].breast, box("mouth", 1.6, 1.2, 0.2, T.sootMat, hx, hz + 0.45));
      const fire = box("fire", 0.9, 0.45, 0.3, T.fireMat, hx, hz + 0.5, 0.05);
      fire.receiveShadows = false; T.glow.addIncludedOnlyMesh(fire);
      room.fire = fire; room.fireAt = f.at(hx, hz + 1.6, 1.0);
    }
    // a warm room light (the hearth's, or candles where there is none)
    const lightAt = room.fireAt || f.at(0, -D / 2 + 2, 2.2);
    const light = new B.PointLight("roomlight", lightAt, scene);
    light.diffuse = new B.Color3(1, 0.68, 0.38); light.specular = new B.Color3(0.2, 0.15, 0.1);
    light.range = Math.max(W, D) * 1.2; light.intensity = 0.8;
    room.light = light;
    // furniture, and the seats it offers
    def.items.forEach(([key, dx, dz, o]) => {
      o = o || {};
      let turn = o.turn !== undefined ? o.turn * Math.PI / 180 : 0;
      if (o.look) turn = Math.atan2(o.look[0] - dx, o.look[1] - dz);
      const pos = f.at(dx, dz);
      const h = spawn(key, pos.x, pos.z, Object.assign({ rot: rot + turn, lift: o.lift || 0, pick: true },
        o.size ? { size: o.size } : { scale: FURN }));
      if (h) h.parent = root;
      const heading = rot + turn;
      if (o.lie) room.slots.lie.push({ pos: f.at(dx, dz, 0.62), heading, pose: "lie" });
      else if (/chair|stool/.test(key) || o.seats) {
        const n = o.seats || 1;
        for (let i = 0; i < n; i++) {
          const off = n > 1 ? (i - (n - 1) / 2) * 1.1 : 0;
          // along the bench: perpendicular to its facing
          const ox = Math.cos(turn) * off, oz = -Math.sin(turn) * off;
          room.slots.sit.push({ pos: f.at(dx + ox, dz + oz, key === "hw_bench" ? 0.05 : 0), heading, pose: "sit" });
        }
      }
    });
    (def.stand || []).forEach(([dx, dz, lx, lz]) => {
      const look = lx === undefined ? [0, 0] : [lx, lz];
      room.slots.stand.push({ pos: f.at(dx, dz), heading: f.heading(look[0] - dx, look[1] - dz), pose: "stand" });
    });
    room.door = { pos: f.at(0.9, D / 2 - 1.8), heading: f.heading(-0.9, -2), pose: "stand" };
    // clicking the floor or walls is clicking the place
    setMeta(root, { kind: "place", name, pkind: p.kind });
    // ...but not the walls: the floor picks the room, and a click over a
    // wall reaches the place standing behind it (the square, from the Tavern)
    room.noPick.forEach((m) => { m.isPickable = false; });
    // lift the roof off: this building and anything that would poke into the room
    const R = Math.hypot(W, D) / 2 + 1.5;
    const hide = (n) => { if (n && n.isEnabled()) { n.setEnabled(false); room.hidden.push(n); } };
    (p.parts || []).forEach(hide);
    // neighbours: hide only what stands in the room's footprint; the rest stay
    // (ghosted while they're between the camera and the room — see cutWalls),
    // so the next place over is still there to see and click
    room.near = [];
    const cs = Math.cos(rot), sn = Math.sin(rot);
    for (const q in T.places) {
      if (q === name) continue;
      const o = T.places[q];
      if (Math.hypot(o.x - p.x, o.z - p.z) > R + (o.radius || 3) + 4) continue;
      (o.parts || []).forEach((n) => {
        if (!n.isEnabled()) return;
        const { min, max } = n.getHierarchyBoundingVectors(true);
        const cx = (min.x + max.x) / 2, cz = (min.z + max.z) / 2;
        const r = Math.hypot(max.x - min.x, max.z - min.z) / 2;
        const dx = cx - p.x, dz = cz - p.z;
        const lx = dx * cs - dz * sn, lz = dx * sn + dz * cs;      // into the room's frame
        if (Math.abs(lx) < W / 2 + r * 0.7 + 0.4 && Math.abs(lz) < D / 2 + r * 0.7 + 0.4) hide(n);
        else room.near.push({ node: n, dx, dz, ghost: false, meshes: n.getChildMeshes(false) });
      });
    }
    (T.nature || []).forEach((t) => { if (Math.hypot(t.x - p.x, t.z - p.z) < R + 1.5) hide(t.node); });
    (T.lamps || []).forEach((l) => {
      if (Math.hypot(l.x - p.x, l.z - p.z) < R + 1) [l.node, l.flame, l.pool].forEach(hide);
    });
    const sq = T.places[SQUARE];
    if (T.fest && sq && Math.hypot(sq.x - p.x, sq.z - p.z) < R + (sq.radius || 4) + 9) hide(T.fest.root);
    if (T.market && sq && Math.hypot(sq.x - p.x, sq.z - p.z) < R + (sq.radius || 4) + 9) hide(T.market.root);
    room.prevZoom = T.zoom;
    T.zoom = Math.min(T.zoom, 13); fitOrtho();
    T.room = room;
    cutWalls(true);
  }

  function closeRoom() {
    const room = T.room;
    if (!room) return;
    room.hidden.forEach((n) => { if (!(T.fest && T.fest.cleared.includes(n))) n.setEnabled(true); });
    (room.near || []).forEach((g) => g.meshes.forEach((m) => { m.visibility = 1; m.isPickable = true; }));
    room.root.getChildMeshes(false).forEach((m) => T.shadow.removeShadowCaster(m));
    if (room.light) room.light.dispose();
    room.root.dispose(false, false);       // materials are shared with the town kit
    if (room.prevZoom > T.zoom) { T.zoom = room.prevZoom; fitOrtho(); }
    T.room = null;
  }

  // walls between the camera and the room drop to a stub; the rest stand
  function cutWalls(snap, dt) {
    const room = T.room;
    if (!room) return;
    const cx = Math.cos(T.camera.alpha), cz = Math.sin(T.camera.alpha);
    room.walls.forEach((w) => {
      const goal = (w.nx * cx + w.nz * cz) > 0.2 ? 0.16 : 1;
      w.h = snap ? goal : w.h + (goal - w.h) * Math.min(1, (dt || 0) * 8);
      w.parts[0].scaling.y = w.h;
      w.parts[1].position.y = Math.max(0, 3.6 * w.h - 0.35);
      if (w.breast) w.breast.scaling.y = Math.max(w.h, 0.42);    // the hearth keeps a stone sill
    });
    // neighbours on the camera's side of the room fade so they don't block it
    (room.near || []).forEach((g) => {
      const front = (g.dx * cx + g.dz * cz) > 0;
      if (front === g.ghost && !snap) return;
      g.ghost = front;
      g.meshes.forEach((m) => { m.visibility = front ? 0.22 : 1; m.isPickable = !front; });
    });
  }

  // who sits where: sleepers abed, diners & drinkers seated, workers at their post
  function roomSpots(room, folk) {
    const out = {};
    const free = { sit: room.slots.sit.slice(), stand: room.slots.stand.slice(), lie: room.slots.lie.slice() };
    const take = (rid, kinds) => {
      for (const k of kinds) if (free[k].length) { out[rid] = free[k].shift(); return true; }
      return false;
    };
    const sorted = folk.slice().sort((a, b) => {
      const w = (f) => (/work/.test(f.action) ? 0 : 1);
      return w(a) - w(b) || a.rid - b.rid;
    });
    sorted.forEach((f) => {
      const act = f.action || "";
      if (act === "sleep") take(f.rid, ["lie"]);
      else if (/eat|drink|rest|relax|worship|social|read|school|learn/.test(act)) take(f.rid, ["sit", "stand"]);
      else take(f.rid, ["stand", "sit"]);
      if (!out[f.rid]) {
        // a crowd: spill into open floor, stable per person
        const r = rng(hash("crowd" + f.rid)), d = room.def, fr = roomFrame(room.name);
        const dx = (r() - 0.5) * (d.w - 3), dz = (r() * 0.5) * (d.d / 2 - 1);
        out[f.rid] = { pos: fr.at(dx, dz), heading: fr.heading(-dx, -dz - 2), pose: "stand" };
      }
    });
    return out;
  }

  /* ------------------------------------------------------ festival days */
  // Every tenth day at noon the engine holds the season's feast in the Market
  // Square for six hours (clock.festival_on). The square is dressed for it:
  // bunting on a ring of flagpoles, the season's set-piece, and the folk who
  // turn out dance round it, watch, or sit down to the harvest board.
  const SQUARE = "the Market Square";
  const FEST = {
    spring: { piece: "maypole", flags: ["flag_green", "flag_yellow"],
      colors: [[0.98, 0.7, 0.8], [0.98, 0.93, 0.55], [0.62, 0.86, 0.58], [0.68, 0.78, 0.98], [1, 1, 1]] },
    summer: { piece: "stage", flags: ["flag_red", "flag_yellow", "flag_blue"],
      colors: [[0.92, 0.25, 0.2], [1, 0.8, 0.18], [0.25, 0.55, 0.92], [1, 1, 1]] },
    autumn: { piece: "feast", flags: ["flag_red", "flag_yellow"],
      colors: [[0.86, 0.42, 0.12], [0.96, 0.72, 0.2], [0.62, 0.2, 0.12], [0.78, 0.62, 0.3]] },
    winter: { piece: "fire", flags: ["flag_blue", "flag_red"],
      colors: [[0.92, 0.94, 1], [0.78, 0.14, 0.14], [0.22, 0.46, 0.3], [0.96, 0.8, 0.34]] },
  };
  function nearLane(x, z, pad) {
    return (T.roads || []).some(([a, b]) => {
      const A = T.places[a], Q = T.places[b];
      if (!A || !Q) return false;
      const dx = Q.x - A.x, dz = Q.z - A.z, L2 = dx * dx + dz * dz || 1;
      const t = Math.max(0, Math.min(1, ((x - A.x) * dx + (z - A.z) * dz) / L2));
      return Math.hypot(A.x + dx * t - x, A.z + dz * t - z) < pad;
    });
  }
  function nearPlace(x, z, skip, pad) {
    for (const q in T.places) {
      if (q === skip) continue;
      const o = T.places[q];
      if (Math.hypot(o.x - x, o.z - z) < (o.radius || 3) + pad) return true;
    }
    return false;
  }
  // the widest gap between the lanes leaving a place (an angle in the x-z plane)
  function openDir(name) {
    const p = T.places[name];
    const angs = (T.adj[name] || []).map((n) => Math.atan2(T.places[n].z - p.z, T.places[n].x - p.x))
      .sort((a, b) => a - b);
    if (!angs.length) return 0;
    let best = 0, gap = -1;
    angs.forEach((a, i) => {
      const b = i + 1 < angs.length ? angs[i + 1] : angs[0] + 2 * Math.PI;
      if (b - a > gap) { gap = b - a; best = a + gap / 2; }
    });
    return best;
  }
  function festMat(key, c, emissive) {
    T.festMats = T.festMats || {};
    if (T.festMats[key]) return T.festMats[key];
    const m = new B.StandardMaterial("fest-" + key, T.scene);
    m.diffuseColor = new B.Color3(c[0], c[1], c[2]);
    m.specularColor = new B.Color3(0.05, 0.05, 0.05);
    if (emissive) { m.emissiveColor = new B.Color3(c[0], c[1], c[2]); m.disableLighting = true; }
    m.backFaceCulling = false; m.twoSidedLighting = true;
    return (T.festMats[key] = m);
  }

  // pennants strung between pole tops, all in one vertex-coloured mesh
  function bunting(F, spans, colors) {
    const pos = [], col = [], idx = [], cords = [];
    let ci = 0;
    spans.forEach(([a, b]) => {
      const L = B.Vector3.Distance(a, b), n = Math.max(3, Math.round(L / 0.62)), sag = 0.12 * L;
      const pts = [];
      for (let i = 0; i <= n; i++) {
        const t = i / n, v = B.Vector3.Lerp(a, b, t);
        v.y -= sag * 4 * t * (1 - t);
        pts.push(v);
      }
      cords.push(pts);
      for (let i = 0; i < n; i++) {
        const p0 = B.Vector3.Lerp(pts[i], pts[i + 1], 0.1), p1 = B.Vector3.Lerp(pts[i], pts[i + 1], 0.9);
        const tip = B.Vector3.Lerp(pts[i], pts[i + 1], 0.5); tip.y -= 0.46;
        const k = pos.length / 3, c = colors[ci++ % colors.length];
        pos.push(p0.x, p0.y, p0.z, p1.x, p1.y, p1.z, tip.x, tip.y, tip.z);
        for (let j = 0; j < 3; j++) col.push(c[0], c[1], c[2], 1);
        idx.push(k, k + 1, k + 2);
      }
    });
    if (!idx.length) return;
    const m = new B.Mesh("bunting", T.scene);
    const vd = new B.VertexData(), nrm = [];
    B.VertexData.ComputeNormals(pos, idx, nrm);
    vd.positions = pos; vd.indices = idx; vd.colors = col; vd.normals = nrm;
    vd.applyToMesh(m);
    m.material = festMat("pennant", [1, 1, 1]); m.parent = F.root; m.isPickable = false;
    T.shadow.addShadowCaster(m, false);
    cords.forEach((pts) => {
      const c = B.MeshBuilder.CreateTube("cord", { path: pts, radius: 0.025, tessellation: 4 }, T.scene);
      c.material = festMat("cord", [0.3, 0.25, 0.2]); c.parent = F.root; c.isPickable = false;
    });
  }

  function buildFestival(season) {
    const S = FEST[season] || FEST.spring, p = T.places[SQUARE];
    const root = new B.TransformNode("festival", T.scene);
    root.parent = T.townRoot;
    const F = { season, root, dance: null, seats: null, seatOf: {}, fire: null };
    const put = (key, x, z, o) => {
      const h = spawn(key, x, z, Object.assign({}, o || {}));
      if (h) h.parent = root;
      return h;
    };
    const cyl = (name, h, d, mat, x, y, z) => {
      const m = B.MeshBuilder.CreateCylinder(name, { height: h, diameter: d, tessellation: 8 }, T.scene);
      m.position.set(x, y + h / 2, z); m.material = mat; m.parent = root; m.isPickable = false;
      T.shadow.addShadowCaster(m, false);
      return m;
    };
    const wood = festMat("pole", [0.8, 0.68, 0.48]);
    const ang = openDir(SQUARE), ux = Math.cos(ang), uz = Math.sin(ang);   // towards the open ground
    const vx = -uz, vz = ux;                                                 // across
    const R0 = p.radius || 4;
    const at = (u, v) => [p.x + ux * u + vx * v, p.z + uz * u + vz * v];
    const facing = (x, z, tx, tz) => Math.atan2(tx - x, tz - z);
    const flower = (x, y, z, c, key, d) => {
      const f = B.MeshBuilder.CreateSphere("flower", { diameter: d || 0.22, segments: 4 }, T.scene);
      f.position.set(x, y, z); f.material = festMat(key, c); f.parent = root; f.isPickable = false;
    };

    // the stalls are cleared away for the day: the feast takes the middle
    F.cleared = (p.parts || []).filter((n) => n.isEnabled());
    F.cleared.forEach((n) => n.setEnabled(false));

    // flagpoles round the edge of the square (off the lanes), strung with bunting
    const R = R0 + 1.7, N = 10, poles = [];
    for (let i = 0; i < N; i++) {
      const a = ang + Math.PI / N + i * 2 * Math.PI / N;
      const x = p.x + Math.cos(a) * R, z = p.z + Math.sin(a) * R;
      if (nearLane(x, z, 1.3) || nearPlace(x, z, SQUARE, 0.3)) { poles.push(null); continue; }
      cyl("flagpole", 4.0, 0.14, wood, x, 0, z);
      put(S.flags[i % S.flags.length], x, z, { size: 0.9, lift: 3.9, rot: a });
      poles.push(new B.Vector3(x, 3.95, z));
    }
    const spans = [];
    for (let i = 0; i < N; i++) {
      const a = poles[i];
      if (!a) continue;
      for (let j = 1; j <= 3; j++) {                // leap a lane where one cuts the ring
        const b = poles[(i + j) % N];
        if (b) { if (b !== a) spans.push([a, b]); break; }
      }
    }
    // free ground at the edge, between the poles and off the lanes, for props
    const edge = [];
    for (let i = 0; i < N; i++) {
      const a = ang + i * 2 * Math.PI / N;
      const x = p.x + Math.cos(a) * (R - 0.2), z = p.z + Math.sin(a) * (R - 0.2);
      if (!nearLane(x, z, 1.6) && !nearPlace(x, z, SQUARE, 0.3)) edge.push([x, z]);
    }
    const prop = (key, size, i) => {
      const e = edge[i % Math.max(1, edge.length)];
      if (e) put(key, e[0], e[1], { size, rot: facing(e[0], e[1], p.x, p.z) });
    };

    if (S.piece === "maypole") {
      cyl("maypole", 6.4, 0.24, wood, p.x, 0, p.z);
      const crown = B.MeshBuilder.CreateTorus("crown", { diameter: 1.0, thickness: 0.2, tessellation: 18 }, T.scene);
      crown.position.set(p.x, 5.9, p.z); crown.material = festMat("leaf", [0.36, 0.6, 0.28]);
      crown.parent = root; crown.isPickable = false;
      const spin = new B.TransformNode("ribbons", T.scene);
      spin.position.set(p.x, 0, p.z); spin.parent = root;
      const r = 2.0;
      for (let i = 0; i < 10; i++) {
        const t = i * 2 * Math.PI / 10, c = S.colors[i % S.colors.length], key = "rib" + (i % S.colors.length) + season;
        const rib = B.MeshBuilder.CreateTube("ribbon", { path: [new B.Vector3(0, 6.05, 0),
          new B.Vector3(Math.cos(t) * r * 0.55, 3.6, Math.sin(t) * r * 0.55),
          new B.Vector3(Math.cos(t) * r, 1.45, Math.sin(t) * r)], radius: 0.035, tessellation: 4 }, T.scene);
        rib.material = festMat(key, c); rib.parent = spin; rib.isPickable = false;
        flower(p.x + Math.cos(t) * 0.5, 5.95, p.z + Math.sin(t) * 0.5, c, key);
      }
      // garlands from the pole's crown out to the flagpoles
      poles.forEach((q) => { if (q && spans.length) spans.push([new B.Vector3(p.x, 5.7, p.z), q]); });
      F.dance = { x: p.x, z: p.z, r: r + 0.35, w: 0.32, t: 0, spin };
      prop("tent", 2.4, 0); prop("sack", 0.8, 1); prop("wheelbarrow", 1.3, 2); prop("crate_A_big", 0.9, 3);
    } else if (S.piece === "stage") {
      // minstrels' stage at the open side, the dance in front of it
      const [sx, sz] = at(R0 - 0.6, 0);
      put("stage", sx, sz, { size: 3.6, rot: facing(sx, sz, p.x, p.z) });
      const [dx, dz] = at(-1.3, 0);
      for (let i = 0; i < 16; i++) {
        const t = i * 2 * Math.PI / 16, c = S.colors[i % S.colors.length];
        flower(dx + Math.cos(t) * 1.15, 0.1, dz + Math.sin(t) * 1.15, c, "rib" + (i % S.colors.length) + season, 0.3);
      }
      F.dance = { x: dx, z: dz, r: 2.0, w: 0.4, t: 0 };
      F.watchDir = ang + Math.PI;                    // the crowd keeps clear of the stage
      prop("target", 1.3, 3); prop("target", 1.3, 4); prop("barrel", 0.8, 6); prop("barrel", 0.8, 7);
    } else if (S.piece === "feast") {
      // the harvest board: two long tables end to end, stools both sides
      F.seats = [];
      const TH = 1.2;                                  // table-top height at furniture scale
      const rot = Math.atan2(ux, uz) + Math.PI / 2;    // long side across the square
      [-1.85, 1.85].forEach((v) => {
        const [x, z] = at(0, v);
        put("table_medium_long", x, z, { scale: FURN, rot });
        [-1.15, 0, 1.15].forEach((along) => [-1, 1].forEach((side) => {
          const sx = x + vx * along + ux * side * 1.75, sz = z + vz * along + uz * side * 1.75;
          const h = facing(sx, sz, sx - ux * side, sz - uz * side);
          put("chair_stool_wood", sx, sz, { scale: FURN, rot: h });
          F.seats.push({ pos: new B.Vector3(sx, 0, sz), heading: h, pose: "sit" });
        }));
        [["hw_pumpkin_orange_small", -1.1], ["hw_pumpkin_yellow_small", 0.15], ["hw_pumpkin_orange_small", 1.2]]
          .forEach(([k, a], i) => {
            const off = i % 2 ? 0.3 : -0.3;
            put(k, x + vx * a + ux * off, z + vz * a + uz * off, { size: 0.42, lift: TH });
          });
      });
      ["hw_pumpkin_orange", "hw_pumpkin_yellow_jackolantern", "sack", "hw_pumpkin_yellow",
        "hw_pumpkin_orange_jackolantern", "crate_long_A", "hw_pumpkin_orange_small", "sack"]
        .forEach((k, i) => prop(k, /long/.test(k) ? 1.5 : /small|sack/.test(k) ? 0.7 : 1.0, i));
      F.watch = { x: p.x, z: p.z, r: 4.2 };
    } else {
      // the Midwinter fire: a teepee of logs in a ring of stones
      const logMat = festMat("log", [0.36, 0.24, 0.14]);
      for (let i = 0; i < 9; i++) {
        const t = i * 2 * Math.PI / 9 + 0.3;
        const base = new B.Vector3(p.x + Math.cos(t) * 0.95, 0, p.z + Math.sin(t) * 0.95);
        const top = new B.Vector3(p.x + Math.cos(t + 2) * 0.12, 2.1, p.z + Math.sin(t + 2) * 0.12);
        const log = B.MeshBuilder.CreateCylinder("log", { height: B.Vector3.Distance(base, top), diameter: 0.2, tessellation: 6 }, T.scene);
        log.position = B.Vector3.Lerp(base, top, 0.5);
        log.rotationQuaternion = new B.Quaternion();
        B.Quaternion.FromUnitVectorsToRef(B.Vector3.Up(), top.subtract(base).normalize(), log.rotationQuaternion);
        log.material = logMat; log.parent = root; log.isPickable = false;
        T.shadow.addShadowCaster(log, false);
      }
      for (let i = 0; i < 10; i++) {
        const t = i * 2 * Math.PI / 10;
        put("rock_single_A", p.x + Math.cos(t) * 1.45, p.z + Math.sin(t) * 1.45, { size: 0.55, rot: t * 3 });
      }
      const core = B.MeshBuilder.CreateCylinder("embers", { height: 1.0, diameterTop: 0, diameterBottom: 1.1, tessellation: 8 }, T.scene);
      core.position.set(p.x, 0.5, p.z); core.material = festMat("ember", [1, 0.55, 0.15], true);
      core.parent = root; core.isPickable = false; T.glow.addIncludedOnlyMesh(core);
      const ps = new B.ParticleSystem("bonfire", 260, T.scene);
      ps.particleTexture = glowTex();
      ps.emitter = new B.Vector3(p.x, 0.35, p.z);
      ps.minEmitBox = new B.Vector3(-0.45, 0, -0.45); ps.maxEmitBox = new B.Vector3(0.45, 0.4, 0.45);
      ps.color1 = new B.Color4(1, 0.78, 0.3, 1); ps.color2 = new B.Color4(1, 0.42, 0.1, 1);
      ps.colorDead = new B.Color4(0.3, 0.05, 0, 0);
      ps.minSize = 0.45; ps.maxSize = 1.25; ps.minLifeTime = 0.45; ps.maxLifeTime = 0.95;
      ps.emitRate = 150; ps.blendMode = B.ParticleSystem.BLENDMODE_ADD;
      ps.direction1 = new B.Vector3(-0.25, 2.2, -0.25); ps.direction2 = new B.Vector3(0.25, 3.4, 0.25);
      ps.minEmitPower = 0.8; ps.maxEmitPower = 1.3; ps.gravity = new B.Vector3(0, 0.6, 0);
      ps.start();
      lightMats();
      const pm = T.poolMat.clone("firepool");
      const glowDisc = pool(p.x, p.z, 6.5, pm); glowDisc.parent = root;
      const light = new B.PointLight("firelight", new B.Vector3(p.x, 2.2, p.z), T.scene);
      light.diffuse = new B.Color3(1, 0.6, 0.3); light.specular = new B.Color3(0.1, 0.06, 0.03);
      light.range = 11; light.intensity = 0.6;
      F.fire = { ps, light, core, pm, t: 0 };
      F.dance = { x: p.x, z: p.z, r: 2.4, w: 0.28, t: 0 };
      prop("resource_lumber", 1.5, 0); prop("hw_bench", 1.7, 2); prop("hw_bench", 1.7, 5); prop("barrel", 0.8, 7);
    }
    bunting(F, spans, S.colors);
    if (F.dance && !F.watch) F.watch = { x: F.dance.x, z: F.dance.z, r: F.dance.r + 2.6 };
    F.dir = ang;
    root.getChildMeshes(false).forEach((m) => { m.isPickable = false; m.receiveShadows = true; });
    T.fest = F;
    // a room open nearby keeps the square out of its way
    if (T.room && T.room.name !== SQUARE) {
      const q = T.places[T.room.name];
      if (q && Math.hypot(q.x - p.x, q.z - p.z) < R + 12) { root.setEnabled(false); T.room.hidden.push(root); }
    }
  }
  function clearFestival() {
    const F = T.fest;
    if (!F) return;
    if (F.fire) { F.fire.ps.dispose(); F.fire.light.dispose(); F.fire.pm.dispose(); }
    F.root.getChildMeshes(false).forEach((m) => T.shadow.removeShadowCaster(m));
    if (T.room) T.room.hidden = T.room.hidden.filter((n) => n !== F.root);
    // the stalls come back, unless a room nearby is holding them out of the way
    let roomNear = false;
    if (T.room) {
      const q = T.places[T.room.name], p = T.places[SQUARE], d = T.room.def;
      roomNear = Math.hypot(q.x - p.x, q.z - p.z) < Math.hypot(d.w, d.d) / 2 + 1.5 + (p.radius || 3);
    }
    F.cleared.forEach((n) => { if (roomNear) T.room.hidden.push(n); else n.setEnabled(true); });
    F.root.dispose(false, false);
    Object.values(T.folk || {}).forEach((a) => { a.dance = null; });
    T.fest = null;
  }
  // market day: stalls ring the square from nine till five (clock.market_on)
  function buildMarket() {
    const p = T.places[SQUARE];
    const root = new B.TransformNode("marketday", T.scene);
    root.parent = T.townRoot;
    const R = (p.radius || 4) + 1.9, N = 12, ang = openDir(SQUARE);
    const wares = [["crate_A_big", 0.9], ["sack", 0.75], ["barrel", 0.8], ["crate_B_small", 0.7], ["hw_pumpkin_orange_small", 0.5], ["crate_open", 0.8]];
    let k = 0;
    for (let i = 0; i < N; i++) {
      const a = ang + i * 2 * Math.PI / N;
      const x = p.x + Math.cos(a) * R, z = p.z + Math.sin(a) * R;
      if (nearLane(x, z, 1.8) || nearPlace(x, z, SQUARE, 0.4)) continue;
      const face = Math.atan2(p.x - x, p.z - z);
      const r = rng(hash("stall" + i));
      const put = (key, size, dx, dz, o) => {
        // dx across the stall, dz towards the square
        const cs = Math.cos(face), sn = Math.sin(face);
        const h = spawn(key, x + dx * cs + dz * sn, z - dx * sn + dz * cs, Object.assign({ size, rot: face + (r() - 0.5) * 0.6 }, o || {}));
        if (h) h.parent = root;
      };
      if (k % 3 === 2) put("crate_long_A", 1.6, 0, 0);
      else put("tent", 2.3, 0, 0, { rot: face });
      const w1 = wares[(i + k) % wares.length], w2 = wares[(i * 3 + 1) % wares.length];
      put(w1[0], w1[1], -0.8, 1.6); put(w2[0], w2[1], 0.7, 1.7);
      if (r() < 0.5) put("flag_" + ["red", "blue", "green", "yellow"][i % 4], 0.9, 1.3, -0.4);
      k++;
    }
    root.getChildMeshes(false).forEach((m) => { m.isPickable = false; });
    T.market = { root };
    if (T.room && T.room.name !== SQUARE) {
      const q = T.places[T.room.name];
      if (q && Math.hypot(q.x - p.x, q.z - p.z) < R + 12) { root.setEnabled(false); T.room.hidden.push(root); }
    }
  }
  function clearMarket() {
    if (!T.market) return;
    const root = T.market.root;
    root.getChildMeshes(false).forEach((m) => T.shadow.removeShadowCaster(m));
    if (T.room) T.room.hidden = T.room.hidden.filter((n) => n !== root);
    root.dispose(false, false);
    T.market = null;
  }
  function setMarket(clock) {
    const want = !!clock.market_on && !clock.festival_on && !!T.places[SQUARE];
    if (want === !!T.market) return;
    clearMarket();
    if (want) buildMarket();
  }
  function setFestival(clock) {
    const want = clock.festival_on && T.places[SQUARE] ? clock.season : null;
    if ((T.fest ? T.fest.season : null) === want) return;
    clearFestival();
    if (want) buildFestival(want);
  }
  // what a villager in the square does at the feast: a seat, the dance, or a
  // place among the watchers
  const RING = 8;                      // dancers to a ring; two rings at most
  function chooseDancers(folk) {
    const F = T.fest;
    if (!F || !F.dance) return;
    const keen = folk.filter((f) => !f.walking && f.to === SQUARE && f.action !== "sleep"
      && !/work/.test(f.action || "") && hash("dance" + f.rid) % 10 < 7)
      .sort((a, b) => hash("dance" + a.rid) - hash("dance" + b.rid)).slice(0, RING * 2);
    F.dancers = {};
    keen.sort((a, b) => a.rid - b.rid).forEach((f, i) => { F.dancers[f.rid] = i < RING ? 0 : 1; });
  }
  function festRole(f) {
    const F = T.fest;
    if (!F || f.walking || f.to !== SQUARE || f.action === "sleep") return null;
    if (F.seats && F.seatOf[f.rid] !== undefined) return { spot: F.seats[F.seatOf[f.rid]] };
    if (F.dance && F.dancers && F.dancers[f.rid] !== undefined) return { dance: true, ring: F.dancers[f.rid] };
    const W = F.watch;
    if (!W) return null;
    const h = hash("watch" + f.rid);
    const a = (F.watchDir !== undefined ? F.watchDir : F.dir) + ((h % 200) - 100) * Math.PI / 180;
    const r = W.r + ((h >> 9) % 100) / 100 * 1.6;
    const pos = new B.Vector3(W.x + Math.cos(a) * r, 0, W.z + Math.sin(a) * r);
    return { spot: { pos, heading: Math.atan2(W.x - pos.x, W.z - pos.z), pose: h % 3 ? "watch" : "cheer" } };
  }
  function seatTheFeast(folk) {
    const F = T.fest;
    if (!F || !F.seats) return;
    const here = folk.filter((f) => !f.walking && f.to === SQUARE && f.action !== "sleep" && !/work/.test(f.action || ""));
    const ids = new Set(here.map((f) => f.rid)), taken = new Set(), keep = {};
    for (const rid in F.seatOf) if (ids.has(+rid)) { keep[rid] = F.seatOf[rid]; taken.add(F.seatOf[rid]); }
    here.sort((a, b) => a.rid - b.rid).forEach((f) => {
      if (keep[f.rid] !== undefined) return;
      for (let i = 0; i < F.seats.length; i++) if (!taken.has(i)) { keep[f.rid] = i; taken.add(i); return; }
    });
    F.seatOf = keep;
  }
  // the inner ring turns one way, the outer the other
  const ringR = (D, ring) => D.r + (ring ? 1.35 : 0);
  const ringW = (D, ring) => (ring ? -0.8 : 1) * D.w;
  function ringPoint(D, theta, ring) {
    const r = ringR(D, ring);
    return new B.Vector3(D.x + Math.cos(theta) * r, 0, D.z + Math.sin(theta) * r);
  }
  function stepFestival(dt) {
    const F = T.fest;
    if (!F) return;
    const D = F.dance;
    if (D) {
      D.t += dt;
      if (D.spin) D.spin.rotation.y = -D.t * D.w;
      const ring = Object.values(T.folk).filter((a) => a.dance && !a.path);
      ring.forEach((a) => {
        // drift towards an even spacing round the ring
        let diff = a.dance.slot - a.dance.phase;
        diff = Math.atan2(Math.sin(diff), Math.cos(diff));
        a.dance.phase += diff * Math.min(1, dt * 0.5);
        const w = ringW(D, a.dance.ring), th = a.dance.phase + D.t * w;
        a.pos.copyFrom(ringPoint(D, th, a.dance.ring)); a.root.position.copyFrom(a.pos);
        const s = Math.sign(w);
        a.heading = Math.atan2(-Math.sin(th) * s, Math.cos(th) * s); a.root.rotation.y = a.heading;
      });
    }
    if (F.fire) {
      const f = F.fire, k = T.lampK || 0;
      f.t += dt;
      const fl = 1 + 0.12 * Math.sin(f.t * 9.1) + 0.07 * Math.sin(f.t * 21.3);
      f.light.intensity = (0.5 + 0.9 * k) * fl;
      f.pm.alpha = (0.3 + 0.45 * k) * fl;
      f.core.scaling.y = 0.85 + 0.2 * Math.abs(Math.sin(f.t * 6.7));
      const on = F.root.isEnabled();
      if (on && !f.ps.isStarted()) f.ps.start();
      else if (!on && f.ps.isStarted()) f.ps.stop();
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
  function walkActor(a, pts, minDur, fixedDur) {
    const path = [a.pos.clone()].concat(pts);
    const seg = [];
    let total = 0;
    for (let i = 1; i < path.length; i++) { const d = B.Vector3.Distance(path[i - 1], path[i]); seg.push(d); total += d; }
    if (total < 0.05) { a.path = null; return 0; }
    a.path = path; a.segLen = seg; a.total = total; a.t = 0;
    a.dur = fixedDur || Math.max(minDur || 0.4, Math.min(3.2, total / WALK_SPEED));
    play(a, "Walking_A");
    if (a.anims.Walking_A) a.anims.Walking_A.speedRatio = 1;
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
    if (a.dance && T.fest && T.fest.dance) {           // join the ring where you stand
      const D = T.fest.dance;
      a.dance.phase = Math.atan2(a.pos.z - D.z, a.pos.x - D.x) - D.t * ringW(D, a.dance.ring);
      play(a, "Walking_A");
      if (a.anims.Walking_A) a.anims.Walking_A.speedRatio = 0.6;
      return;
    }
    if (a.spot) {                                   // a place in a room
      const sp = a.spot;
      a.pos.copyFrom(sp.pos); a.root.position.copyFrom(sp.pos);
      a.heading = sp.heading; a.root.rotation.y = sp.heading;
      if (sp.pose === "lie") play(a, "Lie_Idle");
      else if (sp.pose === "sit") play(a, "Sit_Chair_Idle");
      else if (sp.pose === "cheer") play(a, "Cheer");
      else if (sp.pose === "watch") play(a, "Idle");
      else play(a, /work/.test(act) ? "Interact" : /festival|celebr|dance/.test(act) ? "Cheer" : "Idle");
      return;
    }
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
    closeRoom();
    clearFestival();
    clearMarket();
    Object.values(T.folk).forEach(removeActor); T.folk = {};
    if (T.me) { removeActor(T.me); T.me = null; T.myPool = null; }
    T.lamps = []; T.homePools = [];
    if (T.precip) T[T.precip].stop();
    T.precip = null; T.yardBase = null;               // the new valley's ground starts dry
    if (T.townRoot) { T.townRoot.dispose(false, false); T.townRoot = null; }
    T.placeNodes = {}; T.places = {}; T.adj = {}; T.roads = []; T.built = false;
  };

  /* --------------------------------------------------------- the update */
  T.update = function (v, opts) {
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
          if (p.kind === "home") homePool(p.name);
        }
      });
    }
    T.view = v;
    let moveDur = 0;
    const step = (opts && opts.step) || 0;      // seconds between ticks while time plays

    // the player
    const me = sc.me;
    const myAt = me.at;
    const wasAt = T.me ? T.me.place : null;
    if (T.room && (T.room.name !== myAt || me.inside === false)) closeRoom();
    if (!T.room && T.places[myAt] && T.places[myAt].indoor && me.inside !== false) openRoom(myAt);
    const inRoom = (f) => T.room && !f.walking && f.to === T.room.name;
    const spots = T.room ? roomSpots(T.room, sc.folk.filter(inRoom)) : {};
    const mySpot = T.room ? T.room.door : null;
    const myTarget = mySpot ? mySpot.pos : standSpot(myAt, "me");
    // through the door, not the wall
    const viaDoor = (from, to, pts) => {
      const out = doorway(from), inn = doorway(to);
      return (out ? [out[0], out[1]] : []).concat(pts.slice(0, -1), inn ? [inn[1], inn[0]] : [], pts.slice(-1));
    };
    if (!T.me) {
      T.me = makeActor("player", { model: "rogue", tint: new B.Color3(1, 0.96, 0.88),
        meta: { kind: "me" }, onTop: true });
      placeActor(T.me, myTarget || new B.Vector3(wx(me.x), 0, wz(me.y)));
      T.me.place = myAt; T.me.spot = mySpot;
      const ring = B.MeshBuilder.CreateTorus("me-ring", { diameter: 1.9, thickness: 0.16, tessellation: 32 }, T.scene);
      ring.material = T.markMat; ring.parent = T.me.root; ring.position.y = 0.05; ring.isPickable = false;
      ring.scaling.setAll(1 / T.me.root.scaling.x); ring.renderingGroupId = 1;
      // after dark you carry a little light of your own
      lightMats();
      const mp = B.MeshBuilder.CreateDisc("mypool", { radius: 3.4, tessellation: 20 }, T.scene);
      mp.rotation.x = Math.PI / 2; mp.position.y = 0.06; mp.parent = T.me.root; mp.isPickable = false;
      mp.scaling.setAll(1 / T.me.root.scaling.x);
      mp.material = T.poolMat.clone("mypool"); mp.material.alpha = 0;
      T.myPool = mp;
      settle(T.me);
      snapCamera();
    } else if (wasAt !== myAt) {
      const via = pathBetween(wasAt, myAt) || [];
      const pts = viaDoor(wasAt, myAt, via.slice(1, -1).concat([myTarget]));
      T.me.spot = mySpot;
      moveDur = walkActor(T.me, pts, 0.8);
      T.me.place = myAt;
      T.follow = true;
    }
    T.me.action = "";

    // the folk you can see
    setFestival(v.clock);
    setMarket(v.clock);
    seatTheFeast(sc.folk);
    chooseDancers(sc.folk);
    const seen = new Set();
    sc.folk.forEach((f) => {
      const rspot = spots[f.rid] || null;
      const role = rspot ? null : festRole(f);
      const spot = rspot || (role && role.spot) || null;
      const dance = role && role.dance ? T.fest.dance : null;
      if (f.action === "sleep" && !f.walking && !(spot && spot.pose === "lie")) return;   // abed, unseen
      seen.add(f.rid);
      const meta = { kind: "person", name: f.name, full: f.full, role: f.role, rid: f.rid,
        at: f.walking ? null : f.to, walking: f.walking };
      let a = T.folk[f.rid];
      const target = spot ? spot.pos
        : dance ? ringPoint(dance, (hash("ring" + f.rid) % 628) / 100 + dance.t * ringW(dance, role.ring), role.ring)
        : f.walking ? new B.Vector3(wx(f.x), 0, wz(f.y)) : standSpot(f.to, f.rid);
      if (!a) {
        a = makeActor("rid" + f.rid, { child: f.child, old: f.age >= 65, meta });
        T.folk[f.rid] = a;
        placeActor(a, target);
      } else if (dance && a.dance && a.dance.ring === role.ring) {
        // already in the ring: dance on
      } else if (B.Vector3.Distance(a.pos, target) > 0.3) {
        let pts = [target];
        const from = a.place || f.from;
        if (!f.walking && from && from !== f.to) {
          const via = pathBetween(from, f.to);
          if (via) pts = via.slice(1, -1).concat([target]);
        }
        if (a.inside && a.inside !== (spot ? T.room.name : null)) {
          const d = doorway(a.inside); if (d) pts = [d[0], d[1]].concat(pts);
        }
        if (rspot && a.inside !== T.room.name) { const d = doorway(T.room.name); pts = pts.slice(0, -1).concat([d[1], d[0], target]); }
        // while time plays, a walker's step lasts exactly one tick: smooth, unbroken travel
        walkActor(a, pts, Math.max(0.6, moveDur), f.walking && step ? step * 1.05 : 0);
      }
      a.spot = spot;
      a.inside = rspot ? T.room.name : null;
      if (!dance) a.dance = null;
      else if (!a.dance || a.dance.ring !== role.ring) a.dance = { phase: 0, slot: 0, ring: role.ring };
      a.meta = meta; a.root.metadata = meta; a.hit.metadata = meta;
      a.walkingOn = f.walking;
      a.action = f.action;
      a.place = f.walking ? null : f.to;
      if (!a.path) settle(a);
    });
    Object.keys(T.folk).forEach((rid) => {
      if (!seen.has(+rid)) { removeActor(T.folk[rid]); delete T.folk[rid]; }
    });
    // the dancers share the ring out evenly
    [0, 1].forEach((k) => {
      const ring = Object.keys(T.folk).filter((rid) => T.folk[rid].dance && T.folk[rid].dance.ring === k)
        .sort((x, y) => x - y);
      ring.forEach((rid, i) => { T.folk[rid].dance.slot = i * 2 * Math.PI / ring.length; });
    });

    setTimeOfDay(v.clock);
  };

  /* --------------------------------------------------- day, night, storm */
  function setTimeOfDay(clock) {
    const h = clock.hour + (clock.minute || 0) / 60;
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
    T.roomGlow = lerp(1.7, 0.75, day);
    T.baseHemi = T.hemi.intensity;
    setLamps(clock);
    setWeather(clock);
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
    stepWeather(dt);
    stepFestival(dt);
    if (T.room) {
      cutWalls(false, dt);
      const L = T.room.light;
      if (L && T.room.fire) {
        T.flick = (T.flick || 0) + dt;
        const f = 1 + 0.08 * Math.sin(T.flick * 11) + 0.05 * Math.sin(T.flick * 23.7);
        L.intensity = (T.roomGlow || 0.9) * f;
        T.room.fire.scaling.y = 0.85 + 0.25 * Math.abs(Math.sin(T.flick * 7.3));
      } else if (L) L.intensity = T.roomGlow || 0.9;
    }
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
    room: T.room && T.room.name, roomAt: T.room && T.places[T.room.name] && [T.places[T.room.name].x, T.places[T.room.name].z],
    door: T.room && T.room.door.pos.asArray(), seated: Object.values(T.folk).filter((a) => a.spot).map((a) => a.cur),
    me: T.me && T.me.pos.asArray(), weather: T.weather, lamps: (T.lamps || []).length, lampK: T.lampK,
    market: !!T.market,
    fest: T.fest && { season: T.fest.season, dancers: Object.values(T.folk).filter((a) => a.dance).length,
      seated: Object.keys(T.fest.seatOf || {}).length, at: T.fest.dance ? [T.fest.dance.x, T.fest.dance.z] : null },
    meshes: T.scene.meshes.length });
})();
