"""式Aの前段だけに16 KiBを割り当てた設計例の検算。"""
from itertools import combinations
from math import ceil

budget = 16 * 1024
candidates = [(ceil(40 / w), w) for w in (4, 8, 16)
              if 4 * ceil(40 / w) * 2**w <= budget]
assert min(candidates) == (5, 8)
for q in range(1, 5):
    sizes = []
    for cuts in combinations(range(1, 20), q - 1):
        groups = [b-a for a, b in zip((0,) + cuts, cuts + (20,))]
        sizes.append(4 * sum(4**n for n in groups))
    best = min(sizes)
    if q == 3:
        assert best == 144 * 1024
    if q < 4:
        assert best > budget
    else:
        assert best == budget
print("16 KiB: uniform Direct candidates 5 lookups, arbitrary whole pairs 4 lookups")
