#!/bin/sh
# Offline tests + VISE validator + asset check, side by side. Exit 0 = all good.
cd "$(dirname "$0")" || exit 1
V="$(cygpath -m "$HOME")/AppData/Local/VODKA"
SDK=D:/Coding/GTA6Mods/_extracted/tools/VISE-Developer-SDK-0.9.10-windows-x64/VISE-Offline-Luau-0.1.0-windows-x64
T=$(mktemp -d); mkdir "$T/s" "$T/t" "$T/v" "$T/app"
cp scripts/*.luau "$T/s"; cp -r scripts/kriss_vector "$T/s"; cp tests/*.luau "$T/t"; cp -r $V/scripts/lib scripts/*.luau "$T/v"; cp scripts/lib/*.luau "$T/v/lib"
# The runner can only answer small numbers for a 64-bit model id, so the test copy looks for model 7.
sed -i 's/^local STOCK = .*/local STOCK = "0x0000000000000007"/' "$T/s/kriss_vector_preview.luau"
# It also stops answering after some thousand calls: 60 paints are enough there.
mkdir "$T/lib"; cp -r "$T/v/lib/." "$T/lib"; sed -i '64,${/^    \[/d}' "$T/lib/kriss_vector_paints.luau"
LOCALAPPDATA="$(cygpath -w "$T/app")" timeout 60 "$SDK/bin/vise-mod-test.exe" "$(cygpath -m "$T/s")" --tests "$(cygpath -m "$T/t")" --lib "$(cygpath -m "$T/lib")" --natives $V/profiles/natives.1.0.2.1.json --seconds 600 --verbose > "$T/1.out" 2>&1 & a=$!
timeout 60 python -I "$V/tools/validate-luau-scripts.py" "$(cygpath -m "$T/v")" --strict > "$T/2.out" 2>&1 & b=$!
timeout 60 python tools/check_assets.py > "$T/3.out" 2>&1 & c=$!
rc=0; for p in $a $b $c; do wait $p || rc=1; done
cat "$T"/*.out; rm -rf "$T"; exit $rc
