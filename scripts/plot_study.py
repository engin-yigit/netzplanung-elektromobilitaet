"""Regenerate the two figures for the base study from published results."""

import json
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from emob_netz.plotstyle import (ADDITIONAL, CONTROL, CRITICAL, REFERENCE,
                               REINFORCEMENT, TEXT, german_number, make_figure,
                               rating_line, style_axes)


def main():
    frame = pd.read_csv(ROOT / "results/tables/decision_table.csv")
    results = json.loads((ROOT / "results/data/study_results.json").read_text())
    figures = ROOT / "results/figures"
    figure = make_figure(layout="constrained")
    axes = figure.subplots(1, 2)
    for mobility, label, color, marker in (
        ("low", "Niedrig (ca. 6.000 km/Jahr)", REFERENCE, "^"),
        ("reference", "Referenz (ca. 12.000 km/Jahr)", REFERENCE, "o"),
        ("high", "Hoch (ca. 25.000 km/Jahr)", ADDITIONAL, "s"),
    ):
        rows = frame[frame.case.str.match(fr"{mobility}_\d+$")].sort_values("ev_count")
        axes[0].plot(rows.ev_count, rows.baseline_trafo_percent, color=color, marker=marker, label=label)
        axes[1].plot(rows.ev_count, rows.baseline_line_percent, color=color, marker=marker, label=label)
    reference = frame[frame.case.str.match(r"reference_\d+$")].sort_values("ev_count")
    axes[0].plot(reference.ev_count, reference.static_FNN_rural_trafo_percent,
                 linestyle="--", color=CRITICAL, label="Statischer FNN-Vergleich (ländlich)")
    for axis, label in zip(axes, ("Trafoauslastung [%]", "Leitungsauslastung [%]"), strict=True):
        style_axes(axis, "y")
        rating_line(axis, horizontal=True)
        axis.set_xlabel("Modellierte Ladepunkte [Anzahl]", color=TEXT)
        axis.set_ylabel(label, color=TEXT)
        axis.legend(fontsize=7, loc="upper left", frameon=False)
    axes[0].set_ylim(top=165)
    axes[1].set_ylim(top=125)
    figure.savefig(figures / "planning_comparison.png")

    critical = frame.set_index("case").loc["critical_base250_all_86"]
    values = [critical.baseline_trafo_percent, critical.controlled_trafo_percent,
              results["single400_comparison"]["summary"]["max_trafo_percent"],
              results["reinforcement_comparison"]["summary"]["max_trafo_percent"]]
    figure = make_figure(layout="constrained")
    axis = figure.add_subplot()
    style_axes(axis, "y")
    axis.bar(range(len(values)), values, width=0.58,
             color=[CRITICAL, CONTROL, REINFORCEMENT, REINFORCEMENT])
    rating_line(axis, horizontal=True)
    axis.set_xticks(range(len(values)), ["250 kVA\nungesteuert", "250 kVA\nlokal gesteuert",
                                       "1 × 400 kVA\nungesteuert", "2 × 250 kVA\nungesteuert"])
    for index, value in enumerate(values):
        axis.text(index, value + 2, f"{german_number(value, 1)} %", ha="center", color=TEXT)
    axis.set_ylim(0, 135)
    axis.set_ylabel("Maximale Trafoauslastung [%]", color=TEXT)
    axis.legend(loc="upper right", frameon=False)
    figure.savefig(figures / "headroom_sensitivity.png")


if __name__ == "__main__":
    main()
