import math
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from screen_thermal_year import thermal_peaks
from emob_netz.thermal import temperature_rises, winding_parameters


class ThermalYearTest(unittest.TestCase):
    def test_winding_response_keeps_oil_and_uses_k22_once(self):
        parameters = winding_parameters()
        self.assertEqual(parameters["time_constant_minutes"], 4)
        self.assertEqual(parameters["effective_minutes"], 8)
        self.assertEqual(parameters["sensitivity_effective_minutes"], 4)
        load = [0.0, 100.0, 0.0]
        oil, main = temperature_rises(load, 3.75)
        other_oil, sensitivity = temperature_rises(load, 3.75, k22=parameters["sensitivity_k22"])
        np.testing.assert_array_equal(oil, other_oil)
        for trace, minutes in [(main, 8), (sensitivity, 4)]:
            peak = 23 * (1 - math.exp(-15 / minutes))
            self.assertAlmostEqual(trace[1, -1], peak)
            self.assertAlmostEqual(trace[2, 0], peak * math.exp(-1 / minutes))

    def test_invalid_winding_factor_is_rejected(self):
        for factor in (0, -1, math.inf, math.nan):
            with self.subTest(k22=factor), self.assertRaises(ValueError):
                temperature_rises([100.0], 3.75, k22=factor)

    def test_monday_load_pulse_keeps_sunday_oil_and_winding_states(self):
        clock = pd.date_range(
            "2016-01-04", periods=673, freq="15min", tz="Europe/Berlin"
        )
        load = np.full(len(clock), 50.0)
        load[-1] = 100.0
        result = thermal_peaks(clock, load, 3.75)
        self.assertEqual(result["evaluated_steps"], 673 - 96)
        p = result["hotspot_peak"]
        self.assertEqual(p["time"], "2016-01-11T00:15:00+01:00")
        oil_at_50 = 55 * ((1 + 3.75 * 0.5**2) / 4.75) ** 0.8
        self.assertAlmostEqual(
            p["top_oil_rise_k"], 55 + (oil_at_50 - 55) * math.exp(-15 / 180)
        )
        self.assertAlmostEqual(
            p["winding_over_oil_k"], 23 + (23 * 0.5**1.6 - 23) * math.exp(-15 / 8)
        )

    def test_gap_restarts_at_equilibrium_and_discards_second_warmup(self):
        first = pd.date_range(
            "2016-01-04", periods=100, freq="15min", tz="Europe/Berlin"
        )
        second = pd.date_range(
            "2016-02-01", periods=100, freq="15min", tz="Europe/Berlin"
        )
        # The second section starts at thermal equilibrium at rated load. Only its first interval is hot.
        load = np.zeros(200)
        load[100] = 100
        result = thermal_peaks(first.append(second), load, 3.75)
        self.assertEqual([s["evaluated_steps"] for s in result["sections"]], [4, 4])
        p = result["hotspot_peak"]
        self.assertEqual(p["time"], "2016-02-02T00:01:00+01:00")
        oil_at_zero = 55 * (1 / 4.75) ** 0.8
        cooling_minutes = 95 * 15 + 1
        self.assertAlmostEqual(
            p["top_oil_rise_k"],
            oil_at_zero + (55 - oil_at_zero) * math.exp(-cooling_minutes / 180),
        )
        self.assertAlmostEqual(
            p["winding_over_oil_k"], 23 * math.exp(-cooling_minutes / 8)
        )
