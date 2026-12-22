"""Synthesises every sound of the demo: forest air, weapons, blows, roars, the spell, and two pieces of music."""
import numpy as np, os
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, 'Art', 'wav'); os.makedirs(OUT, exist_ok=True)
SR = 48000; rng = np.random.default_rng(12); TAU = 2 * np.pi
T = lambda d: np.arange(int(d * SR)) / SR
N = lambda d: rng.normal(size=int(d * SR))
def filt(x, f, kind='low', o=2): return sosfilt(butter(o, np.clip(np.asarray(f, float), 15, SR * .47), kind, fs=SR, output='sos'), x, axis=0)
def loopfilt(x, f, kind='low', o=2): n = len(x); return filt(np.concatenate([x, x, x]), f, kind, o)[n:2 * n]
def env(d, a=.005, dec=.2): t = T(d); return np.minimum(t / a, 1) * np.exp(-np.maximum(t - a, 0) / dec)
def norm(x, pk=.89): return x / (np.abs(x).max() + 1e-9) * pk
def save(n, x, pk=.89): x = norm(np.asarray(x, float), pk); wavfile.write(os.path.join(OUT, n + '.wav'), SR, (x * 32767).astype(np.int16)); print(n, round(len(x) / SR, 2), flush=True)
def verb(d=1.6, damp=3500, seed=1, pre=.012): r = np.random.default_rng(seed); t = T(d); h = np.stack([filt(r.normal(size=len(t)), damp) * np.exp(-t * 5.5 / d) for _ in range(2)], 1); p = int(pre * SR); h[:p] = 0; return h / np.sqrt((h ** 2).sum(0))
HALL = verb(3.4, 3000, 3, .03); ROOM = verb(1.1, 4500, 5)
def wet(x, ir, m, tail=False):
    x = x if x.ndim == 2 else np.stack([x, x], 1)
    if tail: x = np.concatenate([x, np.zeros((len(ir), 2))])
    return x + np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1) * m
def wetloop(x, ir, m): n = len(x); return wet(np.concatenate([x, x]), ir, m)[n:]
def sweep(f): return np.sin(TAU * np.cumsum(f) / SR)
def put(x, at, y, g=1.0, wrap=False):
    i = int(at * SR); n = len(y)
    if wrap: np.add.at(x, (np.arange(i, i + n) % len(x)), y * g); return
    n = min(n, len(x) - i)
    if n > 0: x[i:i + n] += y[:n] * g


# ------------------------------------------------------------------------------------------------ instruments
def pluck(f, d=1.6, bright=.5, bend=0.0, buzz=.0):
    """steel or gut string: Karplus-Strong with a fractional delay, optional pitch slide and buzz"""
    n = int(d * SR); P = SR / f; L = int(P) + 2; b = filt(rng.normal(size=L), 2500 + 9000 * bright); b -= b.mean(); y = np.zeros(n); y[:L] = b * np.hanning(L); damp = .4985 - .0045 * (1 - bright); per = P * 2 ** (-bend / 12 * np.minimum(np.arange(n) / SR / .12, 1)) if bend else np.full(n, P)
    for i in range(L + 2, n): p = per[i]; k = int(p); a = p - k; y[i] = damp * ((1 - a) * (y[i - k] + y[i - k - 1]) + a * (y[i - k - 1] + y[i - k - 2]))
    y = y / (np.abs(y).max() + 1e-9)
    if buzz: y = np.tanh(y * (1 + buzz * 6)) * .8
    return (y + .35 * filt(y, [300, 900], 'band')) * np.minimum(np.arange(n) / 40, 1)
def drum(f=62, d=1.4, hit=.5, dec=.38): t = T(d); return np.sin(TAU * (f * t + f * .55 * (1 - np.exp(-t * 22)) / 22 * 3)) * np.exp(-t / dec) + hit * filt(N(d), [90, 1500], 'band') * np.exp(-t / .022) + .35 * np.sin(TAU * f * 1.59 * t) * np.exp(-t / (dec * .45))
def clap(d=.22): return filt(N(d), [900, 5200], 'band') * env(d, .0006, .022) + np.sin(TAU * 720 * T(d)) * env(d, .0005, .02) * .6
def gong(f=78, d=7.0):
    t = T(d); x = np.zeros_like(t)
    for r, a, k in ((1, 1, 3.2), (1.48, .7, 2.6), (2.09, .8, 2.2), (2.56, .5, 1.6), (3.41, .5, 1.2), (4.2, .4, .9), (5.43, .35, .7), (7.1, .25, .45), (9.3, .2, .3)): x += a * np.sin(TAU * f * r * t * (1 + .0006 * np.sin(TAU * .7 * t)) + rng.uniform(0, 6)) * np.exp(-t / k) * np.minimum(t / (.004 + .03 * (r > 3)), 1)
    return x
