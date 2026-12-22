#!/bin/bash
# Tools/shots.sh arena,gate [extra args]: renders the fixed cameras to Saved/Shots
cd "$(dirname "$0")/.."; . Tools/env.sh; V=$1; shift
timeout 1500 bash -c ". Tools/env.sh; ue_game -TMShots=$V $*" > Saved/game.log 2>&1
L=Saved/Logs/Tianming.log; grep -E "TM (shot|world|mesh|layout|test)" $L | sed -E 's/^\[[^]]*\]\[ *[0-9]+\]LogTemp: //' ; grep -A3 "Failed to compile" $L | cut -c1-260 | sort -u | head -12; grep -E "Fatal|Assertion|Unhandled" $L | head -4
