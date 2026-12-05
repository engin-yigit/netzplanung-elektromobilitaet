import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from field_study import delay_case, sessions
from emob_netz.charging import history
from emob_netz.thermal import hotspot_rise


class FieldStudyTest(unittest.TestCase):
    def test_rated_steady_state(self):
        np.testing.assert_allclose(hotspot_rise([100.0, 100.0], 4.0), 78.0)

    def test_pulse_heats_then_cools(self):
        trace = hotspot_rise([50.0, 120.0, 50.0], 4.0)
        self.assertGreater(trace[1, -1], trace[0, -1])
        self.assertLess(trace[1, -1], hotspot_rise([120.0], 4.0)[0, -1])
        self.assertLess(trace[2, -1], trace[1, -1])

    def test_week_boundary_preserves_charging_request_above_start_threshold(self):
        class UnconstrainedGrid:
            def apply(self, grid_step):
                pass

            def solve(self, power):
                return dict(trafo=40.0, line=30.0, umin=1.0, umax=1.0, ev_kw=sum(power))

            def affected(self, release=False):
                return np.zeros(2, dtype=bool)

        pairs = pd.DataFrame({"grid_step": [1], "vehicle_step": [1]})
        energy = np.full((2, 4), 53.0)
        zero = np.zeros((2, 3))
        home = np.ones((2, 3), dtype=bool)
        result = delay_case(
            UnconstrainedGrid(),
            pairs,
            energy,
            zero,
            zero,
            home,
            zero,
            latency=0,
            threshold=0.85,
            previous_power=np.array([11.0, 0.0]),
        )
        self.assertEqual(result["max_ev_kw"], 11.0)

    def test_vehicle_specific_home_limits(self):
        home = np.ones((3, 1), dtype=bool)
        zero = np.zeros(home.shape)
        rates = np.array([4.6, 11.0, 22.0])
        energy, power, _ = history(zero, home, zero, limits=rates)
        np.testing.assert_allclose(power[:, 0], rates)
        np.testing.assert_allclose(energy[:, 1] - energy[:, 0], rates * 0.25 * 0.9)

    def test_sessions_include_partial_last_interval_and_exclude_boundary_runs(self):
        clock = pd.date_range("2017-03-31 23:00", periods=10, freq="15min")
        power = np.array([[11.0, 0.0, 8.0, 2.0, 0.0, 0.0, 4.0, 0.0, 0.0, 4.0]])
        summer, winter = sessions(power, clock)
        self.assertEqual(
            (winter["sessions"], winter["mean_kwh"], winter["mean_minutes"]),
            (1, 2.5, 30.0),
        )
        self.assertEqual((summer["sessions"], summer["mean_kwh"]), (1, 1.0))
