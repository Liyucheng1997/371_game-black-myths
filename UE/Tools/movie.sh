#!/bin/bash
# Tools/movie.sh out.mp4 seconds [args]: plays the demo by itself at a fixed 30 fps and encodes the frames; music is laid under the picture
cd "$(dirname "$0")/.."; O=$1; N=$2; shift 2
RX=1280 RY=720 TMAX=1500 bash Tools/test.sh intro -TMRec=1 -TMRecA=.9 -TMLen=$N -benchmark -fps=30 "$@" > Saved/movie.txt; tail -1 Saved/movie.txt; ls Saved/Rec | wc -l
I=Art/wav; ffmpeg -y -loglevel error -framerate 30 -i Saved/Rec/f%05d.png -i $I/Bell.wav -i $I/MusicBattle_Loop.wav -i $I/Forest_Loop.wav -filter_complex "[1]volume=.7[a];[2]aloop=-1:3000000,volume=.55,adelay=16500|16500[b];[3]aloop=-1:3000000,volume=.5[c];[a][b][c]amix=3:duration=longest:normalize=0[m]" -map 0:v -map "[m]" -c:v libx264 -crf 19 -pix_fmt yuv420p -c:a aac -b:a 160k -shortest "$O"; ls -la "$O"
