"""固定順 ABCDE の縦続LUT。最小容量を動的計画法と全分割の列挙で照合する。"""
from itertools import product
from math import inf

def f(a, b, c, d, e):
    return ((a & b) | (c & d)) & e

N = 5
values = tuple(f(*x) for x in product(range(2), repeat=N))
counts = []
for j in range(N + 1):
    stride = 2 ** (N-j)
    counts.append(len({values[k:k+stride] for k in range(0, len(values), stride)}))
w = [(r-1).bit_length() for r in counts]
w[-1] = 1
assert counts == [1, 2, 2, 3, 2, 2]
assert w == [0, 1, 1, 2, 1, 1]

def dynamic(limit):
    costs = [0]
    for j in range(1, N + 1):
        costs.append(min((costs[i] + w[j] * 2 ** (w[i] + j-i)
                          for i in range(j) if w[i] + j-i <= limit), default=inf))
    return costs

def all_partitions(limit):
    for flags in product(range(2), repeat=N-1):
        cuts = [0] + [j for j, flag in enumerate(flags, 1) if flag] + [N]
        stages = list(zip(cuts, cuts[1:]))
        if all(w[i] + j-i <= limit for i, j in stages):
            yield (sum(w[j] * 2 ** (w[i] + j-i) for i, j in stages), cuts)

for limit in range(1, N + 1):
    choices = list(all_partitions(limit))
    assert min((cost for cost, _ in choices), default=inf) == dynamic(limit)[-1]
assert dynamic(3) == [0, 2, 4, 12, 12, 16]
assert dynamic(2)[-1] == inf
assert min(all_partitions(3)) == (16, [0, 2, 4, 5])
assert len(list(all_partitions(5))) == 16
print("ABCDE: residual counts", counts, "minimum bits for K=3", dynamic(3))
