import unittest
import pandas as pd
from emob_netz.now_survey import TECHNICAL_COLUMNS, BEV, PHEV, interpret, summarize, SHARE_BINS


def row(**fields):
    return {**dict.fromkeys(TECHNICAL_COLUMNS, ''), **fields}


class SurveyTests(unittest.TestCase):
    def test_unknown_count_is_not_zero_and_mixed_fleet_needs_reference(self):
        data = pd.DataFrame([
            row(**{'FF2[SQ001]': '1', 'FF2[SQ002]': ''}),
            row(**{'FF2[SQ001]': '1', 'FF2[SQ002]': '0'}),
            row(**{'FF2[SQ001]': '1', 'FF2[SQ002]': '1'}),
            row(**{'FF2[SQ001]': '1', 'FF2[SQ002]': '1', 'FF3Antrieb': BEV}),
            row(**{'FF2[SQ001]': '0', 'FF2[SQ002]': '1', 'FF3Antrieb': BEV}),
            row(**{'FF2[SQ001]': '0', 'FF2[SQ002]': '1', 'FF3Antrieb': PHEV}),
        ])
        result = interpret(data)
        self.assertEqual(result.reference_type.tolist(),
                         ['unresolved', 'BEV', 'unresolved', 'BEV', 'conflict_or_invalid', 'PHEV'])

    def test_nonresponse_is_not_a_negative_multiselect_response(self):
        data = pd.DataFrame([
            row(**{'FPL5[SQ001_SQ001]': '1', 'FPL5[SQ001_SQ005]': '1'}), row(),
        ])
        result = summarize(data)['groups']['all_respondents']['typical_home_charging_clock_bins']
        self.assertEqual(result['respondents_with_any_selection'], 1)
        self.assertEqual(result['not_answered_or_not_asked'], 1)
        self.assertEqual(result['fraction_of_answering_respondents']['06_10'], 1)
        self.assertEqual(result['fraction_of_answering_respondents']['18_21'], 1)

    def test_category_mean_is_an_interval_and_strata_preserve_joint_fields(self):
        common = {'FF2[SQ001]': '1', 'FF2[SQ002]': '0', 'FAH4': 'Ja, ich wohne in diesem Gebäude.'}
        data = pd.DataFrame([
            row(**common, FAH6='Ja', FOL2='Ja, kostenlos', FPL8='Über 90%'),
            row(**common, FAH6='Nein\xa0', FOL2='Nein\xa0', FPL8='Bis einschließlich 25%'),
            row(**common, FAH6='keine Antwort', FPL8=''),
        ])
        result = summarize(data)
        group = result['groups']['BEV_reference_resident']
        self.assertEqual(group['valid_home_share_responses'], 2)
        self.assertEqual(group['mean_self_estimated_share_bounds_pct'], [45, 62.5])
        self.assertEqual(result['groups']['BEV_resident_pv_yes_work_free']['home_share_category_counts'][SHARE_BINS[-1]], 1)
        self.assertEqual(result['groups']['BEV_resident_pv_no_work_none']['home_share_category_counts'][SHARE_BINS[0]], 1)
        self.assertEqual(result['data_quality']['BEV_resident_unknown_pv'], 1)

    def test_invalid_counts_and_multiselect_encoding_remain_visible(self):
        data = pd.DataFrame([row(**{'FF2[SQ001]': '-1', 'FF2[SQ002]': '0'})])
        self.assertEqual(summarize(data)['data_quality']['invalid_fleet_count_rows'], 1)
        with self.assertRaises(ValueError):
            summarize(pd.DataFrame([row(**{'FPL5[SQ001_SQ001]': 'unexpected'})]))


if __name__ == '__main__':
    unittest.main()
