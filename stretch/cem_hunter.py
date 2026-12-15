"""ST2 · Săn biên va chạm hiếm của PercMLP_plus bằng Cross-Entropy Method (CEM) so với Monte Carlo đều.

Không gian tìm kiếm x = (v_init, gap_cut, extra_delay_s); kịch bản cắt ngang chuẩn t_cut = 2.0 s, v_lead = 0.05 m/s.
Mỗi lượt gọi `lib.sim.run_episode("PercMLP_plus", ...)` tính một lần ngân sách (mặc định 120 lượt).
    - "Nguy hiểm"  = min_ttc (0 nếu va chạm) -> CEM cực tiểu hoá giá trị này.
    - "Lỗi"        = va chạm HOẶC min_ttc < 0.4 s.
CEM: mỗi vòng lấy `pop` mẫu từ Gauss (cắt trong biên), giữ `elite_frac` mẫu nguy hiểm nhất, cập nhật mean/std có làm trơn.
So sánh trên nhiều seed: số lỗi tìm được, số lượt gọi tới lỗi đầu tiên, số ô lỗi khác nhau (độ đa dạng).

    python stretch/cem_hunter.py [--budget 120] [--max-delay 0.8] [--seeds 20] [--out stretch/out/st2_cem_hunter.json]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from lib import sim  # noqa: E402
from lib.io import write_json  # noqa: E402
from starter.scenarios import min_ttc  # noqa: E402

PLANNER = "PercMLP_plus"
TTC_FAIL = 0.4
NAMES = ("v_init", "gap_cut", "extra_delay_s")


class Oracle:
    """Bọc trình mô phỏng, đếm số lượt gọi và ghi lại lịch sử."""

    def __init__(self, budget: int):
        self.budget = budget
        self.calls = 0
        self.history: list[dict] = []

    def __call__(self, x: np.ndarray) -> float:
        if self.calls >= self.budget:
            raise RuntimeError("hết ngân sách")
        self.calls += 1
        v, g, d = (float(t) for t in x)
        ep = sim.run_episode(PLANNER, {"v_init": v, "t_cut": 2.0, "gap_cut": g, "v_lead": 0.05}, extra_delay_s=d)
        ttc = 0.0 if ep["collided"] else min_ttc(ep["gaps_m"], ep["ego_speeds"], ep["lead_speeds"])
        fail = bool(ep["collided"]) or ttc < TTC_FAIL
        self.history.append({"x": [v, g, d], "min_ttc": float(min(ttc, 99.0)), "collided": bool(ep["collided"]), "fail": fail})
        return float(min(ttc, 99.0))


def run_mc(lo: np.ndarray, hi: np.ndarray, budget: int, seed: int) -> Oracle:
    rng = np.random.default_rng(seed)
    orc = Oracle(budget)
    for _ in range(budget):
        orc(rng.uniform(lo, hi))
    return orc


def run_cem(lo: np.ndarray, hi: np.ndarray, budget: int, seed: int, pop: int = 20,
            elite_frac: float = 0.25, smooth: float = 0.7) -> Oracle:
    rng = np.random.default_rng(seed)
    orc = Oracle(budget)
    mu = (lo + hi) / 2.0
    sd = (hi - lo) / 2.0
    min_sd = (hi - lo) * 0.04          # giữ độ phân tán tối thiểu để tiếp tục khám phá quanh biên
    n_elite = max(2, int(round(pop * elite_frac)))
    while orc.calls < budget:
        m = min(pop, budget - orc.calls)
        X = np.clip(rng.normal(mu, sd, size=(m, 3)), lo, hi)
        for x in X:
            orc(x)
        # Chọn elite từ TOÀN BỘ lịch sử (không lãng phí mẫu nguy hiểm của các vòng trước)
        allX = np.array([h["x"] for h in orc.history])
        ally = np.array([h["min_ttc"] for h in orc.history])
        elite = allX[np.argsort(ally, kind="stable")[:n_elite]]
        mu = smooth * elite.mean(axis=0) + (1 - smooth) * mu
        sd = np.maximum(smooth * elite.std(axis=0) + (1 - smooth) * sd, min_sd)
    return orc


def stats(orc: Oracle, lo: np.ndarray, hi: np.ndarray) -> dict:
    fails = [h for h in orc.history if h["fail"]]
    first = next((i + 1 for i, h in enumerate(orc.history) if h["fail"]), None)
    # Độ đa dạng: số ô lưới 5×5×5 khác nhau chứa lỗi
    cells = {tuple(np.minimum(((np.array(h["x"]) - lo) / (hi - lo) * 5).astype(int), 4)) for h in fails}
    best = min(orc.history, key=lambda h: h["min_ttc"])
    return {"n_fail": len(fails), "n_collision": sum(h["collided"] for h in fails), "first_fail_call": first,
            "distinct_fail_cells": len(cells), "most_dangerous": best}


def delay_sensitivity(v: float, g: float, delays: np.ndarray) -> list[dict]:
    """Phân tích phụ (ngoài ngân sách): cố định (v, gap) rồi quét độ trễ để xem trục trễ có ảnh hưởng không."""
    out = []
    for d in delays:
        ep = sim.run_episode(PLANNER, {"v_init": v, "t_cut": 2.0, "gap_cut": g, "v_lead": 0.05}, extra_delay_s=float(d))
        ttc = 0.0 if ep["collided"] else min_ttc(ep["gaps_m"], ep["ego_speeds"], ep["lead_speeds"])
        out.append({"extra_delay_s": float(d), "collided": bool(ep["collided"]), "min_ttc": float(min(ttc, 99.0))})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="ST2: CEM vs Monte Carlo săn biên va chạm của PercMLP_plus")
    ap.add_argument("--budget", type=int, default=120)
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--max-delay", type=float, default=0.8)
    ap.add_argument("--out", default=str(ROOT / "stretch" / "out" / "st2_cem_hunter.json"))
    args = ap.parse_args(argv)

    lo = np.array([1.4, 1.0, 0.0])
    hi = np.array([2.0, 3.5, args.max_delay])

    res = {"MC": [], "CEM": []}
    for s in range(args.seeds):
        res["MC"].append(stats(run_mc(lo, hi, args.budget, 1000 + s), lo, hi))
        res["CEM"].append(stats(run_cem(lo, hi, args.budget, 1000 + s), lo, hi))

    def agg(rows: list[dict]) -> dict:
        firsts = [r["first_fail_call"] for r in rows]
        found = [f for f in firsts if f is not None]
        return {
            "mean_n_fail": float(np.mean([r["n_fail"] for r in rows])),
            "mean_n_collision": float(np.mean([r["n_collision"] for r in rows])),
            "mean_distinct_fail_cells": float(np.mean([r["distinct_fail_cells"] for r in rows])),
            "runs_with_any_fail": f"{len(found)}/{len(rows)}",
            "median_first_fail_call": float(np.median(found)) if found else None,
        }

    summary = {k: agg(v) for k, v in res.items()}
    mc_rate = summary["MC"]["mean_n_fail"] / args.budget
    cem_rate = summary["CEM"]["mean_n_fail"] / args.budget
    speedup = (cem_rate / mc_rate) if mc_rate > 0 else None

    print(f"Planner = {PLANNER}, ngân sách = {args.budget} lượt/seed, {args.seeds} seed, "
          f"miền: v_init∈[{lo[0]},{hi[0]}], gap_cut∈[{lo[1]},{hi[1]}], extra_delay∈[0,{hi[2]}] s\n")
    print(f"{'':5s} {'lỗi TB':>8s} {'va chạm TB':>11s} {'ô lỗi TB':>9s} {'seed có lỗi':>12s} {'trung vị lượt tới lỗi đầu':>26s}")
    for k in ("MC", "CEM"):
        a = summary[k]
        print(f"{k:5s} {a['mean_n_fail']:8.1f} {a['mean_n_collision']:11.1f} {a['mean_distinct_fail_cells']:9.1f} "
              f"{a['runs_with_any_fail']:>12s} {str(a['median_first_fail_call']):>26s}")
    print(f"\nTỷ lệ phát hiện lỗi trên mỗi lượt gọi: MC = {mc_rate:.3f}, CEM = {cem_rate:.3f}"
          + (f"  -> CEM hiệu quả gấp {speedup:.1f} lần" if speedup else "  (MC không tìm thấy lỗi nào)"))

    # Ca nguy hiểm nhất mà CEM tìm thấy (seed 0) + quét độ trễ để kiểm tra trung thực ảnh hưởng của trục trễ
    worst = res["CEM"][0]["most_dangerous"]
    v_w, g_w, d_w = worst["x"]
    print(f"\nCa nguy hiểm nhất (CEM seed 0): v_init={v_w:.2f}, gap_cut={g_w:.2f}, extra_delay={d_w:.2f} s, "
          f"min_ttc={worst['min_ttc']:.3f}, collided={worst['collided']}")
    sens_gap = g_w + 0.3  # lùi ra một chút khỏi điểm chắc chắn va chạm để thấy trễ có đẩy qua biên không
    sweep = delay_sensitivity(v_w, sens_gap, np.array([0.0, 0.1, 0.2, 0.3, 0.4, 0.6, 0.8]))
    print(f"Quét độ trễ tại v_init={v_w:.2f}, gap_cut={sens_gap:.2f} (ngoài ngân sách):")
    for r in sweep:
        print(f"  delay={r['extra_delay_s']:.1f}s  collided={r['collided']!s:5s}  min_ttc={r['min_ttc']:.3f}")

    write_json(Path(args.out), {
        "planner": PLANNER, "budget": args.budget, "seeds": args.seeds, "ttc_fail_s": TTC_FAIL,
        "bounds": {n: [float(lo[i]), float(hi[i])] for i, n in enumerate(NAMES)},
        "summary": summary, "fail_rate_per_call": {"MC": mc_rate, "CEM": cem_rate}, "cem_over_mc": speedup,
        "cem_seed0_most_dangerous": worst, "delay_sweep": {"v_init": v_w, "gap_cut": sens_gap, "rows": sweep},
        "per_seed": res,
    })
    print(f"\nĐã ghi {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
