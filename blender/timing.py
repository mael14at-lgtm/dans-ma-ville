"""Episode 1 edit: voice clips (source seconds) and the shots cut on them."""
FPS = 30
LEAD, TAIL = 0.15, 2.4
# id, source in, source out, pause after
CLIPS = [
    ("c1", 9.86, 12.55, 0.5), ("c2", 13.10, 15.42, 0.35), ("c3", 16.27, 18.95, 0.6), ("c4", 19.61, 22.88, 0.5),
    ("c5", 23.56, 25.76, 0.25), ("c6", 26.40, 27.66, 0.25), ("c7", 28.03, 29.02, 0.7), ("c8", 29.87, 33.52, 0.4),
    ("c9", 33.99, 36.10, 0.45), ("c10", 36.67, 38.38, 0.8), ("c11", 39.44, 42.80, 0.4), ("c12", 43.39, 45.88, 0.8),
    ("c13", 47.00, 49.14, 0.45), ("c14", 49.53, 50.65, 0.5), ("c15", 51.15, 53.52, 0.5), ("c16", 56.60, 57.87, 1.0),
    ("c17", 58.98, 60.48, 1.6), ("c18", 61.07, 63.46, 0.3), ("c19", 63.91, 65.05, 1.0), ("c20", 65.87, 67.57, 1.3),
    ("c21", 68.89, 72.59, 0.5), ("c22", 73.16, 75.14, 0.7), ("c23", 75.85, 77.95, 1.3), ("c24", 78.93, 81.23, 0.35),
    ("c25", 81.70, 83.31, 0.6), ("c26", 83.84, 86.32, 0.0),
]
AT, _t = {}, LEAD
for _n, _a, _b, _g in CLIPS:
    AT[_n] = (_t, _t + _b - _a)
    _t += _b - _a + _g
TOTAL = round((_t + TAIL) * FPS)

# shot name -> first clip it plays under
_FIRST = [("menteur", "c1"), ("ciel", "c2"), ("mere", "c4"), ("cles", "c5"), ("radio", "c6"), ("gateau", "c7"),
          ("colere", "c8"), ("yeux", "c9"), ("fouille", "c11"), ("carnet", "c12"), ("assiette", "c13"), ("fatigue", "c14"),
          ("lit", "c15"), ("manteau", "c16"), ("compris", "c17"), ("course", "c18"), ("inconnu", "c19"), ("verite", "c21"),
          ("mensonge", "c22"), ("table", "c24"), ("fin", "c26")]
SHOTS = []
for _i, (_n, _c) in enumerate(_FIRST):
    _s = 0 if _i == 0 else round((AT[_c][0] - 0.12) * FPS)
    _e = TOTAL if _i == len(_FIRST) - 1 else round((AT[_FIRST[_i + 1][1]][0] - 0.12) * FPS)
    SHOTS.append((_n, _s, _e))

if __name__ == "__main__":
    print(TOTAL, "frames", TOTAL / FPS, "s")
    for s in SHOTS:
        print(*s, round((s[2] - s[1]) / FPS, 2))