def bell(f=110, d=8.0): t = T(d); return sum(a * np.sin(TAU * f * r * t) * np.exp(-t / k) * (1 + .25 * np.sin(TAU * b * t)) for r, a, k, b in ((.5, .8, 5, .9), (1, 1, 4, 1.3), (1.19, .5, 3, 0), (1.5, .35, 2.4, 0), (2.0, .6, 1.8, 2.1), (2.67, .4, 1.1, 0), (3.9, .25, .5, 0), (5.3, .2, .25, 0)))
def horn(f, d, a=.25):
    """low brass / great trumpet"""
    t = T(d); e = np.minimum(t / a, 1) * np.minimum((d - t) / .35, 1); v = 1 + .004 * np.sin(TAU * 4.6 * t) * np.minimum(t, 1); x = sum(np.sin(TAU * f * k * np.cumsum(v) / SR) * k ** (-1.15) for k in range(1, 14)); return filt(np.tanh(x * 1.2), 500 + 900 * e.max()) * np.clip(e, 0, 1)
def chant(f, d, vow=((420, 1), (750, .5), (2500, .12))):
    t = T(d); e = np.clip(np.minimum(t / .5, 1) * np.minimum((d - t) / .7, 1), 0, 1); x = 0
    for v in range(5): g = f * (1 + rng.normal() * .004); ph = np.cumsum(g * (1 + .006 * np.sin(TAU * (4.3 + v * .3) * t + v))) / SR; s = 2 * (ph % 1) - 1; x = x + sum(filt(s, [q * .86, q * 1.15], 'band', 2) * a for q, a in vow)
    return x * e


