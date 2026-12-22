"""Flat helpers for effects."""
from kit import *
b = B(); b.q((0, -.5, -.5), (0, .5, -.5), (0, .5, .5), (0, -.5, .5), 'Puff', [(0, 0), (1, 0), (1, 1), (0, 1)]); b.save('fx', 'FXQuad')
b = B(); L = .05
for i in range(4):
    for s in (-1, 1): x0, x1 = -L + i * L / 2, -L + (i + 1) * L / 2; w = lambda x: L * .5 * math.sqrt(max(0, 1 - (x / L) ** 2)); z = lambda x: .012 * (x / L) ** 2; b.q((x0, 0, z(x0)), (x1, 0, z(x1)), (x1, s * w(x1), z(x1) + .006), (x0, s * w(x0), z(x0) + .006), 'FallLeaf', [(0, 0), (1, 0), (1, 1), (0, 1)])
b.save('fx', 'FXLeaf')
