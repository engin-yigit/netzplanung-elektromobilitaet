import unittest
import numpy as np
import pandas as pd
from emob_netz.calendar import IncompleteWeekError, paired_week


class CalendarTests(unittest.TestCase):
    def setUp(self):
        self.grid = pd.date_range('2016-01-01', '2017-01-01', freq='15min', inclusive='left', tz='Europe/Berlin')
        self.ev = pd.date_range('2020-01-01', periods=35040, freq='15min')

    def test_complete_joint_week_has_no_energy_duplication(self):
        frame = paired_week(self.grid, self.ev, '2016-02-08', '2020-02-10')
        self.assertEqual(len(frame), 672)
        np.testing.assert_array_equal(np.diff(frame.vehicle_step), np.ones(671))
        self.assertEqual(frame.grid_time.dt.weekday.tolist(), frame.vehicle_clock_label.dt.weekday.tolist())
        self.assertEqual(frame.grid_time.iloc[-1].hour, 23)

    def test_source_datetime_resolution_is_not_a_time_step(self):
        original=paired_week(self.grid,self.ev,'2016-02-08','2020-02-10')
        minute=paired_week(self.grid,self.ev.as_unit('s'),'2016-02-08','2020-02-10')
        np.testing.assert_array_equal(original.vehicle_step,minute.vehicle_step)

    def test_dst_week_is_rejected_instead_of_changing_events(self):
        for grid_start, ev_start in [('2016-03-21', '2020-03-23'), ('2016-10-24', '2020-10-26')]:
            with self.assertRaises(IncompleteWeekError):
                paired_week(self.grid, self.ev, grid_start, ev_start)

    def test_invalid_week_or_time_basis_is_rejected(self):
        with self.assertRaises(ValueError):
            paired_week(self.grid, self.ev, '2016-02-08', '2020-02-11')
        with self.assertRaises(ValueError):
            paired_week(self.grid.tz_localize(None), self.ev, '2016-02-08', '2020-02-10')
        with self.assertRaises(IncompleteWeekError):
            paired_week(self.grid, self.ev, '2016-12-26', '2020-12-28')


if __name__ == '__main__':
    unittest.main()
