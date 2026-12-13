"""Generate executive summary charts of Simio 120-scenario KPI trade-offs."""

from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np


def main():
    out_dir = Path(__file__).resolve().parent.parent / "outputs" / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2))

    # --- Panel A: Recommended Scenarios Across Branches vs. KPI Targets ---
    stores = ["Store 1\n(6 slots, 6 workers)", "Store 2\n(6 slots, 5 workers)", "Store 3\n(6 slots, 5 workers)"]
    x = np.arange(len(stores))
    width = 0.24

    reneged = [19.31, 12.63, 17.99]
    waiting = [19.35, 12.66, 18.06]
    expired = [11.37, 20.98, 31.40]

    ax = axes[0]
    b1 = ax.bar(x - width, reneged, width, label="% Reneged (Target < 20%)", color="#3b82f6", edgecolor="white")
    b2 = ax.bar(x, waiting, width, label="% Waiting (Target < 20%)", color="#6366f1", edgecolor="white")
    b3 = ax.bar(x + width, expired, width, label="% Expired (Target < 15%)", color="#ef4444", edgecolor="white")

    ax.axhline(20.0, color="#1d4ed8", linestyle="--", linewidth=1.2, alpha=0.8, label="Reneged / Waiting Limit (20%)")
    ax.axhline(15.0, color="#b91c1c", linestyle=":", linewidth=1.4, alpha=0.9, label="Expired Limit (15%)")

    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{h:.1f}%",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
            )

    ax.set_xticks(x)
    ax.set_xticklabels(stores, fontsize=9.5)
    ax.set_ylabel("Percentage (%)", fontsize=10)
    ax.set_ylim(0, 38)
    ax.set_title("Recommended Branch KPIs vs. Targets (6 Oven Slots)", fontsize=11, fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(loc="upper left", fontsize=8, frameon=True)

    # --- Panel B: The (s, Q) Spoilage Paradox (6 Oven Slots, Adding Workers) ---
    ax2 = axes[1]
    # Verified scenarios from Tables 4.3, 4.4, 4.5 (6 oven slots)
    s1_w, s1_ren, s1_exp = [6, 7], [19.31, 18.14], [11.37, 12.78]
    s2_w, s2_ren, s2_exp = [5, 6, 7], [12.63, 11.76, 10.53], [20.98, 23.82, 24.30]
    s3_w, s3_ren, s3_exp = [5, 6], [17.99, 19.02], [31.40, 33.69]

    ax2.plot(s1_ren, s1_exp, "o-", color="#10b981", lw=2.2, ms=8, label="Store 1 (6 -> 7 workers)")
    ax2.plot(s2_ren, s2_exp, "s-", color="#f59e0b", lw=2.2, ms=8, label="Store 2 (5 -> 6 -> 7 workers)")
    ax2.plot(s3_ren, s3_exp, "^-", color="#ef4444", lw=2.2, ms=8, label="Store 3 (5 -> 6 workers)")

    for w, r, e in zip(s1_w, s1_ren, s1_exp):
        ax2.annotate(f"{w}w", (r, e), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8.5, color="#065f46", fontweight="bold")
    for w, r, e in zip(s2_w, s2_ren, s2_exp):
        ax2.annotate(f"{w}w", (r, e), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8.5, color="#92400e", fontweight="bold")
    for w, r, e in zip(s3_w, s3_ren, s3_exp):
        ax2.annotate(f"{w}w", (r, e), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8.5, color="#991b1b", fontweight="bold")

    # Target feasibility box (<20% reneging, <15% expired) in data coordinates
    ax2.add_patch(Rectangle((8, 8), 12, 7, facecolor="#10b981", alpha=0.10, edgecolor="none", label="Target Zone (<20% Reneged & <15% Expired)"))
    ax2.axvline(20.0, color="#1d4ed8", linestyle="--", lw=1.0, alpha=0.6)
    ax2.axhline(15.0, color="#b91c1c", linestyle=":", lw=1.2, alpha=0.7)

    ax2.set_xlim(8, 22)
    ax2.set_ylim(8, 38)
    ax2.set_xlabel("% Reneged (Lost Sales)", fontsize=10)
    ax2.set_ylabel("% Expired (Food Waste)", fontsize=10)
    ax2.set_title("Structural (s, Q) Trade-Off: More Workers Increase Spoilage", fontsize=11, fontweight="bold")
    ax2.grid(True, linestyle="--", alpha=0.35)
    ax2.legend(loc="upper left", fontsize=8, frameon=True)

    fig.suptitle("Pitt-Stop Express — Cross-Branch Simulation KPI & Trade-Off Analysis (10 Replications, 24h)", fontsize=12.5, fontweight="bold", y=1.02)
    fig.tight_layout()
    out_path = out_dir / "branch_kpi_tradeoff.png"
    fig.savefig(out_path, dpi=220, bbox_inches="tight")
    plt.close(fig)
    print("Saved:", out_path)


if __name__ == "__main__":
    main()
