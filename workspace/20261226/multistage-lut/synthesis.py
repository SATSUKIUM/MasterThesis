"""縦続LUTの最小容量と、固定順の全4入力関数の実現可能条件を全分割で照合する。"""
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
    assert bool(choices) == (max(w[:-1]) < limit)
assert dynamic(3) == [0, 2, 4, 12, 12, 16]
assert dynamic(2)[-1] == inf
assert min(all_partitions(3)) == (16, [0, 2, 4, 5])
assert len(list(all_partitions(5))) == 16
print("ABCDE: residual counts", counts, "minimum bits for K=3", dynamic(3))


def verify_feasibility(n):
    # 各分割を構成する段の始点と終点。段数の制約は設けない。
    partitions = []
    for flags in product(range(2), repeat=n-1):
        cuts = [0] + [j for j, flag in enumerate(flags, 1) if flag] + [n]
        partitions.append(list(zip(cuts, cuts[1:])))
    # 固定順の真理値表を整数のビット列として列挙する。定数関数も含む。
    for table in range(1 << (1 << n)):
        widths = [0]
        for j in range(1, n):
            length = 1 << (n-j)
            mask = (1 << length) - 1
            rows = {(table >> (i*length)) & mask for i in range(1 << j)}
            widths.append((len(rows)-1).bit_length())
        # 全分割で必要な最大アドレス幅を求め、その最小値を条件式と比較する。
        required = min(max(widths[i] + j-i for i, j in stages)
                       for stages in partitions)
        assert required == 1 + max(widths), (table, widths, required)
    print(n, "inputs:", 1 << (1 << n), "functions,", len(partitions), "partitions OK")


verify_feasibility(4)