# ------------------------------------------------------------------------------------------------ effects
def sfx():
    for i, (d, lo, hi, p) in enumerate(((.34, 260, 1700, 2.0), (.36, 220, 1500, 2.2), (.42, 180, 1300, 2.4), (.62, 110, 1000, 2.6))):   # staff cutting the air
        t = T(d); c = lo + (hi - lo) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2; n = N(d); y = np.zeros_like(n); s1 = s2 = 0.0; g = 2 * np.sin(np.pi * np.minimum(c, 9000) / SR); q = .55
        for k in range(len(n)): h = n[k] - s1 - q * s2; s2 += g[k] * h; s1 += g[k] * s2; y[k] = s2
        save('Swing%d' % (i + 1), y * np.sin(np.pi * t / d) ** p + .5 * filt(n, 160) * np.sin(np.pi * t / d) ** 3 * (i == 3) * 4, .6)
    for i in range(3):    # iron staff on hide and armour
        d = .55; f = 170 - i * 18; x = np.sin(TAU * f * T(d) * np.exp(-T(d) * 7)) * env(d, .0008, .07) * 1.6 + filt(N(d), 700) * env(d, .001, .05) * 3 + N(d) * env(d, .0004, .006) * .9 + sum(np.sin(TAU * q * T(d)) * env(d, .0004, .05 + .05 * rng.random()) * .13 for q in (1240 + i * 90, 2130, 3320)); save('Hit%d' % (i + 1), wet(np.tanh(x * 1.5), ROOM, .22)[:, 0], .95)
    d = 1.4; x = np.sin(TAU * 60 * T(d) * np.exp(-T(d) * 1.6)) * env(d, .001, .26) * 2.4 + filt(N(d), 420) * env(d, .001, .13) * 4 + N(d) * env(d, .0004, .010) + sum(np.sin(TAU * q * T(d)) * env(d, .0004, .16) * .12 for q in (780, 1310, 2070, 3010)); save('HitHeavy', wet(np.tanh(x * 1.6), HALL, .30)[:, 0], .97)
    d = 2.6; x = np.sin(TAU * 44 * T(d) * np.exp(-T(d) * .8)) * env(d, .002, .5) * 3 + filt(N(d), 260) * env(d, .002, .30) * 6 + filt(N(d), [900, 4200], 'band') * env(d, .001, .05); g = filt(N(d), [500, 3800], 'band') * (rng.random(int(d * SR)) > .9975) * 22 * np.exp(-T(d) * 2.6); x = x + filt(g, 5000) ; save('Slam', wet(np.tanh(x * 1.3), HALL, .28)[:, 0], .98)
    x = sum(np.sin(TAU * f * T(.9)) * env(.9, .0003, k) for f, k in ((1980, .16), (2710, .22), (3560, .12), (4870, .10), (6240, .06))) + N(.9) * env(.9, .0003, .006); save('Clang', wet(x, ROOM, .3)[:, 0], .8)
    d = .42; t = T(d); save('Dodge', filt(N(d), [300, 2600], 'band') * np.sin(np.pi * t / d) ** 1.6 + filt(N(d), 220) * env(d, .002, .05) * 1.5, .55)
    d = 1.5; t = T(d); save('Perfect', wet(np.sin(TAU * 1568 * t) * env(d, .002, .5) + .6 * np.sin(TAU * 2349 * t) * env(d, .002, .4) + .5 * sweep(300 + 900 * np.exp(-t * 4)) * env(d, .01, .25), HALL, .5)[:, 0], .6)
    for i in range(4): d = .16; save('Step%d' % (i + 1), filt(N(d), 700 + 120 * i) * env(d, .002, .020) * 2 + filt(N(d), [2200, 6500], 'band') * env(d, .001, .010) * .35 + np.sin(TAU * (95 + i * 6) * T(d)) * env(d, .001, .025) * .9, .5)
    for i in range(2): d = .6; save('Stomp%d' % (i + 1), np.sin(TAU * (52 - i * 4) * T(d) * np.exp(-T(d))) * env(d, .002, .14) * 2.2 + filt(N(d), 330) * env(d, .002, .07) * 3 + filt(N(d), [1500, 5000], 'band') * env(d, .001, .015) * .4, .85)
    def roar(name, d, f0, f1, seed, pk=.95):   # layered pulse trains through moving throat formants
        r = np.random.default_rng(seed); t = T(d); e = np.minimum(t / .09, 1) * np.clip((d - t) / (d * .45), 0, 1) ** 1.2; x = 0
        for v, det in enumerate((1, 1.51, .5, 2.02)): f = (f0 + (f1 - f0) * (t / d) ** .7) * det * (1 + .05 * filt(r.normal(size=len(t)), 18) * 14); ph = np.cumsum(f) / SR; s = (2 * (ph % 1) - 1) + .5 * np.sign(np.sin(TAU * ph * .5)); x = x + s * (.9, .5, .8, .25)[v]
        x = x * (1 + .8 * filt(r.normal(size=len(t)), 45) * 9) + r.normal(size=len(t)) * .55; k = np.linspace(0, 1, len(t)); y = sum((filt(x, [a * .75, a * 1.3], 'band') * (1 - k) + filt(x, [b * .75, b * 1.3], 'band') * k) * g for a, b, g in ((330, 240, 1.6), (820, 560, 1.0), (1700, 1250, .55), (2900, 2500, .25))) + filt(x, 130) * 1.4; save(name, wet(np.tanh(y * 1.7) * e, HALL, .32, True), pk)
    roar('Roar', 2.6, 92, 58, 4, .97); roar('Growl1', 1.0, 74, 60, 5, .75); roar('Growl2', .8, 88, 62, 6, .75); roar('Hurt1', .55, 120, 82, 7, .75); roar('Hurt2', .6, 105, 70, 9, .75); roar('DeathRoar', 3.6, 110, 34, 8, .97)
    d = 3.0; t = T(d); x = gong(196, d) * .7 + sum(np.sin(TAU * f * t) * env(d, .004, .9) * a for f, a in ((784, .6), (1175, .5), (1568, .35), (2350, .2))) + filt(N(d), [2000, 8000], 'band') * np.exp(-((t - .10) / .07) ** 2) * .4 + sweep(1400 * np.exp(-t * 3) + 110) * env(d, .002, .3) * .5; save('Seal', wet(x, HALL, .5), .85)
    d = .9; t = T(d); save('SealBreak', filt(N(d), [1800, 9000], 'band') * env(d, .001, .07) + sum(np.sin(TAU * f * t) * env(d, .001, .09) * .3 for f in (2210, 3170, 4050, 5230)), .7)
    d = 1.6; t = T(d); save('Charge_Loop', loopfilt(N(d), [150, 700], 'band') * .7 + np.sin(TAU * 82.5 * t) * .4 + .25 * np.sin(TAU * 165 * t) * (1 + .5 * np.sin(TAU * 5 * t)), .45); save('ChargeUp', wet(np.sin(TAU * 660 * T(.7)) * env(.7, .003, .16) + .5 * np.sin(TAU * 990 * T(.7)) * env(.7, .003, .2) + filt(N(.7), 400) * env(.7, .003, .06), HALL, .4)[:, 0], .6)
    x = np.zeros(int(1.5 * SR))
    for k in range(4): b = .22; tt = T(b); put(x, .12 + k * .27, sweep(260 + 420 * (tt / b) ** .6 + 60 * np.sin(TAU * 30 * tt)) * np.sin(np.pi * tt / b) ** 1.3 + filt(N(b), 900) * np.sin(np.pi * tt / b) * .4)
    save('Drink', x, .5); save('Ui', pluck(392, .8, .5), .4); save('UiOk', wet(pluck(196, 1.4, .6) + .8 * np.pad(pluck(294, 1.4, .6), (int(.05 * SR), 0))[:int(1.4 * SR)], HALL, .4), .6)
    save('Bell', wet(bell(98), HALL, .5, True), .85); save('Gong', wet(gong(70), HALL, .5, True), .9)
    d = 1.1; t = T(d); save('Whirl', filt(N(d), [150, 1300], 'band') * (np.maximum(0, np.sin(TAU * 4.6 * t)) ** 2 + .1) * np.sin(np.pi * t / d), .6)


