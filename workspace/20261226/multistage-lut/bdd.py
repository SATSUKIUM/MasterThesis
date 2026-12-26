"""付録Eの縦続LUTを分解表から構成し、各入力の判定値と表容量を検算する。"""
from itertools import product


def trigger(order, values):
    x = dict(zip(order, values))
    return ((x['A'] & x['B']) | (x['C'] & x['D'])) & x['E']


def verify(blocks, expected_states, expected_bits):
    order = ''.join(blocks)
    inputs = tuple(product((0, 1), repeat=len(order)))
    outputs = tuple(trigger(order, row) for row in inputs)
    # 各状態の真理値表を新たな入力ビットの値で分割し、同じ部分表を統合する。
    states = [outputs]
    tables = []
    bits = []
    counts = []
    for block in blocks:
        size = 1 << len(block)
        rows = [state[i:i+len(state)//size] for state in states
                for i in range(0, len(state), len(state)//size)]
        next_states = sorted(set(rows))
        tables.append([next_states.index(row) for row in rows])
        counts.append(len(next_states))
        bits.append((len(next_states)-1).bit_length() * size *
                    (1 << (len(states)-1).bit_length()))
        states = next_states
    assert counts == expected_states and bits == expected_bits
    assert states == [(0,), (1,)]
    for row, expected in zip(inputs, outputs):
        offset = state = 0
        for block, table in zip(blocks, tables):
            address = state
            for value in row[offset:offset+len(block)]:
                address = 2*address + value
            offset += len(block)
            state = table[address]
        assert state == expected
    print(blocks, counts, bits, sum(bits), "bits, all inputs OK")


if __name__ == '__main__':
    verify(('AB', 'CD', 'E'), [2, 2, 2], [4, 8, 4])
    verify(('AC', 'BD', 'E'), [4, 2, 2], [8, 16, 4])
