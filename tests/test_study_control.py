"""Test network decisions and charging control."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from run_study import C, Grid, bad, choose_control, step, update_hold, validate_frozen_config


class LinearGrid:
    """Provide a deterministic transformer response for a complete charging step."""

    def __init__(self, base):
        self.base = base
        self.calls = []

    def solve(self, power):
        self.calls.append(np.array(power, copy=True))
        return dict(trafo=self.base + 2 * float(sum(power)), line=50.,
                    umin=.98, umax=1.02)


def charging_request(energy=12.):
    e = np.full(2, energy)
    active = np.zeros(2, dtype=bool)
    zero = np.zeros(2)
    home = np.ones(2, dtype=bool)
    proposal = step(e, active, zero, home, zero, 60., 1., 1., np.full(2, 11.))
    return e, active, zero, home, proposal


class StudyDecisionTests(unittest.TestCase):
    def test_changed_declared_physics_cannot_silently_use_old_code_defaults(self):
        validate_frozen_config(C)
        with self.assertRaisesRegex(ValueError, 'control_floor_kw'):
            validate_frozen_config(dict(C, control_floor_kw=3.7))

    def test_bad_checks_each_limit_and_accepts_exact_nameplate(self):
        valid = dict(trafo=100., line=100., umin=.9, umax=1.1)
        self.assertFalse(bad(valid))
        for key, value in [('trafo', 100.01), ('line', 100.01),
                           ('umin', .899), ('umax', 1.101)]:
            with self.subTest(key=key):
                self.assertTrue(bad(dict(valid, **{key: value})))

    def test_affected_selects_only_the_feeder_with_line_or_voltage_violation(self):
        grid = Grid.__new__(Grid)
        grid.ids = [0, 1]
        grid.evbranch = np.array([1, 2])
        grid.linebranch = np.array([1, 2])
        grid.branch = {0: 0, 1: 1, 2: 2, 3: 1, 4: 2}
        grid.net = SimpleNamespace(
            res_trafo=pd.DataFrame({'loading_percent': [80.]}),
            res_line=pd.DataFrame({'loading_percent': [80., 101.]}),
            res_bus=pd.DataFrame({'vm_pu': [1., 1., 1., 1., 1.]},
                                 index=[0, 1, 2, 3, 4]))
        np.testing.assert_array_equal(grid.affected(), [False, True])
        grid.net.res_line.loc[1, 'loading_percent'] = 80.
        grid.net.res_bus.loc[3, 'vm_pu'] = .899
        np.testing.assert_array_equal(grid.affected(), [True, False])
        grid.net.res_trafo.loc[0, 'loading_percent'] = 101.
        np.testing.assert_array_equal(grid.affected(), [True, True])

    def test_hold_remains_until_release_threshold_then_clears(self):
        grid = Grid.__new__(Grid)
        grid.ids = [0, 1]
        grid.evbranch = np.array([1, 2])
        grid.linebranch = np.array([1, 2])
        grid.branch = {0: 0, 1: 1, 2: 2}
        grid.net = SimpleNamespace(
            res_trafo=pd.DataFrame({'loading_percent': [97.]}),
            res_line=pd.DataFrame({'loading_percent': [99., 80.]}),
            res_bus=pd.DataFrame({'vm_pu': [1., 1., 1.]}, index=[0, 1, 2]))
        np.testing.assert_array_equal(update_hold(grid, np.array([True, False])),
                                      [True, False])
        np.testing.assert_array_equal(update_hold(grid, np.array([False, False])),
                                      [False, False])
        grid.net.res_line.loc[0, 'loading_percent'] = 97.
        np.testing.assert_array_equal(update_hold(grid, np.array([True, False])),
                                      [False, False])

    def test_control_does_nothing_without_a_held_feeder(self):
        e, active, zero, home, proposal = charging_request()
        grid = LinearGrid(70.)
        raw = grid.solve(proposal[2])
        result, metrics, cap = choose_control(
            grid, e, active, zero, home, zero, 1., 1.,
            np.array([False, False]), proposal, raw)
        self.assertIs(result, proposal)
        self.assertIs(metrics, raw)
        self.assertEqual(cap, 11.)
        self.assertEqual(len(grid.calls), 1)

    def test_lower_transformer_target_keeps_line_limits_and_release_gap(self):
        grid = Grid.__new__(Grid)
        grid.ids = [0]
        grid.evbranch = grid.linebranch = np.array([1])
        grid.net = SimpleNamespace(
            res_trafo=pd.DataFrame({'loading_percent': [96.]}),
            res_line=pd.DataFrame({'loading_percent': [97.]}),
            res_bus=pd.DataFrame({'vm_pu': [1.]}))
        self.assertFalse(grid.affected().any())
        grid.trafo_target_percent = 95.
        self.assertTrue(grid.affected().all())
        grid.net.res_trafo.loc[0, 'loading_percent'] = 94.
        self.assertFalse(grid.affected().any())
        self.assertTrue(update_hold(grid, np.array([True])).all())
        grid.net.res_trafo.loc[0, 'loading_percent'] = 93.
        self.assertFalse(update_hold(grid, np.array([True])).any())

    def test_target_changes_power_search_but_not_overload_definition(self):
        e, active, zero, home, proposal = charging_request()
        grid = LinearGrid(54.)
        grid.trafo_target_percent = 95.
        raw = grid.solve(proposal[2])
        self.assertEqual(raw['trafo'], 98.)
        self.assertFalse(bad(raw))
        _, metrics, cap = choose_control(
            grid, e, active, zero, home, zero, 1., 1.,
            np.array([True, True]), proposal, raw)
        self.assertLess(cap, 11.)
        self.assertLessEqual(metrics['trafo'], 95.)
        self.assertGreater(metrics['trafo'], 94.6)

    def test_control_reports_failure_when_floor_cannot_fix_overload(self):
        e, active, zero, home, proposal = charging_request()
        grid = LinearGrid(95.)
        raw = grid.solve(proposal[2])
        result, metrics, cap = choose_control(
            grid, e, active, zero, home, zero, 1., 1.,
            np.array([True, True]), proposal, raw)
        self.assertEqual(cap, 4.2)
        np.testing.assert_allclose(result[2], [4.2, 4.2])
        self.assertTrue(bad(metrics))

    def test_control_finds_feasible_cap_without_curtailing_other_feeder(self):
        e, active, zero, home, proposal = charging_request()
        grid = LinearGrid(65.)
        raw = grid.solve(proposal[2])
        result, metrics, cap = choose_control(
            grid, e, active, zero, home, zero, 1., 1.,
            np.array([True, False]), proposal, raw)
        self.assertGreater(cap, 4.2)
        self.assertLess(cap, 11.)
        self.assertFalse(bad(metrics))
        self.assertEqual(result[2][1], 11.)
        self.assertAlmostEqual(result[2][0], cap)
        self.assertLessEqual(100. - metrics['trafo'], .2)

    def test_control_does_not_clip_a_request_already_below_floor(self):
        e, active, zero, home, proposal = charging_request(59.8)
        grid = LinearGrid(70.)
        raw = grid.solve(proposal[2])
        result, metrics, cap = choose_control(
            grid, e, active, zero, home, zero, 1., 1.,
            np.array([True, True]), proposal, raw)
        self.assertIs(result, proposal)
        self.assertIs(metrics, raw)
        self.assertEqual(cap, 11.)
        self.assertEqual(len(grid.calls), 1)


if __name__ == '__main__':
    unittest.main()
