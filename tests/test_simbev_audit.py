import unittest
import pandas as pd
from emob_netz.simbev_audit import audit_events, probability_key


def fixture():
    return pd.DataFrame([
        dict(timestamp='2017-01-01 00:00:00',event_start=0,event_time=1,location='shopping',
             charging_use_case='urban_fast',soc_start=.5,soc_end=.59,energy_battery=5.4,energy_grid=6.,distance=0.),
        dict(timestamp='2017-01-01 00:45:00',event_start=3,event_time=1,location='driving',
             charging_use_case='',soc_start=.59,soc_end=.58,energy_battery=-.6,energy_grid=0.,distance=2.),
    ])


class SimbevAuditTests(unittest.TestCase):
    def audit(self, frame):
        return audit_events(frame,origin='2017-01-01',evaluation_start='2017-01-01',evaluation_end='2017-01-01 01:00')

    def test_only_documented_idle_is_restored_without_adding_energy(self):
        result = self.audit(fixture())
        self.assertEqual(result['reconstructed_idle_hours'], .5)
        self.assertEqual(result['evaluation_distance_km'], 2.)
        self.assertEqual(result['evaluation_driving_kwh'], .6)
        self.assertLess(result['full_history_balance_error_kwh'], 1e-9)

    def test_rounded_zero_energy_drive_is_still_a_drive(self):
        f=fixture();f.at[1,'energy_battery']=0.;f.at[1,'soc_end']=.59;f.at[1,'distance']=.03
        result=self.audit(f)
        self.assertEqual(result['reconstructed_idle_hours'],.5)

    def test_unexplained_gap_or_soc_reset_cannot_be_filled(self):
        for column,value in [('charging_use_case','home_detached'),('soc_end',.6)]:
            f=fixture();f.at[0,column]=value
            with self.assertRaisesRegex(ValueError,'Unresolved gap'):
                self.audit(f)

    def test_overlap_and_wrong_time_unit_are_rejected(self):
        f=fixture();f.at[1,'event_start']=0
        with self.assertRaises(ValueError):self.audit(f)
        f=fixture();f.at[1,'timestamp']='2017-01-01 00:03:00'
        with self.assertRaisesRegex(ValueError,'time-step units do not match'):self.audit(f)

    def test_published_subtypes_collide_and_must_not_coexist(self):
        self.assertEqual(probability_key('distance_LR_Klein_41_private.csv'),
                         probability_key('distance_LR_Klein_42_ridesharing.csv'))
        self.assertIsNone(probability_key('winter.csv'))


if __name__=='__main__':unittest.main()
