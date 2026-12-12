"""Plot the transformer peak of each variant for each intervention."""

import json
from pathlib import Path
import sys

from matplotlib.ticker import FuncFormatter, MultipleLocator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from emob_netz.plotstyle import (ADDITIONAL, CONTROL, CRITICAL, REINFORCEMENT,
                               TEXT, make_figure, rating_line, style_axes, variant_legend)
from emob_netz.presentation import fleet_variant, fleet_name
from report_values import sensitivity_values


def plot_sensitivities():
    variants, base, changed = sensitivity_values()
    labels = [f"{fleet_name(seed)[-1]} · {threshold * 100:.0f} %" for seed, threshold in variants]
    figure = make_figure()
    figure.subplots_adjust(left=0.124, right=0.968, bottom=0.27, top=0.78, wspace=0.24)
    panels = [
        ("voltage", "400 kVA · Mindestspannung [pu]", "1,025 pu", "1,00 pu",
         (0.922, 0.974), 0.95, 0.01),
        ("deficit", "250 kVA · 15 min Stellverzug", "Ziel 100 %", "Ziel 95 %",
         (-0.12, 3.85), 0.5, 1),
    ]
    for ax, (field, title, first, second, limits, threshold, step) in zip(
        figure.subplots(1, 2), panels, strict=True
    ):
        style_axes(ax, "x")
        ax.set_xlim(*limits)
        ax.set_ylim(len(labels) - 0.5, -0.5)
        ax.set_yticks(range(len(labels)), labels if field == "voltage" else [])
        ax.spines["left"].set_visible(False)
        ax.xaxis.set_major_locator(MultipleLocator(step))
        if field == "voltage":
            ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.2f}".replace(".", ",")))
        else:
            ax.set_xlabel("Zusätzliches Abfahrtsdefizit [kWh]", color=TEXT, fontsize=10)
        ax.axvline(threshold, color=TEXT, ls="--", lw=1, zorder=1)
        ax.set_title(title, fontsize=11, fontweight="bold", color=TEXT, pad=26)
        y = range(len(labels))
        ax.hlines(y, base[field], changed[field], color="#9bafb9", linewidth=2)
        ax.scatter(base[field], y, s=56, c=CONTROL, label=first, zorder=3)
        ax.scatter(changed[field], y, s=38, marker="D", c=CRITICAL, label=second, zorder=4)
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1), frameon=False, ncol=2,
                  fontsize=10, handlelength=1, handletextpad=0.35, columnspacing=1.1)
    figure.text(0.5, 0.055, "Flotte · Ladeschwelle     |     Gestrichelt: 0,95 pu bzw. 0,5 kWh",
                ha="center", color=TEXT, fontsize=10)
    figure.savefig(ROOT / "results/figures/sensitivity_comparison.png")


def main():
    runs = json.loads((ROOT / "results/data/interventions.json").read_text())
    options = (
        ("250 kVA · ungesteuert", CRITICAL),
        ("250 kVA · ideal gesteuert", CONTROL),
        ("250 kVA · 15 min Stellverzug", ADDITIONAL),
        ("400 kVA · ungesteuert", REINFORCEMENT),
    )
    variants = sorted(runs, key=lambda run: (run["seed"], -run["threshold"]))
    markers = ("o", "s", "^", "D")
    offsets = (-0.28, -0.09, 0.09, 0.28)

    figure = make_figure()
    figure.subplots_adjust(left=0.30, right=0.97, bottom=0.31, top=0.86)
    axes = figure.add_subplot()
    style_axes(axes, "x")
    rating_line(axes)
    axes.text(100, 1.04, "Nennstrom", transform=axes.get_xaxis_transform(),
              ha="center", color=TEXT, fontsize=11)

    for run, marker, offset in zip(variants, markers, offsets, strict=True):
        weeks = run["weeks"]
        peaks = [max(week["uncontrolled"]["max_trafo_percent"] for week in weeks)]
        peaks.extend(max(control["max_trafo_percent"]
                         for week in weeks for control in week["control"]
                         if control["delay_minutes"] == delay) for delay in (0, 15))
        peaks.append(max(week["single400"]["max_trafo_percent"] for week in weeks))
        axes.scatter(peaks, [row + offset for row in range(len(options))],
                     c=[color for _, color in options], marker=marker,
                     s=28, edgecolors="white", linewidths=0.4, zorder=3)
        axes.scatter([], [], marker=marker, c=TEXT, s=27,
                     label=fleet_variant(run["seed"], run["threshold"]))

    axes.set_yticks(range(len(options)), [label for label, _ in options])
    axes.set_ylim(len(options) - 0.5, -0.5)
    axes.set_xlim(66, 124)
    axes.xaxis.set_major_locator(MultipleLocator(10))
    axes.set_xlabel("Maximale Trafoauslastung je Variante [%]", color=TEXT, fontsize=11, labelpad=5)
    variant_legend(figure, axes)
    figure.savefig(ROOT / "results/figures/interventions_comparison.png")
    plot_sensitivities()


if __name__ == "__main__":
    main()
