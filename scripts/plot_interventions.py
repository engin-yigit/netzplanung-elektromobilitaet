"""Plot the transformer peak of each variant for each intervention."""

import json
from pathlib import Path
import sys

from matplotlib.ticker import MultipleLocator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from emob_netz.plotstyle import (ADDITIONAL, CONTROL, CRITICAL, REINFORCEMENT,
                               TEXT, make_figure, rating_line, style_axes)
from emob_netz.presentation import fleet_variant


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
    figure.subplots_adjust(left=0.28, right=0.98, bottom=0.32, top=0.88)
    axes = figure.add_subplot()
    style_axes(axes, "x")
    rating_line(axes)
    axes.text(100, 1.04, "Nennstrom", transform=axes.get_xaxis_transform(),
              ha="center", color=TEXT, fontsize=10)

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
    axes.set_xlabel("Maximale Trafoauslastung je Variante [%]", color=TEXT, labelpad=6)
    handles, labels = axes.get_legend_handles_labels()
    axes.legend(handles[1:], labels[1:], loc="upper center",
                bbox_to_anchor=(0.5, -0.26), ncol=2, frameon=False, fontsize=8)
    figure.savefig(ROOT / "results/figures/interventions_comparison.png")


if __name__ == "__main__":
    main()
