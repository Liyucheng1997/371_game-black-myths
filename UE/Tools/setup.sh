#!/bin/bash
# One-time preparation: downloads the CC0 scans, generates every mesh, sound and font, and imports it all. Put the two Fab packs into Content/ first.
set -e
cd "$(dirname "$0")/.."; . Tools/env.sh; PY=${PY:-python}
for d in ParagonSunWukong ParagonGrux; do [ -d Content/$d ] || { echo "Content/$d is missing: claim it on Fab and copy it here"; exit 1; }; done
mkdir -p Saved Content/Tianming/{Data,Fonts}
$PY Tools/ph_download.py; $PY Tools/ph_alpha.py
"$BLENDER" -b --factory-startup -P Tools/blender/convert_ph.py -- ; "$BLENDER" -b --factory-startup -P Tools/blender/sculpt_buddha.py -- .13
$PY Tools/world/gen_temple.py; $PY Tools/world/gen_world.py; $PY Tools/world/gen_fx.py; $PY Tools/audio/gen_audio.py; $PY Tools/make_fonts.py; $PY Tools/gen_moves.py
ue_build
TM_TEXONLY=1 ue_py "$PROJ_DIR/Tools/ue/import_all.py" > Saved/tex.log 2>&1
ue_py "$PROJ_DIR/Tools/ue/make_materials.py" > Saved/mat.log 2>&1
ue_py "$PROJ_DIR/Tools/ue/import_all.py" > Saved/imp.log 2>&1
ue_py "$PROJ_DIR/Tools/ue/make_map.py" > Saved/map.log 2>&1
echo "Ready. Tools/package.sh builds the game."
