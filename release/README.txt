KRISS VECTOR 0.2.7 for GTA VI (single player, VISE script)
==========================================================

Replaces the game's MP5 (Vom Feuer VF5) with a KRISS Vector: model, name, icon
and sounds, with a moving bolt, trigger, charging handle and magazine.
Everything else stays the MP5's: price, stats, aiming, saving and MODIFY.


YOU NEED
--------
- Game build 1.0.2.1 in a runner that VISE supports
- VISE 1.1.0 (tested). With 0.9.9 the gun can stay white.


INSTALL
-------
1. Close the game.
2. Open the folder of your runner, where VISE is installed.
3. Copy the "mods", "plugins" and "scripts" folders from this zip into it and
   let the folders merge.
4. Start the game.

Gun white? If vise.ini has "enable_plugin_watch = true", set it to false and
restart the game.


USE
---
Buy the MP5 in a gun store: it is the KRISS Vector now. If you already own the
MP5, it changes too. MODIFY in the store fits suppressors, magazines,
foregrips, sights, lasers, stocks and triggers.

Aim + D-pad left, or K     suppressor off / on
VISE Menu > KRISS Vector   sounds and fine tuning


KNOWN LIMITS
------------
- Early version. Store colours are not fully tested in the game.
- Handguards, metal finishes and wraps change nothing on the Vector.
- The weapon picture in the HUD is still the MP5.
- Other people's MP5s keep the MP5 look.


REMOVE
------
Close the game and delete:
   scripts\kriss_vector.luau
   scripts\kriss_vector_preview.luau
   scripts\kriss_vector\
   scripts\lib\kriss_vector_parts.luau
   scripts\lib\kriss_vector_paints.luau
   plugins\kriss_store.asi
   mods\stream\addon\kv_*
   mods\textures\kriss_vector\


CREDITS
-------
Model, textures and sounds are converted from "Kriss Vector v1.3" for Fallout 4
by CHNGhostDelta: https://www.nexusmods.com/fallout4/mods/37062
Other pages that reuse it name as its sources: model PAYDAY 2, animations
Wardaddy, sounds Salted Fish.
VISE (MIT) by letilav0: script runtime and asset tools.

Unofficial fan project, not connected to Rockstar Games or KRISS USA.
