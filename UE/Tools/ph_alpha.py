"""Opacity masks and dry-grass colours that the glTF packages leave out."""
import json, os, sys
sys.argv = ['x']; src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ph_download.py')).read().split('jobs = []')[0].replace('__file__', repr(os.path.abspath(__file__))); exec(src)
J = []
for a in PLANT:
    d = info(a)
    for k in d:
        if k.lower().endswith('alpha') or k == 'dry_diff':
            r = d[k].get('2k'); v = r.get('png') or r.get('jpg'); J.append((v['url'], os.path.join(ROOT, 'models', a, 'textures', '%s_%s%s' % (a, k.lower(), os.path.splitext(v['url'])[1])), v['md5']))
with cf.ThreadPoolExecutor(8) as ex: print(len(J), sum(ex.map(get, J)) / 1e6, 'MB')
# two rock sets ship a roughness map instead of the packed ao/rough/metal one: pack it
from PIL import Image
for a in ('rock_moss_set_01', 'rock_moss_set_02'):
    d = os.path.join(ROOT, 'models', a, 'textures'); g = Image.open(os.path.join(d, a + '_rough_4k.jpg')).convert('L'); Image.merge('RGB', (Image.new('L', g.size, 255), g, Image.new('L', g.size, 0))).save(os.path.join(d, a + '_arm_4k.jpg'), quality=92)
