"""付録Eの論理式とLUT容量の検算。計測は行わない。"""
from itertools import product
from math import ceil

def trigger(mask):
    g = [(mask >> i) & 1 for i in range(4)]
    return (g[0] and g[1]) or (g[2] and g[3])

def rows(f, n):
    return len({tuple(f(x, y) for y in range(n)) for x in range(n)})

assert rows(lambda x, y: bool(x & y), 16) == 16
def complete_pair(x):
    return bool(x & (x >> 1) & 5)

assert rows(lambda x, y: complete_pair(x) or complete_pair(y), 16) == 2
assert rows(lambda x, y: trigger(x | y), 16) == 10
for v in range(16):
    assert trigger(v) == ((v & 3) == 3 or (v & 12) == 12)
for width, kib in [(4, 0.625), (8, 5), (16, 768)]:
    count = ceil(40 / width)
    assert count * 2**width * 4 == kib * 1024
    for start in range(0, 40, width):
        pairs = min(width, 40 - start) // 2
        masks = set()
        for z in range(2**width):
            occupied = (~z) & ((1 << (2*pairs)) - 1)
            direct = 0
            for j in range(pairs):
                if not z & (3 << (2*j)):
                    direct |= 1 << ((start//2 + j) % 4)
            cuda = 0
            for i in range(0, 2*pairs, 2):
                if (occupied >> i) & (occupied >> (i+1)) & 1:
                    cuda |= 1 << (((start+i)//2) % 4)
            assert direct == cuda
            masks.add(direct)
        if width == 16:
            assert len(masks) == 16
for a, b, c in product(range(16), repeat=3):
    assert trigger(a | b | c) == trigger(sum(
        1 << g for g in range(4) if any(m & (1 << g) for m in (a,b,c))))
assert (2 * 2**16 + 2**8) * 4 == 513 * 1024
assert 2**40 == 128 * 8 * 2**30
assert 4*2**10 + 16 == 4112 and 2**10 + 16 == 1040
assert 20*4 + 4*32 + 16 == 224 and 4 + 32 + 16 == 52
print("OK")

# 5入力の例。添字を二進数順に取る。
p = [(1, 0)] * 3 + [(0, 1)]
h = [(0, 1), (1, 1)]
m = [[sum(p[i][u] * h[u][v] * p[j][v]
          for u, v in product(range(2), repeat=2))
      for j in range(4)] for i in range(4)]
other = [[0, 0, 0, 0], [0, 1, 0, 1], [0, 0, 1, 1], [0, 1, 1, 1]]
pair = [0, 0, 0, 1]
last = [0, 0, 0, 1, 0, 1, 0, 1]
for a, b, c, d, e in product(range(2), repeat=5):
    i, j = 2*a + b, 2*c + d
    g = (a & b) | (c & d)
    assert g == m[i][j] == other[2*a+c][2*b+d]
    assert (g & e) == pair[2*m[i][j]+e] == last[4*pair[i]+2*pair[j]+e]
    assert (g & e) == pair[2*h[pair[i]][pair[j]]+e]
print("5-input LUTs and matrix product OK")
