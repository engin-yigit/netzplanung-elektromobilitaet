"""Plot the paired March-week peaks for the two reference networks."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from emob_netz.plotstyle import (CRITICAL, REFERENCE, TEXT, german_number,
                               make_figure, rating_line, style_axes)
from emob_netz.presentation import fleet_variant


def main():
    field = json.loads((ROOT / "results/data/field_study.json").read_text())
    cases = [case for case in field["network_cases"] if case["week"] == "2016-03-07"]
    groups = [(grid, base) for grid in ("rural2", "rural3") for base in (1.0, 2.5)]
    variants = sorted({(case["seed"], case["threshold"]) for case in cases
                       if case["fleet"] == "EV"}, key=lambda pair: (pair[0], -pair[1]))
    markers = dict(zip(variants, ("o", "s", "^", "D"), strict=True))
    figure = make_figure()
    figure.subplots_adjust(left=0.17, right=0.99, bottom=0.32, top=0.88)
    axes = figure.add_subplot()
    style_axes(axes, "x")
    for row, (grid, base) in enumerate(groups):
        subset = [case for case in cases if grid in case["network"] and case["base"] == base]
        baseline = next(case["max_trafo_percent"] for case in subset if case["fleet"] == "0 EV")
        axes.scatter([baseline], [row], s=38, marker="x", c=REFERENCE, zorder=3,
                     label="Ohne EV" if row == 0 else None)
        peaks = {(case["seed"], case["threshold"]): case["max_trafo_percent"]
                 for case in subset if case["fleet"] == "EV"}
        for key, offset in zip(variants, (-0.23, -0.08, 0.08, 0.23), strict=True):
            axes.scatter([peaks[key]], [row + offset], s=25, marker=markers[key],
                         c=CRITICAL, zorder=3, label=fleet_variant(*key) if row == 0 else None)
    rating_line(axes)
    axes.text(100, 1.02, "Nennstrom", transform=axes.get_xaxis_transform(),
              ha="center", color=TEXT, fontsize=10)
    axes.set_yticks(range(len(groups)), [f"{grid} · Basis ×{german_number(base, 1)}" for grid, base in groups])
    axes.set_ylim(len(groups) - 0.5, -0.5)
    axes.set_xlim(0, 130)
    axes.set_xlabel("Maximale Trafoauslastung in der Märzwoche [%]", color=TEXT)
    handles, labels = axes.get_legend_handles_labels()
    axes.legend(handles[:-1], labels[:-1], loc="upper center",
                bbox_to_anchor=(0.5, -0.25), ncol=3, frameon=False, fontsize=7.3)
    figure.savefig(ROOT / "results/figures/march_network_loading.png")


if __name__ == "__main__":
    main()
