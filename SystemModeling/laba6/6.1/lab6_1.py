import numpy as np

K = 3  # порядок распределения Эрланга

def tier_states(j, n, k=K):
    # микросостояния яруса j: векторы (m1..mk), сумма = min(j, n)
    s = min(j, n)
    res = []

    def rec(prefix, left, pos):
        if pos == k - 1:
            res.append(tuple(prefix + [left]))
            return
        for m in range(left, -1, -1):
            rec(prefix + [m], left - m, pos + 1)

    rec([], s, 0)
    return res

def build(lam, b, n, R, k=K):
    # возвращает states, A, B, C, D для ярусов j = 0..R
    nu = k / b  # интенсивность одной фазы
    states = [tier_states(j, n, k) for j in range(R + 1)]
    idx = [{s: i for i, s in enumerate(st)} for st in states]
    A, B, C, D = {}, {}, {}, {}

    for j in range(R + 1):
        h = len(states[j])
        Cj = np.zeros((h, h))
        Aj = np.zeros((h, len(states[j + 1]))) if j < R else None
        Bj = np.zeros((h, len(states[j - 1]))) if j > 0 else None

        for r, m in enumerate(states[j]):
            # прибытие: ярус j -> j+1
            if j < R:
                if j < n:  # свободный канал: фаза 1
                    m2 = (m[0] + 1,) + m[1:]
                else:  # каналы заняты: в очередь
                    m2 = m
                Aj[r, idx[j + 1][m2]] += lam
            # смена фазы внутри яруса: i -> i+1
            for i in range(k - 1):
                if m[i] > 0:
                    m2 = list(m)
                    m2[i] -= 1
                    m2[i + 1] += 1
                    Cj[r, idx[j][tuple(m2)]] += m[i] * nu
            # завершение обслуживания: j -> j-1
            if j > 0 and m[k - 1] > 0:
                m2 = list(m)
                m2[k - 1] -= 1
                if j > n:  # заявка из очереди: фаза 1
                    m2[0] += 1
                Bj[r, idx[j - 1][tuple(m2)]] += m[k - 1] * nu

        A[j], B[j], C[j] = Aj, Bj, Cj
        out = Cj.sum(axis=1)
        if Aj is not None:
            out = out + Aj.sum(axis=1)
        if Bj is not None:
            out = out + Bj.sum(axis=1)
        D[j] = np.diag(out)
    return states, A, B, C, D


def show(name, M, rows, cols):
    print(f"\n{name}  [{M.shape[0]}x{M.shape[1]}]")
    print("cols:", cols)
    for lab, row in zip(rows, M):
        print(f"{str(lab):>10} |", " ".join(f"{x:7.3f}" for x in row))


if __name__ == "__main__":
    lam, b, n, R = 1.5, 1.0, 2, 4 # пример входных данных
    states, A, B, C, D = build(lam, b, n, R)
    np.set_printoptions(precision=3, suppress=True)
    print(f"M/E3/{n}: lam={lam}, b={b}, nu=3/b={3/b}, R={R}")
    for j in range(R + 1):
        print(f"\n ярус j={j}, h_j={len(states[j])}, состояния: {states[j]}")
        if A[j] is not None: show(f"A{j}", A[j], states[j], states[j + 1])
        if B[j] is not None: show(f"B{j}", B[j], states[j], states[j - 1])
        show(f"C{j}", C[j], states[j], states[j])
        show(f"D{j}", D[j], states[j], states[j])

    # контроль: баланс интенсивностей (сумма строк A+B+C - D = 0) и размеры
    for j in range(R + 1):
        tot = C[j].sum(1)
        if A[j] is not None: tot = tot + A[j].sum(1)
        if B[j] is not None: tot = tot + B[j].sum(1)
        assert np.allclose(tot, np.diag(D[j]))
    print("\nПроверка D_j = сумма строк A_j+B_j+C_j: OK")
