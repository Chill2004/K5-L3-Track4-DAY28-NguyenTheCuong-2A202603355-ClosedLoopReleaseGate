"""ST1 · So sánh khoảng tin cậy 95 %: Wilson / Episode bootstrap / Scene-Cluster bootstrap.

60 kịch bản trong data/my_data được nhóm thành 15 cụm cảnh (4 lượt / cụm, `cluster_id`).
Với mỗi phiên bản (v1, v2_monolith, v2_patched) ta tính:
    - Wilson 95 % (giả định 60 lượt độc lập),
    - Episode bootstrap: lấy mẫu lại có hoàn lại TỪNG lượt (vẫn giả định độc lập),
    - Scene-cluster bootstrap: lấy mẫu lại có hoàn lại CẢ CỤM (dùng `scene_cluster_bootstrap_ci` của CP4),
    - Hệ số tương quan nội cụm (ICC) và hệ số thiết kế `deff = 1 + (m - 1) * ICC`.
Thêm một ca đối chứng có tương quan mạnh (cả cụm cùng đạt / cùng trượt) để thấy khi nào khoảng theo cụm rộng ra.

    python stretch/cluster_bootstrap.py [--data data/my_data] [--n-boot 2000] [--out stretch/out/st1_cluster_bootstrap.json]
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
from lib.io import load_pack, write_json  # noqa: E402
from starter.diagnosis import scene_cluster_bootstrap_ci, wilson_interval  # noqa: E402


def episode_bootstrap_ci(ep: np.ndarray, n_boot: int, seed: int, alpha: float = 0.05) -> tuple[float, float]:
    """Bootstrap ngây thơ: lấy mẫu lại từng lượt như thể độc lập."""
    rng = np.random.default_rng(seed)
    n = len(ep)
    rates = np.array([ep[rng.integers(0, n, size=n)].mean() for _ in range(n_boot)])
    return float(np.percentile(rates, 100 * alpha / 2)), float(np.percentile(rates, 100 * (1 - alpha / 2)))


def icc_oneway(ep: np.ndarray, cids: np.ndarray) -> float:
    """ICC(1) theo ANOVA một chiều cho cụm cân bằng (ước lượng có thể âm -> cắt về 0 khi tính deff)."""
    uniq = np.unique(cids)
    k = len(uniq)
    m = len(ep) / k
    groups = [ep[cids == u] for u in uniq]
    grand = ep.mean()
    msb = m * sum((g.mean() - grand) ** 2 for g in groups) / max(k - 1, 1)
    msw = sum(((g - g.mean()) ** 2).sum() for g in groups) / max(len(ep) - k, 1)
    denom = msb + (m - 1) * msw
    return float((msb - msw) / denom) if denom > 1e-12 else 0.0


def summarize(name: str, ep: np.ndarray, cids: np.ndarray, n_boot: int, seed: int) -> dict:
    ep = np.asarray(ep, dtype=float)
    k = int(ep.sum())
    w = wilson_interval(k, len(ep))
    e = episode_bootstrap_ci(ep, n_boot, seed)
    c = scene_cluster_bootstrap_ci(ep, cids, n_boot=n_boot, seed=seed)
    icc = icc_oneway(ep, cids)
    m = len(ep) / len(np.unique(cids))
    return {
        "name": name,
        "success": f"{k}/{len(ep)}",
        "rate": float(ep.mean()),
        "wilson_95": list(w),
        "episode_bootstrap_95": list(e),
        "cluster_bootstrap_95": list(c),
        "width_wilson": w[1] - w[0],
        "width_episode": e[1] - e[0],
        "width_cluster": c[1] - c[0],
        "width_ratio_cluster_over_episode": (c[1] - c[0]) / (e[1] - e[0]) if (e[1] - e[0]) > 1e-12 else None,
        "icc": icc,
        "design_effect": 1.0 + (m - 1.0) * max(icc, 0.0),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="ST1: scene-cluster bootstrap vs episode bootstrap")
    ap.add_argument("--data", default=str(ROOT / "data" / "my_data"))
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=13)
    ap.add_argument("--out", default=str(ROOT / "stretch" / "out" / "st1_cluster_bootstrap.json"))
    args = ap.parse_args(argv)

    pack = load_pack(Path(args.data))
    S = pack.scenarios
    n = len(S["v_init"])
    sc = [{"v_init": float(S["v_init"][i]), "t_cut": float(S["t_cut"][i]), "gap_cut": float(S["gap_cut"][i]),
           "v_lead": float(S["v_lead"][i]), "gap_rear": float(S["gap_rear"][i])} for i in range(n)]
    cids = np.asarray(S["cluster_id"])

    def _pass(planner: str, d_key: str, m_key: str) -> np.ndarray:
        return np.array([sim.run_episode(planner, sc[i], det_detect_delay_s=float(S[d_key][i]),
                                         det_missed=bool(S[m_key][i]))["success"] for i in range(n)], dtype=float)

    versions = {
        "v1 (SafeRule + det-v1)": _pass("SafeRule", "v1_delay", "v1_missed"),
        "v2_monolith (PercMLP + det-v2)": _pass("PercMLP", "v2_delay", "v2_missed"),
        "v2_patched (PercMLP_plus + det-v2 vá)": _pass("PercMLP_plus", "v2_patched_delay", "v2_patched_missed"),
    }
    rows = [summarize(k, v, cids, args.n_boot, args.seed) for k, v in versions.items()]

    # Đối chứng: cùng tỷ lệ 70 % nhưng tương quan hoàn toàn trong cụm (cả cụm cùng đạt/trượt)
    n_clusters = len(np.unique(cids))
    per = n // n_clusters
    n_pass_cl = int(round(0.7 * n_clusters))
    corr_ep = np.repeat(np.array([1.0] * n_pass_cl + [0.0] * (n_clusters - n_pass_cl)), per)
    control = summarize("đối chứng: tương quan hoàn toàn trong cụm", corr_ep, np.repeat(np.arange(n_clusters), per),
                        args.n_boot, args.seed)

    print(f"Dữ liệu: {pack.path}  ({n} kịch bản, {n_clusters} cụm × {per} lượt, n_boot={args.n_boot})\n")
    hdr = f"{'Phiên bản':42s} {'đạt':>6s}  {'Wilson':>15s} {'Episode BS':>15s} {'Cluster BS':>15s}  {'w_ep':>5s} {'w_cl':>5s} {'cl/ep':>5s} {'ICC':>6s} {'deff':>5s}"
    print(hdr)
    print("-" * len(hdr))
    for r in rows + [control]:
        ratio = r["width_ratio_cluster_over_episode"]
        print(f"{r['name']:42s} {r['success']:>6s}  "
              f"[{r['wilson_95'][0]:.3f},{r['wilson_95'][1]:.3f}] "
              f"[{r['episode_bootstrap_95'][0]:.3f},{r['episode_bootstrap_95'][1]:.3f}] "
              f"[{r['cluster_bootstrap_95'][0]:.3f},{r['cluster_bootstrap_95'][1]:.3f}]  "
              f"{r['width_episode']:.3f} {r['width_cluster']:.3f} "
              f"{(f'{ratio:.2f}' if ratio is not None else '  -  '):>5s} {r['icc']:+.3f} {r['design_effect']:.2f}")
    print("\nGhi chú: tỷ lệ 100 % (hoặc 0 %) làm mọi bootstrap suy biến thành [1, 1]; khi đó chỉ Wilson còn cho độ bất định.")

    write_json(Path(args.out), {"data": str(pack.path), "n_boot": args.n_boot, "seed": args.seed,
                                "versions": rows, "correlated_control": control})
    print(f"Đã ghi {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
