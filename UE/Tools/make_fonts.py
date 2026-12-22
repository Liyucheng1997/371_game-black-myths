"""Cuts the two open-licence fonts (Source Han Serif, Noto Serif SC, both SIL OFL) down to the characters the demo shows."""
import re, glob, os
from fontTools import subset; from fontTools.ttLib import TTFont; from fontTools.varLib import instancer
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); F = 'C:/Windows/Fonts/'
txt = ''.join(re.findall(r'TEXT\("((?:[^"\\]|\\.)*)"\)', ''.join(open(f, encoding='utf8').read() for f in glob.glob('Source/Tianming/*.cpp')))) + ''.join(chr(i) for i in range(32, 127)) + '·《》（）：，。'
def cut(f, o):
    s = subset.Subsetter(subset.Options(name_IDs=['*'], notdef_outline=True)); s.populate(text=txt); s.subset(f); f.save('Content/Tianming/Fonts/' + o); print(o, os.path.getsize('Content/Tianming/Fonts/' + o), 'missing', ''.join(sorted({c for c in txt if ord(c) > 127 and ord(c) not in f.getBestCmap()})))
v = TTFont(F + 'NotoSerifSC-VF.ttf'); cut(instancer.instantiateVariableFont(v, {'wght': 500}), 'Text.ttf'); v = TTFont(F + 'NotoSerifSC-VF.ttf'); cut(instancer.instantiateVariableFont(v, {'wght': 900}), 'Title.ttf')
