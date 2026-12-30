"""付録10-6の小さな例を、TeXのビルドとは独立に全数照合する。"""
from itertools import permutations, product

# 低位ビットから A, L1, R1, L2, R2
front1 = [0, 1, 0, 1, 0, 1, 2, 3]
front2 = [0, 0, 0, 2]
parent = [0, 0, 0, 1]


def reference(x):
    a, l1, r1, l2, r2 = [(x >> i) & 1 for i in range(5)]
    pair = (l1 and r1) or (l2 and r2)
    return a + 2 * pair, a and pair


def trace(order):
    q1 = q2 = mask = 0
    for i in order:
        if i < 3:
            q1 |= 1 << i
            m = front1[q1]
        else:
            q2 |= 1 << (i - 3)
            m = front2[q2]
        mask |= m
        yield q1, q2, m, mask


def check_example():
    count = 0
    for x in range(32):
        mask, verdict = reference(x)
        assert mask == front1[x & 7] | front2[x >> 3]
        assert parent[mask] == verdict
        for order in permutations(i for i in range(5) if x & (1 << i)):
            accumulated = 0
            for q1, q2, m, accumulated in trace(order):
                assert accumulated == reference(q1 | (q2 << 3))[0]
            assert accumulated == mask
            count += 1
    assert count == 326
    assert list(trace([1, 3, 0, 4, 2])) == [
        (2, 0, 0, 0), (2, 1, 0, 0), (3, 1, 1, 1), (3, 3, 2, 3), (7, 3, 3, 3)]
    assert reference(0b00111)[0] == reference(0b11111)[0] == 3
    print("5 inputs: 32 assignments, 326 orders, parent masks and outputs OK")


def rows(cross):
    pairs = list(product((0, 1), repeat=2))
    def coincidence(a, b, c, d):
        return int((a and c) or (b and d)) if cross else int((a and b) or (c and d))
    return ["".join(str(coincidence(*x, *y)) for y in pairs) for x in pairs]


def check_cuts():
    assert rows(False) == ["0001", "0001", "0001", "1111"]
    assert rows(True) == ["0000", "0101", "0011", "0111"]
    # 4 + 5 個の親の式を、4入力と6入力の表へ分解
    first = [int(q != 0) for q in range(16)]
    last = [int(q == 1) for q in range(64)]
    for bits in product((0, 1), repeat=9):
        x = sum(b << i for i, b in enumerate(bits))
        key = first[x & 15] | ((x >> 4) << 1)
        assert last[key] == (any(bits[:4]) and not any(bits[4:]))
    print("Two cuts and 512 assignments of the 9-parent example OK")


def check_fusion():
    # 3入力1出力の全真理値表で、すべての入力順に対する一致と局所条件を比較
    for table in product((0, 1), repeat=8):
        monotone = all(table[x] <= table[x | (1 << i)] for x in range(8) for i in range(3))
        correct = True
        for order in permutations(range(3)):
            x = result = 0
            correct &= result == table[0]
            for i in order:
                x |= 1 << i
                result |= table[x]
                correct &= result == table[x]
        assert correct == (monotone and table[0] == 0)
    assert sum(1 for x in range(256) for i in range(8) if not x & (1 << i)) == 1024
    # B AND NOT C, Bを低位ビットとする。前段のOR蓄積だけが順序に依存する。
    lut = [0, 1, 0, 0]
    assert (lut[1] | lut[3], lut[2] | lut[3]) == (1, 0)
    # NOT の立ち上がりは最後の非零ビンの次にある。
    levels = [not (3 <= t <= 5) for t in range(10)]
    assert [t for t in range(1, 10) if levels[t] and not levels[t-1]] == [6]
    print("Fusion equivalence for 256 truth tables and 1024 adjacent 8-bit pairs OK")


if __name__ == "__main__":
    check_example()
    check_cuts()
    check_fusion()
