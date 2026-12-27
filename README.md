# KRISS Vector for GTA VI

Turns the game's MP5 (Vom Feuer VF5) into a KRISS Vector, with a moving bolt, trigger, charging handle and magazine. It works with the gun store's MODIFY page. Single player, VISE script, game build 1.0.2.1, tested with VISE 1.1.0.

Player instructions and known limits: [release/README.txt](release/README.txt)

## This repository is code only

The model, textures and sounds are **not** included, so a clone does not run by itself. They are converted from [Kriss Vector v1.3 for Fallout 4](https://www.nexusmods.com/fallout4/mods/37062) by CHNGhostDelta.

| Folder | Content |
|---|---|
| `scripts/` | The mod (Luau): gun in the hand, store preview, part and paint tables |
| `plugin/` | `kriss_store.asi` (C++): tells the script what the gun store shows |
| `tools/` | Converts the Fallout 4 model into props and textures, and checks the result |
| `tests/` | Offline tests (`sh test.sh`) |
| `pack.py` | Builds the release zip |

The build scripts contain paths of the author's PC (VISE SDK, game folder); change them for yours.

## Credits

- Model, textures and sounds: CHNGhostDelta's Fallout 4 mod. Other pages that reuse it name as its sources: model PAYDAY 2, animations Wardaddy, sounds Salted Fish.
- [VISE](https://github.com/letilav0/VISE) (MIT) by letilav0: script runtime and asset tools.
- Shader data in the built props: a prop from the Real Florida Overhaul mod.

Unofficial fan project, not connected to Rockstar Games or KRISS USA.
