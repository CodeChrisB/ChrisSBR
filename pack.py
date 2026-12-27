"""Builds dist/KrissVector-<version>.zip for upload (player README = release/README.txt). Version = line 2 of kriss_vector.luau."""
import re, zipfile
from pathlib import Path
R = Path(__file__).parent
v = re.search(r"KRISS Vector (\d+\.\d+\.\d+)", (R / "scripts/kriss_vector.luau").read_text("utf8"))[1]
assert f"KRISS VECTOR {v} " in (R / "release/README.txt").read_text("utf8"), "release/README.txt has another version"
assert (R / "plugin/kriss_store.asi").stat().st_mtime > (R / "plugin/kriss_store.cpp").stat().st_mtime, "kriss_store.asi is older than its source"
files = {"README.txt": R / "release/README.txt", "plugins/kriss_store.asi": R / "plugin/kriss_store.asi"}
for base, sub in ((R, "scripts"), (R / "dist/files", "mods")):
    files |= {p.relative_to(base).as_posix(): p for p in sorted((base / sub).rglob("*")) if p.is_file()}
out = R / f"dist/KrissVector-{v}.zip"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for name, p in files.items():
        b = p.read_bytes()
        low = b.lower()
        for w in ("c:\\users", "c:/users", Path.home().name.lower(), "@gmail", "gta6-mods\\kriss", "gta6-mods/kriss"):
            for t in (w.encode(), w.encode("utf-16-le")): assert t not in low, f"private text in {name}: {w}"
        if name == "README.txt": b = b.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        z.writestr(name, b)
print(out, out.stat().st_size / 1e6, "MB", len(files), "files")
