"""式Aの前段だけに16 KiBを割り当てた設計例の検算。"""
from itertools import combinations
from math import ceil

budget = 16 * 1024
candidates = [(ceil(40 / w), w) for w in (4, 8, 16)
              if 4 * ceil(40 / w) * 2**w <= budget]
assert min(candidates) == (5, 8)
aligned = {}
for q in range(1, 6):
    sizes = []
    for cuts in combinations(range(1, 20), q - 1):
        groups = [b-a for a, b in zip((0,) + cuts, cuts + (20,))]
        size = 4 * sum(4**n for n in groups)
        sizes.append(size)
        if 16 in cuts:
            # ワード境界で必ず区切る。第1ワードに割り当てた参照回数別に集計する。
            key = (q, cuts.index(16) + 1)
            aligned[key] = min(aligned.get(key, size), size)
    best = min(sizes)
    if q == 3:
        assert best == 144 * 1024
    if q < 4:
        assert best > budget
    elif q == 4:
        assert best == budget
assert aligned[4, 1] == 4 * (4**16 + 4**2 + 2*4)
assert aligned[4, 2] == 4 * (2*4**8 + 2*4**2)
assert aligned[4, 3] == 25 * 1024
assert min(size for (q, _), size in aligned.items() if q <= 4) == 25 * 1024
assert min(size for (q, _), size in aligned.items() if q == 5) == 5 * 1024
print("32-bit boundary: minimum 25 KiB for 4 lookups, 5 KiB for 5")
print("16 KiB: uniform Direct candidates 5 lookups, arbitrary whole pairs 4 lookups")
