# Rebuilding the 3-D assets

`web/assets/` is committed, so you only need this to change which models ship.

```bash
cd tools/assets
npm install
mkdir -p kaykit && cd kaykit
for r in KayKit-Medieval-Hexagon-Pack-1.0 KayKit-Character-Pack-Adventures-1.0 KayKit-Halloween-Bits-1.0 KayKit-Furniture-Bits-1.0; do
  git clone --depth 1 https://github.com/KayKit-Game-Assets/$r.git
done
cd ..
node pack.mjs ../../web/assets/town.glb          # buildings, props, nature → one GLB
node pack.mjs ../../web/assets/interior.glb interior   # furniture for the rooms
C=kaykit/KayKit-Character-Pack-Adventures-1.0/addons/kaykit_character_pack_adventures/Characters/gltf
for m in Rogue Rogue_Hooded Mage Barbarian; do
  node slim.mjs $C/$m.glb ../../web/assets/chars/$(echo $m | tr A-Z a-z).glb
done
```

To add a model, add it to the list in `pack.mjs`, rebuild, then reference its key
in `DRESS`, `ROOMS` (or the scatter lists) in `web/town3d.js`. `kaykit/` and
`node_modules/` are git-ignored.
