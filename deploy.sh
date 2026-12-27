#!/bin/sh
# Tests, then copies script, sounds, props and textures into VODKA and compares. Props/textures need a game restart. Only files that differ are written, the game may be running.
cd "$(dirname "$0")" || exit 1
sh test.sh || exit 1
V="$HOME/AppData/Local/VODKA"; rc=0
python -I tools/copy_changed.py dist/files/mods "$(cygpath -m "$V/mods")" || rc=1
# With enable_plugin_watch VISE runs vise-textures from plugins/.vise-hot and it looks for mods/textures there.
# A real copy: the plugin ignores linked folders. VISE's cleanup of .vise-hot leaves subfolders alone.
H="$V/plugins/.vise-hot/mods/textures/kriss_vector"; mkdir -p "$H"; for f in dist/files/mods/textures/kriss_vector/*.dgtex; do cmp -s "$f" "$H/${f##*/}" || cp "$f" "$H/"; done
diff -r dist/files/mods/textures/kriss_vector "$H" || rc=1
# From there the installed vise-textures (0.9.9) looks for the game only in plugins/game: a link to the stock textures, only read.
# Remove it with "rmdir" (cmd), never with a recursive delete: it points into the game.
T="$V/plugins/game/data"; [ -e "$T/ttdb" ] || { mkdir -p "$T"; cmd //c mklink //J "$(cygpath -w "$T/ttdb")" 'D:\GameLauncher\GTAVI\Grand Theft Auto VI\game\data\ttdb'; }
[ -f "$T/ttdb/weapons/ttdb_weapons.ttpf" ] || rc=1
mkdir -p "$V/scripts/kriss_vector"; cp scripts/kriss_vector/*.wav "$V/scripts/kriss_vector/"
for f in lib/kriss_vector_parts lib/kriss_vector_paints kriss_vector kriss_vector_preview; do cmp -s scripts/$f.luau "$V/scripts/$f.luau" || cp scripts/$f.luau "$V/scripts/$f.luau" || rc=1; done
# Store fix (plugin/build.cmd builds and tests it). Copied only when changed: copying reloads it in a running game.
cmp -s plugin/kriss_store.asi "$V/plugins/kriss_store.asi" || cp plugin/kriss_store.asi "$V/plugins/" || rc=1
diff -r scripts/kriss_vector "$V/scripts/kriss_vector" && cmp scripts/kriss_vector.luau "$V/scripts/kriss_vector.luau" || rc=1
[ $rc = 0 ] && echo DEPLOYED; exit $rc
