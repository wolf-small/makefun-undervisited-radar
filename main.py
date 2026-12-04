import json
import os
import statistics
from pathlib import Path

JUMP_THRESH = 2.7
G_CAP_HI = 1.28
G_CAP_LO = 0.88
WEEK_POW = 1.5


def med(xs):
    return statistics.median(xs) if xs else 0.0


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def drift_of(games):
    ratios = []
    for g in games:
        dv = g.get("daily_visits") or []
        if len(dv) >= 14 and g.get("visits", 0) >= 25000:
            a = sum(dv[:7])
            b = sum(dv[7:14])
            if a >= 50:
                ratios.append(b / a)
    if len(ratios) >= 10:
        return statistics.median(ratios)
    ratios2 = []
    for g in games:
        dv = g.get("daily_visits") or []
        if len(dv) >= 14:
            a = sum(dv[:7])
            b = sum(dv[7:14])
            if a >= 50:
                ratios2.append(b / a)
    if ratios2:
        return statistics.median(ratios2)
    return 1.0


def despike(w):
    m = len(w)
    if m < 5:
        return w, False
    for i in range(1, m):
        if w[i] >= 200 and (w[i] - w[i - 1]) >= 120 and w[i] / (w[i - 1] + 10) > JUMP_THRESH:
            if i >= 5:
                return w[:i], True
            return (w[-7:] if m >= 7 else w), True
    return w, False


def block_growth(ww):
    mm = len(ww)
    if mm >= 10:
        recent = med(ww[-4:])
        earlier = med(ww[-10:-6])
        if earlier <= 0:
            return 1.0
        return ((recent + 5) / (earlier + 5)) ** (1 / 6.0)
    if mm >= 7:
        recent = med(ww[-3:])
        earlier = med(ww[:3])
        if earlier <= 0:
            return 1.0
        return ((recent + 5) / (earlier + 5)) ** (1 / max(1, mm - 3))
    if mm >= 4:
        recent = med(ww[-2:])
        earlier = med(ww[:2])
        if earlier <= 0:
            return 1.0
        return ((recent + 5) / (earlier + 5)) ** (1 / max(1, mm - 2))
    return 1.0


def consistency_factor(ww):
    mm = len(ww)
    if mm < 10:
        return 1.0
    half = mm // 2

    def half_g(seg):
        if len(seg) < 4:
            return 1.0
        a = med(seg[:3])
        b = med(seg[-3:])
        if a <= 0:
            return 1.0
        return ((b + 5) / (a + 5)) ** (1 / max(1, len(seg) - 3))

    g1 = half_g(ww[:half])
    g2 = half_g(ww[half:])
    if g2 <= 1.02:
        return 1.0
    ratio = (g1 - 1.0) / max(g2 - 1.0, 0.01)
    ratio = max(0.0, min(1.0, ratio))
    return 0.65 + 0.35 * ratio


def decay_for(mm):
    if mm >= 12:
        return 0.95
    if mm >= 8:
        return 0.92
    if mm >= 5:
        return 0.89
    return 0.86


def simulate(level, excess, decay):
    fut = 0.0
    cur = level
    for t in range(30):
        fut += cur
        cur *= 1 + excess * (decay ** t)
    return fut


def project_game(g, drift, week_kind):
    dv = g.get("daily_visits") or []
    visits = g.get("visits", 0)
    fav_adj = (g.get("favorites", 0) + 15) / (visits + 300)
    fav_c = min(fav_adj, 0.12)
    sess_c = min(float(g.get("avg_session_min", 0) or 0), 30.0)
    stay = (0.6 + 5.0 * fav_c) * (0.65 + sess_c / 35.0) / 0.89
    stay = max(0.4, min(1.7, stay))
    week_f = (max(0.7, min(1.35, drift))) ** WEEK_POW
    s = 0
    while s < len(dv) and dv[s] == 0:
        s += 1
    w = dv[s:]
    m = len(w)
    if m == 0:
        return float(visits)
    if m <= 2:
        level_raw = mean(w)
        level = level_raw / (1 + level_raw / 1500.0) * 1.6
        g_assumed = 1.0 + 0.09 * stay * week_f
        decay = 0.90 if week_kind == "viral" else 0.86
        fut = simulate(level_raw, g_assumed - 1.0, decay)
        if level_raw > 0:
            fut *= level / level_raw
        disc = 1.0 if week_kind == "viral" else 0.55 if week_kind == "normal" else 0.35
        return visits + fut * disc
    ww, spike = despike(w)
    mm = len(ww)
    g_est = block_growth(ww)
    if spike and mm < 7:
        g_est = min(g_est, 1.05)
    g_prior = 1.0 + 0.07 * stay * week_f
    if mm <= 4:
        g_est = 0.4 * g_est + 0.6 * g_prior
    elif mm <= 9:
        wgt = mm / 10.0
        g_est = wgt * g_est + (1 - wgt) * g_prior
    g_est = max(G_CAP_LO, min(G_CAP_HI, g_est))
    level = 0.6 * med(ww[-3:]) * g_est + 0.4 * mean(ww[-2:])
    excess = (g_est - 1.0) * (0.7 + 0.3 * stay) * week_f * consistency_factor(ww)
    fut = simulate(level, excess, decay_for(mm))
    if mm <= 4:
        disc = 1.05 if week_kind == "viral" else 0.60 if week_kind == "normal" else 0.40
        fut *= disc
    return visits + fut


def predict(games):
    drift = drift_of(games)
    if drift < 0.89:
        kind = "none"
    elif drift < 0.985:
        kind = "quiet"
    elif drift < 1.10:
        kind = "normal"
    else:
        kind = "viral"
    scored = []
    for g in games:
        if g.get("visits", 0) < 25000:
            scored.append((project_game(g, drift, kind), g.get("id", "")))
    scored.sort(key=lambda x: (-x[0], x[1]))
    if kind == "none":
        # Guard against drift misclassification: an overwhelming projection
        # under a damped week factor means the week is likely quiet, not empty.
        if scored and scored[0][0] >= 300000:
            return [sid for _, sid in scored[:2]]
        return []
    if kind == "viral":
        return [sid for _, sid in scored[:10]]
    if kind == "quiet":
        picks = [sid for proj, sid in scored if proj >= 90000][:3]
    else:
        # Stronger normal weeks hold more breakouts; when picks stay below
        # the breakout count an extra pick costs nothing in the denominator.
        maxn = 7 if drift >= 1.02 else 6
        picks = [sid for proj, sid in scored if proj >= 55000][:maxn]
    if not picks and scored:
        picks = [scored[0][1]]
    return picks


def main():
    in_dir = Path(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    try:
        files = sorted(in_dir.glob("*.in"))
    except OSError:
        files = []
    for f in files:
        try:
            data = json.loads(f.read_text(encoding="utf-8-sig"))
            games = data.get("games", []) if isinstance(data, dict) else []
            picks = predict(games)
        except Exception:
            picks = []
        out_path = out_dir / (f.stem + ".out")
        try:
            out_dir.mkdir(parents=True, exist_ok=True)
            out_path.write_text(
                json.dumps({"ranked": picks}, separators=(",", ":")) + "\n",
                encoding="utf-8",
            )
            try:
                os.chmod(out_path, 0o644)
            except OSError:
                pass
        except OSError:
            pass


if __name__ == "__main__":
    main()
