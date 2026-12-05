"""Recompute the paired transformer peak snapshot from the supplied inputs."""

import argparse
import json
from math import sqrt

import numpy as np

from run_study import Grid, ROOT, history
from emob_netz.operating_cases import OPERATING_CASES, STUDY_CONFIG

METRICS = {"trafo": "trafo_percent", "umin": "min_voltage_pu", "ev_kw": "ev_kw"}
SEARCH = OPERATING_CASES["rated_current_search"]


def receiving_voltage(sending_v, impedance_ohm, power_va):
    """Solve the series-impedance phasor equation on the high-voltage branch."""
    # Use the receiving voltage as the phase reference and solve for its square.
    drop_term = impedance_ohm * power_va.conjugate()
    linear_term = sending_v**2 - 2 * drop_term.real
    discriminant = linear_term**2 - 4 * abs(drop_term)**2
    if linear_term <= 0 or discriminant < 0:
        raise ValueError("No high-voltage solution for the transformer phasor equation")
    return sqrt((linear_term + sqrt(discriminant)) / 2)


def transformer_voltage_check(grid, grid_step, charging):
    """Compare a series-impedance estimate and the AC voltage on the LV bus."""
    grid.apply(grid_step)
    net = grid.net
    trafo = net.trafo.iloc[0]
    if trafo.tap_pos != trafo.tap_neutral:
        raise ValueError("The voltage estimate requires a neutral transformer tap")
    nominal_v = float(trafo.vn_lv_kv * 1000)
    no_load_v = nominal_v * float(net.ext_grid.iloc[0].vm_pu)
    impedance_base = nominal_v**2 / (float(trafo.sn_mva) * 1e6)
    resistance = impedance_base * float(trafo.vkr_percent) / 100
    reactance = impedance_base * np.sqrt(trafo.vk_percent**2 - trafo.vkr_percent**2) / 100
    powers = ["p_mw", "q_mvar"]
    load = net.load.drop(grid.ids).loc[lambda rows: rows.in_service]
    generation = net.sgen.loc[net.sgen.in_service]
    load_mva = load[powers].multiply(load.scaling, axis=0).sum()
    generation_mva = generation[powers].multiply(generation.scaling, axis=0).sum()
    active_kw, reactive_kvar = (load_mva - generation_mva) * 1000
    active_kw += charging.sum()
    impedance = complex(resistance, reactance)
    net_power_va = 1000 * complex(active_kw, reactive_kvar)
    approximate_pu = receiving_voltage(no_load_v, impedance, net_power_va) / nominal_v
    grid.first = True
    grid.solve(charging)
    lv_bus = int(trafo.lv_bus)
    reference_pu = float(net.res_bus.at[lv_bus, "vm_pu"])
    difference = abs(approximate_pu - reference_pu)
    tolerance = OPERATING_CASES["tolerances"]["transformer_drop_approximation_pu"]
    if difference > tolerance:
        raise ValueError(f"Transformer LV voltage approximation differs by {difference:.6f} pu")
    return dict(
        method="series_impedance_phasor_high_voltage_root",
        grid_step=grid_step, lv_bus=lv_bus, rated_lv_voltage_v=nominal_v,
        no_load_voltage_v=no_load_v, active_kw=float(active_kw), reactive_kvar=float(reactive_kvar),
        uk_percent=float(trafo.vk_percent), ur_percent=float(trafo.vkr_percent),
        resistance_ohm=resistance, reactance_ohm=float(reactance),
        approximate_voltage_pu=float(approximate_pu), load_flow_voltage_pu=reference_pu,
        absolute_error_pu=float(difference), tolerance_pu=tolerance,
    )


def peak_grid(evidence):
    condition = evidence["condition"]
    return Grid(
        dict(count=condition["ev_count_original"], base=condition["base_pq_scale"],
             pv=condition["pv_scale"], placement=OPERATING_CASES["stress_case"]["placement"]),
        network_code=condition["network_code"],
    )


