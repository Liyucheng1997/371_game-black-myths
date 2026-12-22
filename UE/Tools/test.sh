#!/bin/bash
# Tools/test.sh fight|moves|boss|intro|title [args]: scripted run, log lines and pictures in Saved/Shots (or Saved/Rec with -TMRec=1 -benchmark -fps=30)
cd "$(dirname "$0")/.."; . Tools/env.sh; V=$1; shift; mkdir -p Saved/Shots Saved/Rec; rm -f Saved/Shots/${V}_* ; [[ "$*" == *TMRec* ]] && rm -f Saved/Rec/*
timeout ${TMAX:-400} bash -c ". Tools/env.sh; ue_game -TMTest=$V $*" > Saved/game.log 2>&1
L=Saved/Logs/Tianming.log; grep -E "TM (test|kit|no|clip)" $L | sed -E 's/^\[[^]]*\]\[ *[0-9]+\]LogTemp: //' | cut -c1-220; grep -A3 "Failed to compile" $L | cut -c1-240 | sort -u | head -12; grep -E "Fatal|Assertion|Unhandled|\[Callstack\]|Script Stack" $L | cut -c1-240 | head -24
