"""python -I tools/copy_changed.py SRC DST : copies the files that differ in content, then compares them again.
One program for all files: starting cmp for each of the 450 took two minutes."""
import filecmp, shutil, sys
from pathlib import Path
src, dst = map(Path, sys.argv[1:])
def same(a, b):
    filecmp.clear_cache()
    return b.is_file() and filecmp.cmp(a, b, shallow=False)
n = 0
for a in (f for f in src.rglob('*') if f.is_file()):
    b = dst / a.relative_to(src)
    if not same(a, b):
        b.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(a, b)
        n += 1
        if not same(a, b):
            sys.exit(f'copy differs: {b}')
print(n, 'files copied')
