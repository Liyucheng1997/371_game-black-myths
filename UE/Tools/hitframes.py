import json, numpy as np
d = json.load(open('Saved/tracks.json'))
for k, v in d.items():
    s = []
    for n in ('tipA', 'tipB'):
        p = np.array(v[n]); sp = np.linalg.norm(np.gradient(p, axis=0), axis=1) * 60; f = p[:, 1]; hot = (sp > .45 * sp.max()) & (f > 40) ; r = np.hypot(p[:, 0], p[:, 1]); i = np.where(hot)[0]
        seg = []; 
        for q in i:
            if seg and q - seg[-1][1] <= 3: seg[-1][1] = q
            else: seg.append([q, q])
        s.append('%s max%5d @%.2f ' % (n, sp.max(), sp.argmax() / 60) + ' '.join('[%.2f-%.2f r%d z%d..%d]' % (a / 60, b / 60, r[a:b + 1].max(), p[a:b + 1, 2].min(), p[a:b + 1, 2].max()) for a, b in seg[:6]))
    p = np.array(v['pel']); print(k, 'len %.2f' % (len(p) / 60), '| pelvis z %d..%d low@%.2f high@%.2f' % (p[:, 2].min(), p[:, 2].max(), p[:, 2].argmin() / 60, p[:, 2].argmax() / 60)); [print('    ', q) for q in s]
