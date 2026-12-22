"""Colossal weathered stone Buddha, sculpted as a signed distance field and meshed with OpenVDB. Faces -y, metres."""
import bpy, sys, numpy as np, time
try: import openvdb as vdb
except ImportError: import pyopenvdb as vdb
P = 'F:/UEProjects/Tianming/'; sys.path.insert(0, P + 'Tools/world')
from mbin import Mesh
VX = float(sys.argv[sys.argv.index('--') + 1]) if '--' in sys.argv else .2
S = 6.0                                       # one face height in metres
lo = np.array([-3.9, -3.0, -1.75]); hi = np.array([3.9, 2.4, 6.6]); vx = VX / S; N = np.ceil((hi - lo) / vx).astype(int)
x, y, z = np.meshgrid(*[(lo[i] + (np.arange(N[i]) + .5) * vx).astype('f4') for i in range(3)], indexing='ij'); print(N, flush=True); t0 = time.time()
ax = np.abs(x)
def hash3(a, b, c): return np.modf(np.abs(np.sin(a * 127.1 + b * 311.7 + c * 74.7) * 43758.547))[0].astype('f4')
def noise(a, b, c):
    """value noise from a wrapped random lattice"""
    G = np.random.default_rng(5).random((64, 64, 64)).astype('f4') * 2 - 1
    i, j, k = [np.floor(q) for q in (a, b, c)]; f, g, h = a - i, b - j, c - k; f, g, h = [q * q * (3 - 2 * q) for q in (f, g, h)]; i, j, k = [(q.astype('i4') & 63) for q in (i, j, k)]; I, J, K = (i + 1) & 63, (j + 1) & 63, (k + 1) & 63
    l = lambda p, q, w: p + (q - p) * w
    return l(l(l(G[i, j, k], G[I, j, k], f), l(G[i, J, k], G[I, J, k], f), g), l(l(G[i, j, K], G[I, j, K], f), l(G[i, J, K], G[I, J, K], f), g), h)
