"""Compare peak power and vehicle counts on the reference timeline."""

import json

import numpy as np
import pandas as pd

from field_study import DEMAND, POSITIVE_CHARGING_KW, SEEDS, demand
from run_study import C, ROOT, history


def compare():
    results = ROOT / "results" / "data"
    study = json.loads((results / "study_results.json").read_text())
    annual = next(r for r in study["year_screen"]["cases"] if r["label"] == "reference")
    case = next(r for r in study["cases"] if r["spec"]["label"] == "reference_86")
    archive = json.loads((DEMAND / "reference.json").read_text())
    if not (archive["archive_sha256"] == annual["demand_sha256"] == case["demand_sha256"]):
        raise ValueError("The annual scan and static case must use the same reference fleet")
    drive, home, external, clock = demand(SEEDS[0])
    spec = annual["critical_spec"]
    _, all_power, _ = history(drive, home, external, target=spec["target"], threshold=spec["threshold"])
    scan = pd.read_csv(ROOT / "results" / "generated/year_screen/reference.csv")
    steps = scan.vehicle_step.to_numpy()
    if (len(scan) != annual["summary"]["steps"] or not np.all(np.diff(steps) > 0)
            or steps[0] < 0 or steps[-1] >= len(clock)):
        raise ValueError("Invalid vehicle time steps in the reference scan")
    power = all_power[:, steps]
    total = power.sum(axis=0)
    np.testing.assert_allclose(total, scan.ev_kw, rtol=0, atol=1e-7)
    np.testing.assert_allclose(total.max(), annual["summary"]["max_ev_kw"], rtol=0, atol=1e-7)
    np.testing.assert_allclose(scan.trafo.max(), annual["summary"]["max_trafo_percent"], rtol=0, atol=1e-5)

    # Use the positive-power tolerance from the field comparison.
    active_kw = POSITIVE_CHARGING_KW
    active = (power > active_kw).sum(axis=0)
    count = power.shape[0]
    rated_kw = min(C["home_station_kw"], C["vehicle_acceptance_kw"])
    installed_kw = count * rated_kw
    if count != spec["count"] or count != case["spec"]["count"]:
        raise ValueError("Reference cases use different fleet sizes")

    def observation(index):
        row = scan.iloc[index]
        vehicle_time = pd.Timestamp(clock[steps[index]])
        grid_time = pd.Timestamp(row.grid_start) + (vehicle_time - pd.Timestamp(row.vehicle_start))
        return dict(grid_time=grid_time.isoformat(), vehicle_time=vehicle_time.isoformat(),
                    ev_kw=float(total[index]), charging_vehicles=int(active[index]),
                    trafo_loading_percent=float(row.trafo))

    static = {}
    for row in case["static"]:
        if row["method"] in ("FNN", "FNN_rural"):
            np.testing.assert_allclose(row["ev_kw"], row["g"] * installed_kw, rtol=0, atol=1e-7)
            static[row["method"]] = dict(power_coincidence_factor=row["g"], ev_kw=row["ev_kw"],
                                         trafo_loading_percent=row["trafo"])
    return dict(
        reference_case=case["spec"]["label"], demand_sha256=annual["demand_sha256"],
        seed=archive["seed"], days=annual["covered_days"], steps=len(steps), minutes_per_step=15,
        vehicles=count, rated_kw_per_vehicle=rated_kw, installed_kw=installed_kw,
        power_coincidence_factor=float(total.max() / installed_kw),
        max_charging_vehicle_fraction=float(active.max() / count), active_power_above_kw=active_kw,
        peak_power=observation(total.argmax()), peak_transformer=observation(scan.trafo.idxmax()),
        peak_count_steps=[observation(i) for i in np.flatnonzero(active == active.max())],
        static_at_base_net_import_peak=static,
    )


if __name__ == "__main__":
    output = ROOT / "results/data/charging_coincidence.json"
    output.write_text(json.dumps(compare(), indent=2, allow_nan=False) + "\n")
