#!/bin/bash
# Builds the playable Windows release into Release/. Compiles first with our own flags, because RunUAT refuses to build while any editor with Live Coding is open.
cd "$(dirname "$0")/.."; . Tools/env.sh
ue_build TianmingEditor Development > Saved/build.log 2>&1 && ue_build Tianming Shipping >> Saved/build.log 2>&1 || { grep -E "error|Unable|Result" Saved/build.log | head; exit 1; }
"$UE/Engine/Build/BatchFiles/RunUAT.bat" BuildCookRun -project="$PROJ" -noP4 -platform=Win64 -clientconfig=Shipping -skipbuild -nocompileeditor -cook -stage -pak -iostore -compressed -prereqs -archive -archivedirectory="$PROJ_DIR/Release" -utf8output -nodebuginfo > Saved/package.log 2>&1
grep -E "BUILD SUCCESSFUL|BUILD FAILED|Error:|error C|ERROR:" Saved/package.log | sort -u | cut -c1-260 | head -20; du -sh Release/Windows 2>/dev/null