def fbm(a, b, c, o=4): return sum(noise(a * 2 ** i + i * 7.3, b * 2 ** i + i * 3.1, c * 2 ** i) * .5 ** i for i in range(o)) / 1.7
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def ell(c, r, X=None): X = x if X is None else X; q = np.sqrt(((X - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2); q2 = np.sqrt(((X - c[0]) / r[0] ** 2) ** 2 + ((y - c[1]) / r[1] ** 2) ** 2 + ((z - c[2]) / r[2] ** 2) ** 2) + 1e-6; return q * (q - 1) / q2
def cap(a, b, ra, rb, X=None):
    X = x if X is None else X; a = np.array(a, 'f4'); b = np.array(b, 'f4'); d = b - a; h = np.clip(((X - a[0]) * d[0] + (y - a[1]) * d[1] + (z - a[2]) * d[2]) / (d @ d), 0, 1); return np.sqrt((X - a[0] - h * d[0]) ** 2 + (y - a[1] - h * d[1]) ** 2 + (z - a[2] - h * d[2]) ** 2) - (ra + (rb - ra) * h)
def chain(L, R, X=None):
    d = None
    for a, b, ra, rb in zip(L[:-1], L[1:], R[:-1], R[1:]): q = cap(a, b, ra, rb, X); d = q if d is None else np.minimum(d, q)
    return d

# ---------------------------------------------------------------- body
torso = smin(ell((0, .18, 1.15), (1.10, .80, 1.05)), ell((0, .12, 2.35), (1.30, .84, 1.00)), .45)
torso = smin(torso, cap((0, .20, 3.02), (1.22, .24, 2.96), .50, .46, ax), .35)
torso = smin(torso, ell((.52, -.52, 2.42), (.52, .26, .36), ax), .25)                       # pectorals
legs = smin(cap((.75, .10, .50), (2.30, -.85, .42), .62, .50, ax), cap((2.30, -.88, .40), (.30, -1.62, .40), .47, .36, ax), .22)
legs = smin(legs, ell((0, -.6, .30), (2.0, 1.3, .42)), .30)
arms = smin(cap((1.50, .22, 2.92), (1.92, -.05, 1.62), .45, .38, ax), cap((1.92, -.08, 1.55), (.62, -1.22, 1.02), .37, .22, ax), .16)
body = smin(smin(torso, legs, .30), arms, .14)
# folds of the robe: one phase field per region, blended
ang = np.arctan2(x, -(y - .1)); wob = noise(x * 1.7, y * 1.7, z * 1.7); wob2 = noise(x * 1.1 + 5, y * 1.1, z * 1.1)
saw = lambda p: (lambda f: np.where(f < .28, f / .28, 1 - (f - .28) / .72) ** 1.3)(p - np.floor(p)) - .45      # steep on one side, like hanging cloth
dl = np.sqrt((x + 1.55) ** 2 + (z - 3.65) ** 2); f_t = saw(dl * 3.3 + .35 * wob + .25 * np.sin(ang * 1.5)) * (.75 + .5 * wob2)
q_ = np.sqrt((x / 2.1) ** 2 + ((y + .1) / 1.35) ** 2); f_l = saw(q_ * 3.4 - z * 1.9 + .55 * wob + .35 * np.sin(ax * 2.2)) * (.8 + .6 * wob2)
f_a = saw(np.sqrt((ax - 1.35) ** 2 + (z - 3.25) ** 2 * .8 + (y + .5) ** 2 * .6) * 2.9 + .45 * wob) * (.45 + .8 * np.clip(wob2 + .3, 0, 1))
wl = np.clip((1.05 - z) / .4, 0, 1); wa = np.clip(np.clip(.30 - arms, 0, .3) / .3 * np.clip((ax - 1.05) / .3, 0, 1), 0, 1) * (1 - wl); fold = f_l * wl + (1 - wl) * (f_a * wa + f_t * (1 - wa))
chest = np.clip(1 - np.sqrt(((x - .12) / .78) ** 2 + ((z - 2.72) / .85) ** 2), 0, 1) * (y < -.2); bare = np.clip(chest * 5, 0, 1)
body = body - .060 * fold * (1 - bare) + .045 * bare
rim = np.abs(1 - np.sqrt(((x - .12) / .80) ** 2 + ((z - 2.72) / .88) ** 2)) * .8; collar = np.maximum(np.maximum(rim - .075, body - .055), y + .1); body = smin(body, collar, .03)
belt = np.maximum(np.maximum(np.abs(z - 1.62 + .05 * np.cos(x * 2)) - .085, body - .05), np.maximum(y + .1, ax - .95)); body = smin(body, belt, .03)
hands = smin(ell((0, -1.42, .98), (.66, .36, .15)), ell((0, -1.36, 1.06), (.50, .30, .12)), .06)
for i in range(4): hands = smin(hands, cap((.52, -1.30 - .115 * i, 1.10 - .02 * i), (-.40, -1.40 - .10 * i, 1.13 - .02 * i), .068, .052), .025)
hands = smin(hands, chain([(.42, -1.30, 1.14), (.30, -1.42, 1.30), (.0, -1.46, 1.40)], [.075, .062, .05], ax), .03); body = smin(body, hands, .05)
feet = ell((.95, -1.30, .86), (.48, .23, .15), ax); body = smin(body, feet, .06)
print('body', time.time() - t0, flush=True)
# ---------------------------------------------------------------- head
neck = cap((0, .14, 3.1), (0, .06, 3.75), .47, .43) - .022 * np.sin(z * 26)
skull = smin(ell((0, .04, 4.46), (.660, .725, .80)), ell((0, -.13, 4.02), (.545, .555, .50)), .25)
cheek = ell((.27, -.44, 4.05), (.27, .24, .26), ax); face = smin(skull, cheek, .16); face = smin(face, ell((0, -.545, 3.68), (.17, .16, .13)), .12)
brow = chain([(.055, -.700, 4.36), (.10, -.705, 4.50), (.24, -.672, 4.585), (.40, -.575, 4.56), (.54, -.420, 4.44)], [.028, .032, .034, .030, .014], ax); face = smin(face, brow, .07)
sock = ell((.275, -.690, 4.425), (.19, .105, .085), ax); face = smax(face, -sock, .09)
lid = ell((.270, -.560, 4.400), (.175, .125, .100), ax); face = smin(face, lid, .025)
slit = np.maximum(np.abs(z - (4.352 + .22 * (ax - .27) ** 2 * -1.2 + .018 * np.sin((ax - .10) * 9))) - .0135, np.maximum(np.abs(ax - .27) - .165, y + .50)); face = smax(face, -(slit), .012)
nose = smin(chain([(0, -.655, 4.50), (0, -.745, 4.33), (0, -.860, 4.135)], [.050, .058, .088]), cap((.080, -.745, 4.105), (.075, -.70, 4.12), .060, .05, ax), .05); face = smin(face, nose, .05)
nostril = ell((.050, -.800, 4.055), (.030, .040, .022), ax); face = smax(face, -nostril, .015)
ph = cap((0, -.70, 4.045), (0, -.72, 3.975), .020, .024); face = smax(face, -ph, .03)
mx = .215; up = chain([(0, -.742, 3.935), (.055, -.750, 3.948), (.13, -.700, 3.935), (mx, -.605, 3.945)], [.036, .040, .030, .010], ax); lw = chain([(0, -.735, 3.862), (.09, -.715, 3.868), (.17, -.645, 3.910)], [.047, .042, .014], ax); face = smin(smin(face, up, .022), lw, .022)
mouth = np.maximum(np.abs(z - (3.905 + .45 * ax ** 2)) - .010, np.maximum(ax - .215, y + .56)); face = smax(face, -mouth, .010); face = smax(face, -ell((.255, -.590, 3.945), (.035, .05, .035), ax), .03)
urna = ell((0, -.708, 4.64), (.045, .04, .045)); face = smin(face, urna, .01)
# hair: hemispherical curls laid out on rings
ush = ell((0, .12, 5.20), (.43, .43, .36)); cap_ = smin(ell((0, .07, 4.50), (.705, .745, .82)), ush, .14); line = 4.70 + .06 * np.cos(x * 5) - .55 * np.clip((y + .52) / .55, 0, 1) - .55 * np.clip((y + .02) / .5, 0, 1) - 0 * z
el = np.arctan2(z - 4.45, np.sqrt(x * x + (y - .07) ** 2)); az = np.arctan2(x, -(y - .07)); st = .168; row = np.floor(el / st); nr = np.maximum(1, np.round(2 * np.pi * np.cos((row + .5) * st) / st)); aa = az / (2 * np.pi) * nr + .5 * (row % 2); u = (aa - np.floor(aa) - .5) * 2; v = (el / st - row - .5) * 2; rr = np.sqrt(u * u + v * v); curl = np.sqrt(np.clip(1 - rr ** 2 * .92, 0, 1)) * .062 * (1 + .18 * np.sin(rr * 11 + np.arctan2(v, u)))
hair = np.maximum(cap_ - curl, line - z); head = smin(face, hair, .012)
ear = smin(chain([(.665, .04, 4.52), (.735, .06, 4.40), (.725, .03, 4.10), (.700, -.02, 3.72)], [.055, .085, .060, .075], ax), ell((.69, .06, 4.42), (.07, .15, .20), ax), .04); ear = smax(ear, -ell((.775, .03, 4.36), (.04, .075, .15), ax), .03); ear = smax(ear, -ell((.715, -.02, 3.74), (.10, .030, .060), ax), .015); head = smin(head, ear, .035)
sd = smin(smin(body, neck, .10), head, .05); print('head', time.time() - t0, flush=True)
# ---------------------------------------------------------------- halo, lotus throne
hy = y - 1.02; r1 = np.sqrt(x ** 2 + (z - 4.45) ** 2); th = np.arctan2(x, z - 4.45); relief = .03 * np.sin(th * 26) * np.clip((r1 - .95) / .1, 0, 1) * np.clip((1.42 - r1) / .1, 0, 1) + .05 * np.exp(-((r1 - .92) / .05) ** 2) + .05 * np.exp(-((r1 - 1.46) / .05) ** 2) + .045 * np.sin(th * 15 + 9 * r1) * np.clip((r1 - 1.52) / .1, 0, 1)
R = 1.82 + .20 * np.abs(np.sin(th * 7.5)) * np.clip(np.cos(th) + .6, 0, 1) + .30 * np.exp(-(th / .16) ** 2); halo = np.maximum(r1 - R, np.abs(hy) - .14 - relief)
bigr = np.sqrt((x / 2.55) ** 2 + ((z - 1.6) / 3.0) ** 2); th2 = np.arctan2(x / 2.55, (z - 1.6) / 3.0); body_halo = np.maximum((bigr - 1 - .04 * np.abs(np.sin(th2 * 14))) * 2.5, np.abs(y - 1.12) - .13 - .05 * np.exp(-((bigr - .90) / .02) ** 2) - .04 * np.sin(th2 * 40) * (bigr > .92)); sd = np.minimum(sd, np.minimum(halo, np.maximum(body_halo, -z)))
q = np.sqrt((x / 3.05) ** 2 + ((y + .35) / 2.15) ** 2); a = np.arctan2(x / 3.05, -(y + .35) / 2.15); throne = np.maximum(np.maximum((q - .93) * 2.1, z - .06), -1.75 - z)
for n, z0, z1, out, off in ((22, -.62, .10, .055, 0), (22, -.78, -.10, .10, .5), (26, -1.32, -.78, .10, 0)):
    k = a / (2 * np.pi) * n + off; k = (k - np.floor(k) - .5) * 2; flip = z0 < -1; h = np.clip((z - z0) / (z1 - z0), 0, 1); h = 1 - h if flip else h; w = np.sqrt(np.clip(1 - h ** 2.6, 0, 1)); petal = out * (1 + .9 * h) * np.clip(1 - (k / (w + 1e-3)) ** 2, 0, 1) ** .45 + .018 * np.exp(-(k / .10) ** 2); throne = np.minimum(throne, np.maximum(np.maximum((q - .93) * 2.1 - petal * 1.4, z - z1), z0 - z))
throne = np.minimum(throne, np.maximum(np.maximum((q - 1.12) * 2.1 - .05 * (np.abs(z + 1.45) < .06), z + 1.34), -1.75 - z)); sd = np.minimum(sd, throne)
# ---------------------------------------------------------------- centuries of weather
X, Y, Z_ = x * S, y * S, z * S; w1 = fbm(X * .22, Y * .22, Z_ * .22, 3); w2 = fbm(X * .9, Y * .9, Z_ * .45, 4); drip = noise(X * 1.5, Y * 1.5, Z_ * .14); prot = np.clip(1 - np.clip(.25 - np.abs(face), 0, .25) / .25, .25, 1)
sd = sd + (.020 * w2 + .012 * drip) * prot + .05 * np.clip(w1 - .30, 0, 1)
crack = np.abs(noise(X * .16 + .8 * w2, Y * .16, Z_ * .13 + 4)); sd = sd + .030 * np.exp(-(crack / .012) ** 2)
# lost pieces: the right elbow, a knee, the tip of the halo and one side of the brow
for c, r, s in (((-2.15, -.3, 1.75), .62, 3), ((2.75, -1.1, .55), .55, 5), ((1.45, 1.0, 5.6), .85, 7), ((-.58, -.35, 5.02), .46, 9), ((.2, -1.75, 1.0), .30, 4)): sd = np.maximum(sd, -(np.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) - r - .30 * fbm(x * 2.1 + s, y * 2.1, z * 2.1, 3)))
print('done', time.time() - t0, flush=True)
g = vdb.FloatGrid(); g.background = 3 * vx; sd = np.clip(sd, -3 * vx, 3 * vx).astype('f4'); g.copyFromArray(sd, tolerance=0); g.transform = vdb.createLinearTransform(1.0)
V, T, Q = g.convertToPolygons(isovalue=0.0, adaptivity=0.0); V = (V + .5) * vx + lo; print(V.shape, Q.shape, flush=True)
F = np.r_[Q[:, [0, 1, 2]], Q[:, [0, 2, 3]], T] if len(T) else np.r_[Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]
gr = np.stack(np.gradient(sd), -1); ii = np.clip(((V - lo) / vx - .5).round().astype(int), 0, N - 1); n = gr[ii[:, 0], ii[:, 1], ii[:, 2]]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
if (fn * n[F[:, 0]]).sum() < 0: F = F[:, ::-1]; fn = -fn
nn = np.zeros_like(V); [np.add.at(nn, F[:, k], fn) for k in range(3)]; nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12
V = V * S; a = np.abs(nn); uv = np.where(a[:, 1:2] > .5, V[:, [0, 2]], np.where(a[:, 0:1] > .5, V[:, [1, 2]], V[:, [0, 1]])); c = np.ones((len(V), 4)); m = Mesh(); m.add(V, F, 'Buddha', n=nn, uv=uv, c=c)
import os; os.makedirs(P + 'Art/mesh/temple', exist_ok=True); m.save(P + 'Art/mesh/temple/SM_Buddha.mbin'); print('BUDDHA', len(V), len(F), time.time() - t0)