def peak_charging(grid):
    path = ROOT / "data/peak_charging_kw.json"
    charges = {int(key): value for key, value in json.loads(path.read_text()).items()}
    if set(charges) - set(grid.buses) or not all(
        0 <= power <= STUDY_CONFIG["home_station_kw"] for power in charges.values()
    ):
        raise ValueError("Invalid bus mapping or charging power")
    return np.array([charges.get(bus, 0.0) for bus in grid.buses])


def estimate_headroom(grid, grid_step, charging):
    """Find the active and reactive base-load multiplier at rated current with fixed EV demand."""

    def solve(scale, power):
        grid.spec["base"] = scale
        grid.apply(grid_step)
        grid.first = True
        metrics = grid.solve(power)
        hv = grid.net.res_trafo.iloc[0]
        return dict(metrics, hv_kva=float(1000 * np.hypot(hv.p_hv_mw, hv.q_hv_mvar)))

    low, high = SEARCH["low_base_scale"], SEARCH["high_base_scale"]
    if not solve(low, charging)["trafo"] < 100.0 < solve(high, charging)["trafo"]:
        raise ValueError("Rated current is outside the search interval in this snapshot")
    for _ in range(SEARCH["iterations"]):
        middle = (low + high) / 2
        if solve(middle, charging)["trafo"] < 100.0:
            low = middle
        else:
            high = middle
    scale = (low + high) / 2
    loaded = solve(scale, charging)
    unloaded = solve(scale, np.zeros_like(charging))
    return dict(
        grid_step=grid_step,
        base_scale=scale,
        scale_interval=[low, high],
        no_ev=unloaded,
        with_ev=loaded,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--export-input",
        action="store_true",
        help="Extract the snapshot from the complete reference demand archive",
    )
    parser.add_argument(
        "--write-headroom",
        action="store_true",
        help="Find and save no-EV preload at the rated-current crossing",
    )
    args = parser.parse_args()
    evidence = json.loads((ROOT / "results/data/no_ev_stress_comparison.json").read_text())
    peak = evidence["at_86_ev_trafo_peak"]
    grid = peak_grid(evidence)
    path = ROOT / "data/peak_charging_kw.json"
    if args.export_input:
        with np.load(ROOT / "results/generated/study_demand/reference.npz") as data:
            _, power, _ = history(data["drive"], data["home"], data["external"])
        charges = power[:, peak["original"]["vehicle_step"]]
        path.write_text(
            json.dumps(
                {int(bus): float(p) for bus, p in zip(grid.buses, charges) if p > 0},
                indent=2,
            )
            + "\n"
        )
    charging = peak_charging(grid)
    for label in ("no_ev", "original"):
        reference = peak[label]
        grid.apply(reference["grid_step"])
        grid.first = True
        metrics = grid.solve(
            charging if label == "original" else np.zeros_like(charging)
        )
        for key, column in METRICS.items():
            if abs(metrics[key] - reference[column]) > 1e-4:
                raise ValueError(f"{label}/{column} differs from the paired reference")
        variant = "No EV" if label == "no_ev" else "With EV"
        line = (
            f"{variant:8s} | Transformer {metrics['trafo']:.2f} % | U_min {metrics['umin']:.4f} pu"
            f" | EV {metrics['ev_kw']:.2f} kW"
        )
        print(line.replace(".", ","))

    drop = transformer_voltage_check(grid, peak["original"]["grid_step"], charging)
    print(
        f"Transformer LV bus | Estimate {drop['approximate_voltage_pu']:.6f} pu | "
        f"AC {drop['load_flow_voltage_pu']:.6f} pu | Error {drop['absolute_error_pu']:.6f} pu"
    )
    if args.write_headroom:
        result = estimate_headroom(
            grid,
            peak["original"]["grid_step"],
            charging,
        )
        (ROOT / "results/data/peak_headroom.json").write_text(
            json.dumps(result, indent=2) + "\n"
        )
        print(f"Preload at rated current: {result['no_ev']['hv_kva']:.2f} kVA")


if __name__ == "__main__":
    main()
