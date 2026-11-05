import { NodeIO } from '@gltf-transform/core';
import { prune, dedup, resample, quantize } from '@gltf-transform/functions';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
const KEEP = new Set(['Idle','Walking_A','Walking_B','Sit_Chair_Idle','Sit_Floor_Idle','Interact','Cheer','Lie_Idle','Use_Item','PickUp','Death_A_Pose','Unarmed_Idle']);
// meshes that are weapons/armour props, not the body
const DROP = /(Sword|Shield|Crossbow|Knife|Throwable|Axe|Staff|Wand|Spellbook|Mug|Helmet|_Hat|Hood$)/i;
const [src, dst, keepHat] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(src);
const root = doc.getRoot();
for (const a of root.listAnimations()) if (!KEEP.has(a.getName())) a.dispose();
for (const n of root.listNodes()) {
  const nm = n.getName() || '';
  if (n.getMesh() && DROP.test(nm) && !(keepHat && nm.match(keepHat))) { n.getMesh().dispose(); n.dispose(); }
}
await doc.transform(dedup(), prune(), resample(), quantize());
await io.write(dst, doc);
console.log(dst, root.listAnimations().map(a=>a.getName()).join(','), root.listNodes().filter(n=>n.getMesh()).map(n=>n.getName()).join(','));
