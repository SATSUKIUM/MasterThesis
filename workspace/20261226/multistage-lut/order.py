"""式A、1組を分けずに8組, 8組, 4組を割り当てる全配分の検算。"""
from itertools import product
from collections import Counter


def masks(counts):
    # 区画に1組以上あるグループは、互いに独立に0, 1を取れる。
    return list(product(*(range(1 + (n > 0)) for n in counts)))


def decision(u, v):
    a, b, c, d = [x | y for x, y in zip(u, v)]
    return (a & b) | (c & d)


def rows(counts):
    rest = masks([5 - n for n in counts])
    return len({tuple(decision(u, v) for v in rest) for u in masks(counts)})


def width(r):
    return (r - 1).bit_length()


def distributions(total):
    return [a for a in product(range(6), repeat=4) if sum(a) == total]


def allocations():
    # 各区画内の並びは分解表の行または列の置換にしか影響しない。
    big = distributions(8)
    for a, b in product(big, repeat=2):
        c = tuple(5 - x - y for x, y in zip(a, b))
        if min(c) >= 0:
            yield a, b, c


r = {a: rows(a) for n in [4, 8] for a in distributions(n)}
cases = [
    ([(2, 2, 2, 2), (2, 2, 2, 2), (1, 1, 1, 1)], [10, 10, 10]),
    ([(5, 3, 0, 0), (0, 2, 5, 1), (0, 0, 0, 4)], [3, 5, 2]),
    ([(5, 3, 0, 0), (0, 0, 5, 3), (0, 2, 0, 2)], [3, 3, 4]),
]
for triple, expected in cases:
    assert [sum(x) for x in triple] == [8, 8, 4]
    assert [sum(x) for x in zip(*triple)] == [5] * 4
    assert [r[a] for a in triple] == expected
    print(triple, expected, [width(v) for v in expected])
widths = Counter(sum(width(r[a]) for a in triple) for triple in allocations())
print(widths, sum(widths.values()))
assert (sum(widths.values()), min(widths), widths[6]) == (2557, 6, 96)


def storage(bits):
    return sum(b * (1 << n) for b, n in zip(bits, (16, 16, 8)))


assert storage((2, 3, 1)) == 327936
assert storage((2, 3, 1)) - storage((2, 2, 2)) == 65280
costs = Counter()
for triple in allocations():
    bits = tuple(width(r[a]) for a in triple)
    costs[storage(bits), sum(bits)] += 1
best = min(cost for cost, _ in costs)
assert best == 262656
assert {w: n for (cost, w), n in costs.items() if cost == best} == {6: 24}
print("minimum front-end storage:", best, "bits in 24 allocations")
