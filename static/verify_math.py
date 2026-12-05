"""Check the finite examples used by the narration and static scenes."""

from collections import deque
from itertools import permutations


def length(w):
    return sum(w[i] > w[j] for i in range(len(w)) for j in range(i + 1, len(w)))


def swap(w, i, j):
    """Swap one-based positions: right multiplication by (i j)."""
    values = list(w)
    values[i - 1], values[j - 1] = values[j - 1], values[i - 1]
    return tuple(values)


def rank(w, p, q):
    """R_w(p, q): first p output rows and first q input columns."""
    return sum(value <= p for value in w[:q])


def column_matrix(w):
    """P_w has its i-th column equal to e_{w(i)}."""
    return tuple(
        tuple(int(row == value) for value in w)
        for row in range(1, len(w) + 1)
    )


def compose(u, v):
    """(uv)(i) = u(v(i))."""
    return tuple(u[value - 1] for value in v)


def matmul(a, b):
    return tuple(
        tuple(sum(x * y for x, y in zip(row, col)) for col in zip(*b))
        for row in a
    )


def pairing(w, a, b):
    return sum(a[i] * b[value - 1] for i, value in enumerate(w))


def check_swap_loss():
    arrays = ((-3, -1, 2, 4), (-2, -2, 1, 1), (1, 1, 1, 1))
    for w in permutations(range(1, 5)):
        for i in range(4):
            for j in range(i+1, 4):
                if w[i] >= w[j]:
                    continue
                other = swap(w, i+1, j+1)
                for a in arrays:
                    for b in arrays:
                        loss = pairing(w, a, b) - pairing(other, a, b)
                        assert loss == (a[j]-a[i]) * (b[w[j]-1]-b[w[i]-1]) >= 0
                        assert (loss == 0) == (a[i] == a[j] or b[w[i]-1] == b[w[j]-1])


def check_order(n):
    vertices = list(permutations(range(1, n + 1)))
    edges = {
        w: [
            swap(w, i, j)
            for i in range(1, n + 1)
            for j in range(i + 1, n + 1)
            if length(swap(w, i, j)) == length(w) + 1
        ]
        for w in vertices
    }
    comparisons = 0
    for u in vertices:
        matrix_u = column_matrix(u)
        assert all(
            matrix_u[u[i] - 1][i] == 1 for i in range(n)
        )
        for p in range(n + 1):
            for q in range(n + 1):
                assert rank(u, p, q) == sum(
                    sum(row[:q]) for row in matrix_u[:p]
                )
        reachable = {u}
        pending = deque([u])
        while pending:
            for v in edges[pending.popleft()]:
                if v not in reachable:
                    reachable.add(v)
                    pending.append(v)
        for v in vertices:
            assert column_matrix(compose(u, v)) == matmul(
                matrix_u, column_matrix(v)
            )
            rank_comparison = all(
                rank(u, p, q) >= rank(v, p, q)
                for p in range(n + 1)
                for q in range(n + 1)
            )
            assert (v in reachable) == rank_comparison, (u, v)
            for p in range(n + 1):
                for q in range(n + 1):
                    a = tuple(int(i > q) for i in range(1, n + 1))
                    b = tuple(int(i > p) for i in range(1, n + 1))
                    for w in (u, v):
                        assert pairing(w, a, b) == n - p - q + rank(w, p, q)
            comparisons += 1
    return sum(map(len, edges.values())), comparisons


def main():
    for n, expected_edges in ((3, 8), (4, 58)):
        edge_count, comparisons = check_order(n)
        assert edge_count == expected_edges
        print(
            f"S_{n}: {edge_count} covers; all {comparisons} ordered pairs "
            "agree with the rank criterion; all staircase counts agree."
        )
        print("Column matrices: P_uv = P_u P_v and northwest point counts agree.")

    u, v = (1, 3, 2), (2, 1, 3)
    for a, expected in (((0, 0, 1), (0, 1)), ((0, 1, 1), (2, 1))):
        assert (pairing(u, a, a), pairing(v, a, a)) == expected
    print("Incomparability: the two nondecreasing examples give (0, 1) and (2, 1).")
    # Rates are integer percentages: the dot products below are savings in cents.
    rates = (10, 20, 30)
    for prices, expected in (((10, 20, 40), (1500, 1600)), ((10, 30, 40), (1800, 1700))):
        assert (pairing(u, prices, rates), pairing(v, prices, rates)) == expected
    print("Coupon witnesses: 132 vs 213 saves 15 < 16, then 18 > 17 yuan with the same coupons.")
    check_swap_loss()
    print("Swap loss: factorization, sign and equality cases pass for S_4 test arrays.")

    chain = ((3, 1, 2, 4), (3, 2, 1, 4), (3, 2, 4, 1), (3, 4, 2, 1))
    assert tuple(map(length, chain)) == (2, 3, 4, 5)
    assert swap(chain[0], 2, 4) == chain[-1]
    for a, b, positions in zip(chain, chain[1:], ((2, 3), (3, 4), (2, 3))):
        assert swap(a, *positions) == b
    assert rank(chain[0], 2, 2) == 1
    # Asymmetric thresholds on a non-involution detect accidental transposition.
    assert column_matrix(chain[0]) == (
        (0, 1, 0, 0),
        (0, 0, 1, 0),
        (1, 0, 0, 0),
        (0, 0, 0, 1),
    )
    assert rank(chain[0], 1, 2) == 1
    assert rank(chain[0], 2, 1) == 0
    a, b = (0, 0, 1, 1), (0, 1, 1, 1)
    matrix_w = column_matrix(chain[0])
    assert pairing(chain[0], a, b) == sum(
        b[row] * matrix_w[row][col] * a[col]
        for row in range(4) for col in range(4)
    ) == 2
    assert pairing(chain[0], a, b) == 4 - 1 - 2 + rank(chain[0], 1, 2)
    print("V03/V05: swap, cover chain, lengths, and the four-dot example pass.")
    print("Transpose regression: R_3124(1,2)=1, R_3124(2,1)=0, F=b^T P_w a=2.")

    # Same endpoints do not identify braids: sigma_1^2 has exponent sum 2.
    assert swap(swap((1, 2, 3), 1, 2), 1, 2) == (1, 2, 3)
    print("V06: two adjacent swaps induce the identity endpoint permutation.")


if __name__ == "__main__":
    main()
