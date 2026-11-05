// Merge selected KayKit .gltf models into one GLB; each model becomes a
// top-level node named by its key so the client can instantiate by name.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { mergeDocuments, prune, dedup, unpartition, quantize } from '@gltf-transform/functions';
import path from 'node:path';
const K = process.env.KAYKIT || './kaykit';   // folder holding the cloned KayKit repos
const H = `${K}/KayKit-Medieval-Hexagon-Pack-1.0/addons/kaykit_medieval_hexagon_pack/Assets/gltf`;
const W = `${K}/KayKit-Halloween-Bits-1.0/addons/kaykit_halloween_bits/Assets/gltf`;
const F = `${K}/KayKit-Furniture-Bits-1.0/addons/kaykit_furniture_bits/Assets/gltf`;
const list = {};
if (process.argv[3] === 'interior') {
  // furniture for the cut-away rooms (KayKit Furniture Bits)
  for (const n of ['bed_single_A','bed_double_A','table_medium','table_medium_long','table_small','table_low',
    'chair_A_wood','chair_B_wood','chair_stool_wood','cabinet_medium','cabinet_small','shelf_A_big',
    'shelf_B_large_decorated','shelf_B_small_decorated','rug_rectangle_A','rug_rectangle_stripes_A','rug_oval_A',
    'book_set','lamp_table','armchair','pictureframe_large_A'])
    list[n] = `${F}/${n}.gltf`;
} else {
for (const c of ['blue','red','green','yellow']) for (const b of ['home_A','home_B']) list[`${b}_${c}`] = `${H}/buildings/${c}/building_${b}_${c}.gltf`;
Object.assign(list, {
  tavern: `${H}/buildings/red/building_tavern_red.gltf`,
  church: `${H}/buildings/blue/building_church_blue.gltf`,
  blacksmith: `${H}/buildings/yellow/building_blacksmith_yellow.gltf`,
  market: `${H}/buildings/green/building_market_green.gltf`,
  watermill: `${H}/buildings/yellow/building_watermill_yellow.gltf`,
  windmill: `${H}/buildings/red/building_windmill_red.gltf`,
  well: `${H}/buildings/blue/building_well_blue.gltf`,
  tower: `${H}/buildings/blue/building_tower_A_blue.gltf`,
  lumbermill: `${H}/buildings/green/building_lumbermill_green.gltf`,
  barracks: `${H}/buildings/yellow/building_barracks_yellow.gltf`,
  bridge: `${H}/buildings/neutral/building_bridge_A.gltf`,
  grain: `${H}/buildings/neutral/building_grain.gltf`,
  fence_wood: `${H}/buildings/neutral/fence_wood_straight.gltf`,
  fence_wood_gate: `${H}/buildings/neutral/fence_wood_straight_gate.gltf`,
  fence_stone: `${H}/buildings/neutral/fence_stone_straight.gltf`,
  stage: `${H}/buildings/neutral/building_stage_A.gltf`,
  scaffolding: `${H}/buildings/neutral/building_scaffolding.gltf`,
  dirt: `${H}/buildings/neutral/building_dirt.gltf`,
});
for (const n of ['tree_single_A','tree_single_B','trees_A_medium','trees_B_medium','trees_A_small','trees_B_small','rock_single_A','rock_single_C','rock_single_E','hill_single_A','waterlily_A','waterlily_B','waterplant_A','cloud_small','cloud_big'])
  list[n] = `${H}/decoration/nature/${n}.gltf`;
for (const n of ['barrel','crate_A_big','crate_B_small','sack','wheelbarrow','bucket_water','flag_red','flag_blue','flag_green','flag_yellow','target','crate_long_A','tent','pallet','resource_lumber','crate_open','ladder'])
  list[n] = `${H}/decoration/props/${n}.gltf`;
for (const n of ['gravestone','grave_A','grave_B','gravemarker_A','gravemarker_B','fence','fence_gate','fence_pillar','lantern_standing','post_lantern','bench','tree_dead_large','shrine','plaque','pumpkin_orange','candle_triple',
  'pumpkin_orange_small','pumpkin_yellow','pumpkin_yellow_small','pumpkin_orange_jackolantern','pumpkin_yellow_jackolantern',
  'bench_decorated','lantern_hanging','tree_pine_orange_small'])
  list[`hw_${n}`] = `${W}/${n}.gltf`;
}

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
let out = null;
for (const [key, file] of Object.entries(list)) {
  const doc = await io.read(file);
  const sc = doc.getRoot().getDefaultScene() || doc.getRoot().listScenes()[0];
  const wrap = doc.createNode(key);
  for (const ch of sc.listChildren()) { sc.removeChild(ch); wrap.addChild(ch); }
  sc.addChild(wrap);
  if (!out) { out = doc; continue; }
  mergeDocuments(out, doc);
}
// collapse into a single scene
const root = out.getRoot();
const [main, ...rest] = root.listScenes();
for (const s of rest) { for (const ch of s.listChildren()) { s.removeChild(ch); main.addChild(ch); } s.dispose(); }
root.setDefaultScene(main);
await out.transform(dedup(), unpartition(), prune({ keepLeaves: true }), quantize());
await io.write(process.argv[2], out);
console.log('models', Object.keys(list).length, main.listChildren().map(n => n.getName()).join(' '));
