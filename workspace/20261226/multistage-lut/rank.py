"""付録Eの二つの分解表について実数, GF(2), ブールランクと最小幅を検算する。"""
from itertools import combinations, permutations, product


def determinant(rows, cols, matrix):
    value = 0
    for order in permutations(cols):
        term = 1
        for i, j in zip(rows, order):
            term *= matrix[i][j]
        parity = sum(x > y for x, y in combinations(order, 2))
        value += term * (-1)**parity
    return value


def field_ranks(matrix):
    real = gf2 = 0
    for k in range(1, 5):
        for rows, cols in product(combinations(range(4), k), repeat=2):
            d = determinant(rows, cols, matrix)
            if d:
                real = k
            if d % 2:
                gf2 = k
    return real, gf2


def ranks(matrix):
    real, gf2 = field_ranks(matrix)
    # 各項を16ビットのマスクで表し、1項または2項で実現できるか調べる。
    def mask(f):
        return sum(f(i, j) << (4*i+j) for i, j in product(range(4), repeat=2))
    terms = {mask(lambda i, j: (u >> i) & (v >> j) & 1)
             for u, v in product(range(16), repeat=2)}
    target = mask(lambda i, j: matrix[i][j])
    assert target not in terms
    assert any(a | b == target for a, b in product(terms, repeat=2))
    return real, gf2, 2, (len(set(matrix))-1).bit_length()


left = [tuple(int(i == 3 or j == 3) for j in range(4)) for i in range(4)]
right = [tuple(int(bool(i & j)) for j in range(4)) for i in range(4)]
assert determinant(range(1, 4), range(1, 4), right) == -1
assert ranks(left) == (2, 2, 2, 1)
assert ranks(right) == (3, 3, 2, 2)
xor = [tuple((i & j).bit_count() % 2 for j in range(4)) for i in range(4)]
assert determinant(range(1, 4), range(1, 4), xor) == -2
assert field_ranks(xor) == (3, 2)
assert len(set(xor)) == 4
assert [(i, j) for i, j in product(range(4), repeat=2)
        if xor[i][j] != right[i][j]] == [(3, 3)]
print("LUT chart ranks OK, XOR ranks (3, 2), width 2")
