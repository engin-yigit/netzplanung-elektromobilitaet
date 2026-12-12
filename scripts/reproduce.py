"""Reproduce the full network study in a local checkout."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
STAGES = (
    "fetch_simbev",
    "build_study_demand",
    "verify_study_solver",
    "verify_study_control",
    "run_study",
    "scan_study_year",
    "run_study",
    "compare_no_ev_stress",
    "check_control_headroom",
    "compare_study_reinforcement",
    "compare_single_transformer",
    "summarize_study",
    "compare_charging_coincidence",
    "field_study",
    "scan_mobility_year",
    "screen_thermal_year",
    "assess_interventions",
    "check_mv_voltage",
    "check_delay_target",
    "plot_interventions",
    "plot_network_loading",
    "plot_study",
    "replay_peak",
    "validate_study",
    "verify_delivery",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    for stage in STAGES:
        command = [sys.executable, str(ROOT / "scripts" / f"{stage}.py")]
        if stage in (
            "run_study",
            "scan_study_year",
            "field_study",
            "scan_mobility_year",
            "assess_interventions",
            "check_mv_voltage",
            "check_delay_target",
        ):
            command += ["--workers", str(args.workers)]
        if stage == "replay_peak":
            command.extend(["--export-input", "--write-headroom"])
        print(f"Running {stage}", flush=True)
        subprocess.run(command, cwd=ROOT, env=env, check=True)


if __name__ == "__main__":
    main()
