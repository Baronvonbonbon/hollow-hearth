# Art credits

All 3-D art in this folder is **CC0 1.0 (public domain)** by **Kay Lousberg**
(<https://www.kaylousberg.com>), from the official KayKit repositories. Credit
is not required by the licence, but it's given here with thanks.

| File | Source pack | What we use |
|---|---|---|
| `town.glb` | [KayKit Medieval Hexagon Pack 1.0](https://github.com/KayKit-Game-Assets/KayKit-Medieval-Hexagon-Pack-1.0) | cottages, tavern, church, smithy, market, watermill, tower, well, bridge, grain, stage, fences, trees, rocks, props, flags, archery target |
| `town.glb` | [KayKit Halloween Bits 1.0](https://github.com/KayKit-Game-Assets/KayKit-Halloween-Bits-1.0) | gravestones, churchyard fence, lanterns, shrine, dead tree, bench, pumpkins and jack-o'-lanterns, orange pine |
| `interior.glb` | [KayKit Furniture Bits 1.0](https://github.com/KayKit-Game-Assets/KayKit-Furniture-Bits-1.0) | beds, tables, chairs, stools, shelves, cabinets, rugs, books, lamp |
| `chars/*.glb` | [KayKit Character Pack: Adventurers 1.0](https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0) | Rogue, Rogue (hooded), Mage, Barbarian — weapons and helmets stripped, animations cut to the dozen the village uses |

The licence text for each pack is alongside (`LICENSE-kaykit-*.txt`).

## How these files were made

`town.glb` and `interior.glb` each merge the chosen `.gltf` models into one file (one download). Each
model becomes a top-level node named by its key (e.g. `home_A_blue`, `tavern`,
`hw_gravestone`), which `town3d.js` instantiates by name. The characters were
cut down with [glTF-Transform](https://gltf-transform.dev) (prune, dedup,
resample, quantize). Neither step changes the art itself.