def ambience():
    d = 24.0; t = T(d); w = .5 + .28 * np.sin(TAU * t * 2 / d) + .2 * np.sin(TAU * t * 5 / d + 1); L = []
    for c in range(2): L.append(loopfilt(N(d), [110, 520], 'band') * w + .22 * loopfilt(N(d), [1800, 5200], 'band', 1) * w ** 2.2 * .8 + .5 * loopfilt(N(d), 90))
    x = np.stack(L, 1); x /= np.abs(x).max()
    for k in range(9):      # distant birds
        at = rng.uniform(0, d); f = rng.uniform(1700, 3400); pan = rng.uniform(.15, .85); b = np.zeros(int(1.6 * SR))
        for j in range(rng.integers(2, 6)): q = .09 + .08 * rng.random(); tt = T(q); put(b, j * .19, sweep(f * (1 + .22 * np.sin(np.pi * tt / q) - .3 * tt / q)) * np.sin(np.pi * tt / q) ** 2)
        y = wet(b, HALL, 1.6) * .030; [put(x[:, c], at, y[:, c], (1 - pan, pan)[c], True) for c in (0, 1)]
    c = 0
    for f, r in ((4150, 23), (4620, 19)): c = c + np.sin(TAU * round(f * d) / d * t) * np.maximum(0, np.sin(TAU * r * t)) ** 3 * np.maximum(0, np.sin(TAU * t * 7 / d + f)) ** 1.5
    x += (c * .006)[:, None]; save('Forest_Loop', x, .5); d = 8.0; x = loopfilt(N(d), [60, 300], 'band') * .8; cr = loopfilt((rng.random(int(d * SR)) > .99965) * rng.uniform(.3, 1, int(d * SR)) * 40, [900, 5000], 'band'); save('Fire_Loop', x * .3 + cr, .4)


