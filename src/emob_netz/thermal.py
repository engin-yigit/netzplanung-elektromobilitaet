"""Estimate two ONAN thermal states from quarter-hour current magnitudes."""

import numpy as np
from emob_netz.operating_cases import OPERATING_CASES

THERMAL = OPERATING_CASES["thermal"]
WINDING_MINUTES = THERMAL["winding_time_constant_minutes"]
WINDING_K22 = THERMAL["winding_k22"]
SENSITIVITY_K22 = THERMAL["sensitivity_k22"]


def winding_parameters():
    """Record both effective response times alongside the nominal winding constant."""
    return dict(
        time_constant_minutes=WINDING_MINUTES,
        k22=WINDING_K22,
        effective_minutes=WINDING_K22 * WINDING_MINUTES,
        sensitivity_k22=SENSITIVITY_K22,
        sensitivity_effective_minutes=SENSITIVITY_K22 * WINDING_MINUTES,
    )


def temperature_rises(
    loading_percent, loss_ratio,
    oil_minutes=THERMAL["oil_time_constant_minutes"],
    winding_minutes=WINDING_MINUTES,
    *, k22=WINDING_K22,
):
    """Minute samples, held quarter-hour current, constant ambient, no overshoot.

    Starts at equilibrium with the first load. For k11 = k21 = 1 the
    winding-to-oil gradient has one time constant, k22 * winding_minutes
    (IEC 60076-7:2018, Eq. 7). See METHODIK.md. Both rises are in K.
    """
    load = np.asarray(loading_percent, dtype=float) / 100.0
    if (
        load.ndim != 1
        or not load.size
        or not np.isfinite(load).all()
        or np.any(load < 0)
    ):
        raise ValueError("Expected a non-empty finite nonnegative current series")
    if not all(np.isfinite(v) and v > 0 for v in (loss_ratio, oil_minutes, winding_minutes, k22)):
        raise ValueError("Loss ratio, time constants and k22 must be positive and finite")
    oil_target = THERMAL["rated_oil_rise_k"] * (
        (1 + loss_ratio * load**2) / (1 + loss_ratio)
    ) ** THERMAL["oil_exponent"]
    winding_target = THERMAL["rated_winding_rise_k"] * load**THERMAL["winding_exponent"]
    oil, winding = oil_target[0], winding_target[0]
    minutes = np.arange(1, 16)
    oil_decay = np.exp(-minutes / oil_minutes)
    winding_decay = np.exp(-minutes / (k22 * winding_minutes))
    top_oil = np.empty((len(load), 15))
    winding_over_oil = np.empty_like(top_oil)
    for i, (steady_oil, steady_winding) in enumerate(zip(oil_target, winding_target)):
        oils = steady_oil + (oil - steady_oil) * oil_decay
        windings = steady_winding + (winding - steady_winding) * winding_decay
        top_oil[i] = oils
        winding_over_oil[i] = windings
        oil, winding = oils[-1], windings[-1]
    return top_oil, winding_over_oil


def hotspot_rise(loading_percent, loss_ratio,
                 oil_minutes=THERMAL["oil_time_constant_minutes"],
                 winding_minutes=WINDING_MINUTES, *, k22=WINDING_K22):
    """Compute hotspot rise for each minute of the given load series."""
    oil, winding = temperature_rises(
        loading_percent, loss_ratio, oil_minutes, winding_minutes, k22=k22
    )
    return oil + winding
