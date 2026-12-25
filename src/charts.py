"""Draw the README charts from the saved results."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from database import ROOT

BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.size": 11, "text.color": INK, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False})


def save(fig, ax, title, subtitle, name):
    fig.text(0.02, 0.96, title, fontsize=15, fontweight="bold", va="top")
    fig.text(0.02, 0.88, subtitle, color=MUTED, va="top")
    fig.text(0.02, 0.02, "Source: UCI Default of Credit Card Clients (Taiwan, 2005)",
             fontsize=9, color=MUTED)
    ax.tick_params(length=0)
    (ROOT / "charts").mkdir(exist_ok=True)
    fig.savefig(ROOT / "charts" / name, dpi=160, facecolor="white")
    plt.close(fig)


def main():
    df = pd.read_csv(ROOT / "results" / "02_default_by_lateness.csv")
    fig, ax = plt.subplots(figsize=(9, 4.4))
    fig.subplots_adjust(left=0.17, right=0.94, top=0.79, bottom=0.1)
    ax.barh(df["status_in_september"], df["default_rate_pct"], color=BLUE, height=0.62)
    for i, v in enumerate(df["default_rate_pct"]):
        ax.text(v + 0.8, i, f"{v:.1f}%", va="center")
    ax.invert_yaxis()
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    save(fig, ax, "Risk doubles between one and two months late",
         "Share of clients who defaulted the next month, by status in September", "lateness.png")

    df = pd.read_csv(ROOT / "results" / "07_risk_groups.csv")
    fig, ax = plt.subplots(figsize=(9, 5))
    fig.subplots_adjust(left=0.08, right=0.97, top=0.74, bottom=0.18)
    x = df["risk_group"]
    ax.bar(x - 0.2, df["predicted_pct"], width=0.36, color=BLUE, label="Predicted")
    ax.bar(x + 0.2, df["actual_pct"], width=0.36, color=ORANGE, label="Actual")
    ax.set_xticks(x)
    ax.set_yticks(range(0, 81, 20), [f"{v}%" for v in range(0, 81, 20)])
    ax.grid(axis="y", color=GRID)
    ax.set_axisbelow(True)
    ax.set_xlabel("Risk group (1 = highest risk 10% of clients)")
    fig.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.01, 0.835),
               ncol=2, frameon=False)
    save(fig, ax, "The model's predictions closely match what happened",
         "Default rate for 9,000 clients the model had not seen", "risk_groups.png")


if __name__ == "__main__":
    main()
