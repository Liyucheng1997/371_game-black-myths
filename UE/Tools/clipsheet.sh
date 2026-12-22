#!/bin/bash
# Tools/clipsheet.sh hero|boss out.jpg [args]: records every move of moves.json and lays the frames out, one row per move
cd "$(dirname "$0")/.."; M=$([ "$1" = hero ] && echo moves || echo boss); O=$2; shift 2
RX=640 RY=360 TMAX=500 bash Tools/test.sh $M -TMRec=1 -TMRecA=6.9 -benchmark -fps=12 "$@" > Saved/clip.txt; grep "test move" Saved/clip.txt | sed 's/.*move //' > Saved/clipmoves.txt
python - "$O" <<'P'
import sys, glob
from PIL import Image, ImageDraw
fs = sorted(glob.glob('Saved/Rec/f*.png')); mv = [l.split() for l in open('Saved/clipmoves.txt')]; mv = [(a, float(t)) for a, _, t in mv]; w, h, n = 250, 141, 12; S = Image.new('RGB', (w * n, h * len(mv)))
for r, (a, t) in enumerate(mv):
    i0 = int(round((t - 6.9) * 12)); end = int(round(((mv[r + 1][1] if r + 1 < len(mv) else t + 2.5) - 6.9) * 12)) - 4; k = max(1, -(-(end - i0) // n))
    for c in range(n):
        j = i0 + c * k
        if j < min(len(fs), end): im = Image.open(fs[j]).convert('RGB'); W0, H0 = im.size; im = im.crop((int(W0*.2), int(H0*.2), int(W0*.8), int(H0*.8))).point(lambda v: int(255*(v/255)**.6)).resize((w, h)); ImageDraw.Draw(im).text((3, 3), '%s %.2f' % (a if c == 0 else '', c * k / 12), fill=(255, 255, 0)); S.paste(im, (c * w, r * h))
S.save(sys.argv[1], quality=88); print(len(fs), 'frames', len(mv), 'moves')
P
