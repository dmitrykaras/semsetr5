#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Аналитический расчёт характеристик CDN-сети (разомкнутая сеть Джексона).

Модель: три edge-сервера (M/M/1) и один Origin-сервер (M/M/1).
Параметры задания: lambda = 2000 запросов/с; каждый edge-сервер
mu = 800 запросов/с; Origin mu = 600 запросов/с; время передачи
edge - Origin t_net = 10 мс в одну сторону; доля попаданий P_hit.

Программа вычисляет загрузку узлов, средние времена пребывания и
число заявок (закон Литтла), проверяет условие устойчивости и
сравнивает результаты с данными имитации в GPSS World.
"""

import math

LAMBDA = 2000.0        # интенсивность входного потока, запросов/с
M_EDGE = 800.0         # производительность edge-сервера, запросов/с
M_ORIGIN = 600.0       # производительность Origin-сервера, запросов/с
EDGES = 3              # число edge-серверов
T_NET = 10.0           # время передачи в одну сторону, мс
P_HIT = (0.7, 0.8, 0.9)
# средние значения времени отклика по 10 прогонам GPSS World, мс
GPSS_T = {0.7: 85.869, 0.8: 12.375, 0.9: 9.631}


def node(lam, mu):
    """Характеристики узла M/M/1: rho, T (мс), L."""
    rho = lam / mu
    if rho >= 1.0:
        return rho, math.inf, math.inf
    t = 1000.0 / (mu - lam)
    return rho, t, rho / (1.0 - rho)


def network(p_hit):
    """Характеристики сети Джексона для заданной доли попаданий."""
    lam_e = LAMBDA / EDGES
    rho_e, t_e, l_e = node(lam_e, M_EDGE)
    lam_o = LAMBDA * (1.0 - p_hit)
    rho_o, t_o, l_o = node(lam_o, M_ORIGIN)
    r = dict(rho_e=rho_e, t_e=t_e, l_e=l_e, lam_e=lam_e,
             rho_o=rho_o, t_o=t_o, l_o=l_o, lam_o=lam_o)
    if math.isinf(t_o):
        r["t"] = math.inf
    else:
        r["t"] = t_e + (1.0 - p_hit) * (t_o + 2.0 * T_NET)
    return r


def little_check(p_hit=0.8, tol=1e-9):
    """Проверка закона Литтла L = lambda * T для каждого узла."""
    r = network(p_hit)
    le = r["lam_e"] * (r["t_e"] / 1000.0)
    lo = r["lam_o"] * (r["t_o"] / 1000.0)
    ok = abs(le - r["l_e"]) < tol and abs(lo - r["l_o"]) < tol
    return ok, (r["l_e"], le), (r["l_o"], lo)


def reproducibility(p_hit=0.8):
    """Повторный расчёт должен давать те же значения."""
    a, b = network(p_hit), network(p_hit)
    return all(abs(a[k] - b[k]) < 1e-12 for k in ("t", "l_e", "l_o"))


def main():
    print("Расчёт характеристик разомкнутой сети Джексона (CDN)")
    print("lambda = %.0f 1/с; mu_edge = %.0f 1/с; mu_origin = %.0f 1/с; "
          "t_net = %.0f мс" % (LAMBDA, M_EDGE, M_ORIGIN, T_NET))
    print()
    print(" P_hit   rho_e   rho_o   T_аналит, мс   T_GPSS, мс   откл., %")
    for p in P_HIT:
        r = network(p)
        t = r["t"]
        tg = GPSS_T[p]
        dev = "-" if math.isinf(t) else "%+.2f" % ((tg - t) / t * 100.0)
        print(" % .2f   %.3f   %.3f   %12s   %10.3f   %8s" % (
            p, r["rho_e"], r["rho_o"],
            "неуст." if math.isinf(t) else "%.3f" % t, tg, dev))
    print()
    ok, e_pair, o_pair = little_check(0.8)
    print("Закон Литтла при P_hit = 0,80:")
    print("  L_e = rho_e/(1 - rho_e) = %.4f;  lambda_e * T_e = %.4f" % e_pair)
    print("  L_o = rho_o/(1 - rho_o) = %.4f;  lambda_o * T_o = %.4f" % o_pair)
    print("  проверка: %s" % ("выполняется" if ok else "НАРУШЕНА"))
    print("  воспроизводимость: %s" % (
        "повторный расчёт совпадает" if reproducibility(0.8) else "РАСХОЖДЕНИЕ"))
    print()
    print("Условие устойчивости: P_hit > 1 - mu_origin/lambda = %.3f" %
          (1.0 - M_ORIGIN / LAMBDA))


if __name__ == "__main__":
    main()
