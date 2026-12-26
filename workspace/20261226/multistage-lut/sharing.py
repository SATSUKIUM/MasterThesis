"""式Aの組を保つ置換と、16入力表を共有した各区画の全アドレスを検算する。"""
from itertools import permutations, product
from math import factorial

pairs = [(2*i, 2*i+1) for i in range(5)]
orders = set()
for perm in permutations(pairs):
    for steps in product((1, -1), repeat=5):
        order = tuple(pair[::step] for pair, step in zip(perm, steps))
        assert sorted(tuple(sorted(pair)) for pair in order) == pairs
        orders.add(order)
assert len(orders) == factorial(5) * 2**5 == 3840


def direct(start, count, z):
    # Direct16では未ヒットを1とする。
    mask = 0
    for j in range(count):
        if not z & (3 << (2*j)):
            mask |= 1 << ((start+j) % 4)
    return mask


def common(z):
    # 下位4組と上位4組の寄与をグループごとに論理和でまとめる。
    hit = ~z
    return sum(((hit >> (2*g)) & 3 == 3 or (hit >> (8+2*g)) & 3 == 3) << g
               for g in range(4))


lut = [common(z) for z in range(2**16)]
for z, result in enumerate(lut):
    assert direct(0, 8, z) == direct(8, 8, z) == result
    assert direct(16, 4, z) == lut[z | 0xff00]
assert 4*len(lut) == 256*1024
print("3,840 pair-preserving permutations and 65,536 addresses per partition OK")
