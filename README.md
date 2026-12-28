# Chriss SBR 2 for GTA VI

**Version 0.3.1.** Turns the game's MP5 (Vom Feuer VF5) into the CC Chriss SBR 2, a compact .45 submachine gun, with a moving bolt, trigger, charging handle and magazine. It works with the gun store's MODIFY page. Single player, VISE script, game build 1.0.2.1, tested with VISE 1.1.0.

Player instructions and known limits: [release/README.txt](release/README.txt)

## This repository is code only

The model and textures are our own: `python tools/make_model.py` builds them with Blender 5.1. The sounds are in `scripts/kriss_vector/`: cut from two CC0 (public domain) packs with `python tools/make_sounds.py`, see Credits. The built props and textures are only in the release zip.

| Folder | Content |
|---|---|
| `scripts/` | The mod (Luau): gun in the hand, store preview, part and paint tables |
| `plugin/` | `kriss_store.asi` (C++): tells the script what the gun store shows |
| `tools/` | `make_model.py` = the gun itself; the others turn it into props and textures and check the result |
| `tests/` | Offline tests (`sh test.sh`) |
| `pack.py` | Builds the release zip |

The build scripts contain paths of the author's PC (VISE SDK, game folder); change them for yours.

## Credits

- Shots: [The Free Firearm Sound Library](https://opengameart.org/content/the-free-firearm-sound-library) by Ben Jaszczak, Brian Nelson, Kevin Heras and team, [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
- Magazine and charging handle sounds: [Gun reload sounds](https://opengameart.org/content/gun-reload-sounds) by SpringySpringo, [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
- [VISE](https://github.com/letilav0/VISE) (MIT) by letilav0: script runtime and asset tools.
- Shader data in the built props: a prop from the Real Florida Overhaul mod.

Unofficial fan project, not connected to Rockstar Games or KRISS USA.
