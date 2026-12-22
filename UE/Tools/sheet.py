"""sheet.py out.jpg cols w file..."""
import sys, os
from PIL import Image, ImageDraw
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); fs = sys.argv[4:]; ims = []
for f in fs:
    i = Image.open(f).convert('RGB'); i = i.resize((w, int(i.height * w / i.width))); ImageDraw.Draw(i).text((6, 6), os.path.basename(f), fill=(255, 255, 0)); ims.append(i)
h = max(i.height for i in ims); rows = -(-len(ims) // cols); S = Image.new('RGB', (cols * w, rows * h))
for k, i in enumerate(ims): S.paste(i, (k % cols * w, k // cols * h))
S.save(out, quality=88)