# ------------------------------------------------------------------------------------------------ music
def music():
    A = 73.42                                    # D2; scale used: D Eb G A Bb (a dark pentatonic) with passing C
    st = lambda k: A * 2 ** (k / 12)
    # ---- calm: mountain at dusk
    d = 48.0; n = int(d * SR); x = np.zeros((n, 2)); t = T(d); dr = sum(np.sin(TAU * round(f * d) / d * t + p) * a for f, p, a in ((A / 2, 0, .5), (A, 1, .35), (A * 1.5, 2, .16), (A * 2.003, .5, .10))) * (.7 + .3 * np.sin(TAU * t * 2 / d)); x += (dr * .22)[:, None]
    seq = [(1.0, 24, 0), (2.6, 19, 0), (3.4, 20, -1), (5.4, 19, 0), (8.2, 12, 0), (9.8, 15, 0), (10.4, 13, 0), (12.6, 12, 0), (16.0, 27, 0), (17.2, 24, -2), (19.0, 19, 0), (20.0, 20, -1), (22.2, 12, 0), (25.6, 24, 0), (26.2, 25, -1), (28.6, 19, 0), (30.2, 15, 0), (31.0, 13, 0), (33.6, 12, 0), (37.6, 7, 0), (39.4, 8, -1), (41.8, 0, 0)]
    for a, k, b in seq: y = pluck(st(k) * 2, 3.2, .45, b); p = .5 + .2 * np.sin(a); put(x[:, 0], a, y, .5 * (1 - p), True); put(x[:, 1], a, y, .5 * p, True); put(x[:, 0], a + .02, pluck(st(k), 2.8, .3), .16, True)
    for a in (0, 16, 32): y = bell(98, 7.0); [put(x[:, c], a, y, .10, True) for c in (0, 1)]
    for a, k in ((6, 0), (14, -2), (24, 0), (34, -4), (43, 0)): y = chant(st(k), 5.0); [put(x[:, c], a, y, .55, True) for c in (0, 1)]
    save('MusicCalm_Loop', wetloop(x, HALL, .55), .6)
    # ---- battle: drums, sanxian ostinato, great horns, chant. 16 bars of 4/4 at 132
    q = 60 / 132; bar = 4 * q; d = 24 * bar; n = int(d * SR); x = np.zeros((n, 2)); big, mid, hi, cl = drum(50, 1.6, .7, .42), drum(78, .9, .7, .22), drum(118, .6, .8, .13), clap()
    def st2(at, y, g, p=.5): put(x[:, 0], at, y, g * (1 - p) * 2, True); put(x[:, 1], at, y, g * p * 2, True)
    P1 = "B..b..B.B..b.bB."; P2 = "..mm..m...mm.m.m"; P3 = "h.hhh.h.h.hhhhhh"; rif = [0, 0, 12, 0, 1, 0, 12, 13, 0, 0, 12, 0, 8, 7, 5, 1]; rif2 = [0, 0, 12, 0, 15, 13, 12, 8, 7, 7, 12, 7, 8, 7, 5, 1]
    for b in range(24):
        s = b // 8; at0 = b * bar; full = b % 8 >= (4 if s == 0 else 0)
        for i in range(16):
            at = at0 + i * q / 4 + rng.normal() * .002; v = rng.uniform(.85, 1.1)
            if P1[i] in 'Bb': st2(at, big, (.50 if P1[i] == 'B' else .32) * v)
            if P2[i] == 'm' and b % 8 > 0: st2(at, mid, .26 * v, .36)
            if P3[i] == 'h' and (full or b % 2): st2(at, hi, .13 * v * (1.4 if i % 4 == 0 else 1), .64)
            if i in (4, 12): st2(at, cl, .16 * v, .55)
            if b % 8 != 7 or i < 8: r = (rif if b % 4 != 3 else rif2)[i]; y = pluck(st(r + 12), .42, .75, 0, .6) * np.linspace(1, .2, int(.42 * SR)); st2(at, y, (.20 if i % 4 else .28) * v, .42)
        if b % 8 == 7: [st2(at0 + 2 * q + i * q / 6, mid if i % 2 else hi, .10 + .025 * i, .3 + .03 * i) for i in range(12)]
        if b % 4 == 0: st2(at0, gong(66, 6.0), .16)
    for b, k, L in ((4, 0, 2), (6, -4, 2), (8, 0, 2), (10, 1, 1), (11, -2, 1), (12, -4, 2), (14, -5, 1.6), (16, 0, 2), (18, 3, 1), (19, 1, 1), (20, -4, 2), (22, -2, 1), (23, -5, .9)): y = horn(st(k), L * bar * .96); st2(b * bar, y, .16, .45); st2(b * bar, horn(st(k + 7), L * bar * .96), .09, .6); st2(b * bar, horn(st(k - 12), L * bar * .96), .13)
    for b in range(8, 24): y = chant(st((0, 0, 1, 0, -4, -4, -2, -5)[b % 8]) * 2, bar * .92, ((560, 1), (900, .7), (2600, .2))); st2(b * bar, y, .75, .5)
    lead = [(16, 24), (16.75, 25), (17, 24), (17.5, 19), (18, 20), (18.5, 19), (18.75, 15), (19, 13), (20, 12), (20.75, 13), (21, 15), (21.5, 19), (22, 20), (22.5, 24), (22.75, 25), (23, 24)]
    for b, k in lead: [st2(b * bar + j * q / 4, pluck(st(k + 12), .5, .8, -1 if j == 0 else 0, .3), .17 * (1 - j * .12), .62) for j in range(3)]
    save('MusicBattle_Loop', np.tanh(wetloop(x, verb(1.8, 4200, 9), .26) * 1.15), .82); y = np.zeros((int(7 * SR), 2)); [put(y[:, c], 0, big * .8 + 0, 1) for c in (0, 1)]; [put(y[:, c], .0, gong(70, 6.5), .6) for c in (0, 1)]; [put(y[:, c], .25 + i * .5, pluck(st(k) * 2, 3, .5, b), .6) for c in (0, 1) for i, (k, b) in enumerate(((12, 0), (15, 0), (19, -1), (24, 0)))]; save('Victory', wet(y, HALL, .5), .8)


sfx(); ambience(); music()
