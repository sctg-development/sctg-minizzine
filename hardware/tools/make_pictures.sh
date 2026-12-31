#!/bin/sh
# Makes the pictures of doc/pictures again.   sh make_pictures.sh [--draft]
#
# Needs KiCad 10, Blender and pretty-brochure.  PRETTY_PYTHON is the Python that has them; PRETTY_BROCHURE is the folder of its sources when it is not installed.
set -e
cd "$(dirname "$0")/../.."
CLI="${KICAD_CLI:-/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli}"
mkdir -p build
rm -f build/minizzine.glb
"$CLI" pcb export glb --subst-models -f --include-tracks --include-pads --include-zones --include-silkscreen --include-soldermask \
  -o build/minizzine.glb hardware/kicad/minizzine.kicad_pcb > build/glb.txt 2>&1 || true
# KiCad gives an error when one part has no 3D model, which is accepted for the test points: only a missing file is a fault.
[ -s build/minizzine.glb ] || { cat build/glb.txt; exit 1; }
[ -z "$PRETTY_BROCHURE" ] || export PYTHONPATH="$PRETTY_BROCHURE/src"
"${PRETTY_PYTHON:-python3}" -m pretty_brochure.cli render . "$@" -o build/pictures
# JPEG of 1600 points: a README is read on a screen, and the history of the repository keeps every version for ever.
"${PRETTY_PYTHON:-python3}" - <<'PYTHON'
from pathlib import Path
from PIL import Image
for source in sorted(Path("build/pictures").glob("minizzine*.jpg")):
    picture = Image.open(source).convert("RGB")
    picture.thumbnail((1600, 1600))
    picture.save(Path("doc/pictures") / f"{source.stem}.jpg", quality=88, optimize=True)
    print("picture", source.stem)
PYTHON
