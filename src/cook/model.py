"""One cooking vessel, loads of crop residue that all differ, and four ways to choose the cooking time.
web/model.js is the same model."""
from math import cos, exp, log, pi, sqrt

RULES = ["same", "crop", "test", "sample"]
R = 0.008314


class Rng:
    def __init__(self, seed):
        self.s = seed & 0xFFFFFFFF

    def u(self):
        self.s = self.s + 0x6D2B79F5 & 0xFFFFFFFF
        t = (self.s ^ self.s >> 15) * (self.s | 1) & 0xFFFFFFFF
        t ^= t + ((t ^ t >> 7) * (t | 61) & 0xFFFFFFFF) & 0xFFFFFFFF
        return (t ^ t >> 14) / 4294967296

    def n(self):
        a = max(self.u(), 1e-12)
        return sqrt(-2 * log(a)) * cos(2 * pi * self.u())


def load(c, i):
    r, names = Rng(i * 7919 + 3), list(c["crops"])
    k = int(r.u() * len(names))
    crop, v = c["crops"][names[k]], c["variation"]
    x = {key: max(0.5, crop[key][0] + v * crop[key][1] * r.n()) for key in ("lignin", "xylan", "cellulose", "ash", "moisture")}
    slow = c["wet_slows"] * (x["moisture"] - 25) + c["ash_slows"] * (x["ash"] - 8)
    speed = crop["speed"] * exp(-slow + v * c["hidden"] * r.n())
    e = c["test_error"]
    seen = {key: x[key] + e[key] * r.n() for key in ("moisture", "ash", "lignin")}
    return {"i": i, "k": k, "crop": names[k], **x, "speed": speed, "seen": seen, "noise": r.n()}


def fast(c, what, t):
    """Speed of one reaction at minute t, compared with 140 C. The load heats up in a straight line."""
    temp = 30 + (c["temperature"] - 30) * min(1, t / c["heat_up"])
    return exp(-c["energy"][what] / R * (1 / (temp + 273.15) - 1 / 413.15))


def tables(c, last=420):
    """Cooking already done by minute t, for each reaction."""
    out = {}
    for w in c["rate"]:
        s, row = 0, [0]
        for t in range(last):
            s += c["rate"][w] * fast(c, w, t + 0.5)
            row.append(s)
        out[w] = row
    return out


def fibre_lignin(T, x, speed, t):
    li, xy, ce = (x[w] * exp(-speed * T[w][t]) for w in ("lignin", "xylan", "cellulose"))
    return 100 * li / (li + xy + ce)


def ready(c, T, x, speed):
    """First minute at which the fibre is down to the wanted lignin."""
    lo, hi = 0, len(T["lignin"]) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if fibre_lignin(T, x, speed, m) > c["target"]:
            lo = m
        else:
            hi = m
    return hi


def cook(c, T, x, stop):
    """What the load gives if the cook stops at this minute. Kilograms per tonne of dry crop."""
    li, xy, ce = (x[w] * exp(-x["speed"] * T[w][stop]) for w in ("lignin", "xylan", "cellulose"))
    free = 0
    for t in range(stop):
        out = x["xylan"] * (exp(-x["speed"] * T["xylan"][t]) - exp(-x["speed"] * T["xylan"][t + 1]))
        free = free * exp(-(T["spoil"][t + 1] - T["spoil"][t])) + out
    left = 100 * li / (li + xy + ce)
    d = left - c["target"]
    return {"stop": stop, "left": left, "grade": "raw" if d > c["band"] else "over" if d < -c["band"] else "good", "fibre": 10 * (li + xy + ce), "cellulose": 10 * ce, "xylan": 10 * free, "lignin": 10 * (x["lignin"] - li)}


def solve(A, b):
    n = len(b)
    M = [row[:] + [v] for row, v in zip(A, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i]))
        M[i], M[p] = M[p], M[i]
        for r in range(n):
            if r != i:
                f = M[r][i] / M[i][i]
                M[r] = [a - f * q for a, q in zip(M[r], M[i])]
    return [M[i][n] / M[i][i] for i in range(n)]


def row(x):
    s = x["seen"]
    return [1, x["k"] == 1, x["k"] == 2, s["moisture"], s["ash"], s["lignin"]]


def learn(c, T):
    """Learn from earlier loads: usual times, and how fast a load cooks given its quick test."""
    old = [load(c, 10000 + i) for i in range(c["train"])]
    best = [ready(c, T, x, x["speed"]) for x in old]
    mid = lambda v: sorted(v)[len(v) // 2]
    X, y = [row(x) for x in old], [log(x["speed"]) for x in old]
    n = len(X[0])
    A = [[sum(p[i] * p[j] for p in X) for j in range(n)] for i in range(n)]
    b = [sum(p[i] * q for p, q in zip(X, y)) for i in range(n)]
    w = solve(A, b)
    err = sqrt(sum((sum(a * q for a, q in zip(w, p)) - v) ** 2 for p, v in zip(X, y)) / len(y))
    return {"same": mid(best), "crop": [mid([t for t, x in zip(best, old) if x["k"] == k]) for k in range(len(c["crops"]))], "w": w, "err": err}


def stop_time(c, T, m, x, rule):
    if rule == "same":
        return m["same"]
    if rule == "crop":
        return m["crop"][x["k"]]
    guess = sum(a * q for a, q in zip(m["w"], row(x)))
    typical = c["crops"][x["crop"]]
    known = {"lignin": x["seen"]["lignin"], "xylan": typical["xylan"][0], "cellulose": typical["cellulose"][0]}
    if rule == "test":
        return ready(c, T, known, exp(guess))
    # take a fibre sample during the cook, then ask: how fast must this load be cooking?
    at = c["heat_up"] + c["sample_at"]
    got = fibre_lignin(T, x, x["speed"], at) * (1 + c["sample_error"] * x["noise"])
    lo, hi = -2.0, 2.0
    for _ in range(40):
        q = (lo + hi) / 2
        if fibre_lignin(T, known, exp(q), at) > got:
            lo = q
        else:
            hi = q
    return max(at + c["lab_minutes"], ready(c, T, known, exp(c["trust"] * lo + (1 - c["trust"]) * guess)))


def compare(c, loads=None):
    n = loads or c["loads"]
    T, out = tables(c), {}
    m = learn(c, T)
    xs = [load(c, i) for i in range(1, n + 1)]
    for r in RULES:
        got = [cook(c, T, x, stop_time(c, T, m, x, r)) for x in xs]
        mean = lambda k: sum(g[k] for g in got) / n
        out[r] = {"good": 100 * sum(g["grade"] == "good" for g in got) / n, "raw": 100 * sum(g["grade"] == "raw" for g in got) / n, "over": 100 * sum(g["grade"] == "over" for g in got) / n, "minutes": mean("stop"), "xylan": mean("xylan"), "cellulose": mean("cellulose")}
    return out
