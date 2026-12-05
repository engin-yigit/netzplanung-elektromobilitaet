"""Analyze technical NOW survey fields using the published categories."""
import re
import numpy as np
import pandas as pd

SHARE_BINS = ('0_to_25', 'over_25_to_50', 'over_50_to_75',
              'over_75_to_90', 'over_90_to_100')

BEV = 'Vollelektrisches Fahrzeug (BEV)'
PHEV = 'Plug-In-Hybridfahrzeug'
SHARE_LABELS = ['Bis einschließlich 25%', 'Über 25 bis einschließlich 50%',
                'Über 50 bis einschließlich 75%', 'Über 75 bis einschließlich 90%', 'Über 90%']
FREQUENCIES = ['Täglich oder fast täglich', 'Mehr als einmal pro Woche', 'Einmal pro Woche',
               'Ein bis dreimal pro Monat', 'Einmal pro Monat', 'Nie']
WORK_LABELS = ['Ja, kostenlos', 'Ja, kostenpflichtig', 'Nein',
               'Bin nicht erwerbstätig bzw. habe keine feste Arbeitsstelle']
TIME_BINS = ['06_10', '10_12', '12_15', '15_18', '18_21', '21_24', '00_06']
SOC_BINS = ['below_10', '10_to_below_20', '20_to_below_50', '50_to_below_80', '80_to_below_100']
TECHNICAL_COLUMNS = ['FAH2', 'FAH4', 'FAH6', 'FF2[SQ001]', 'FF2[SQ002]', 'FF3Antrieb',
                     'FF4', 'FF7', 'FPL3[SQ001]', 'FPL3[SQ002]', 'FPL3[SQ003]',
                     'FPL4[SQ001]', 'FPL8', 'FOL2'] + [
    f'FPL{question}[SQ001_SQ{i:03d}]' for question, size in [(5, 7), (6, 5), (7, 2)]
    for i in range(1, size+1)]


def clean(value):
    if pd.isna(value):
        return ''
    value = re.sub(r'\s+', ' ', str(value)).strip()
    return '' if value in ('', '.', 'keine Antwort') else value


def interpret(frame):
    """Each row describes a respondent reference vehicle. Single-type fleets require both vehicle counts. Mixed households need an explicit reference type. Count contradictions and exclude them from BEV and PHEV groups."""
    raw = frame.loc[:, TECHNICAL_COLUMNS].map(clean)
    result = raw.copy()
    counts = []
    invalid = pd.Series(False, index=raw.index)
    for source, name in [('FF2[SQ001]', 'bev_count'), ('FF2[SQ002]', 'phev_count')]:
        numeric = pd.to_numeric(raw[source].where(raw[source].ne('')), errors='coerce')
        bad = raw[source].ne('') & (numeric.isna() | numeric.lt(0) | numeric.gt(9) | numeric.mod(1).ne(0))
        invalid |= bad
        result[name] = numeric.mask(bad)
        counts.append(result[name])
    bev, phev = counts
    reference = raw.FF3Antrieb
    explicit_bev, explicit_phev = reference.eq(BEV), reference.eq(PHEV)
    conflict = (explicit_bev & bev.eq(0)) | (explicit_phev & phev.eq(0))
    unknown_explicit = reference.ne('') & ~reference.isin([BEV, PHEV])
    kind = pd.Series('unresolved', index=raw.index)
    basis = pd.Series('insufficient_counts_or_mixed_without_reference', index=raw.index)
    no_explicit = reference.eq('')
    for label, condition in [('BEV', bev.gt(0) & phev.eq(0)), ('PHEV', bev.eq(0) & phev.gt(0))]:
        selected = no_explicit & condition
        kind.loc[selected] = label
        basis.loc[selected] = 'pure_household_fleet'
    for label, condition in [('BEV', explicit_bev), ('PHEV', explicit_phev)]:
        kind.loc[condition] = label
        basis.loc[condition] = 'explicit_reference_vehicle'
    kind.loc[no_explicit & bev.eq(0) & phev.eq(0)] = 'no_EV'
    kind.loc[invalid | unknown_explicit | conflict] = 'conflict_or_invalid'
    result['reference_type'] = kind
    result['type_basis'] = basis
    result['invalid_fleet_counts'] = invalid
    result['type_conflict'] = conflict
    result['resident'] = raw.FAH4.map({'Ja, ich wohne in diesem Gebäude.': 'yes',
                                     'Nein, ich wohne nicht in diesem Gebäude.': 'no'})
    result['pv'] = raw.FAH6.map({'Ja': 'yes', 'Nein': 'no'})
    result['work_access'] = raw.FOL2.map(dict(zip(WORK_LABELS, ['free', 'paid', 'none', 'not_employed'])))
    result['home_share_category'] = raw.FPL8.map(dict(zip(SHARE_LABELS, SHARE_BINS)))
    return result


def share_summary(frame):
    counts = frame.home_share_category.value_counts().reindex(SHARE_BINS, fill_value=0)
    valid = int(counts.sum())
    return {
        'respondents': len(frame), 'valid_home_share_responses': valid,
        'missing_or_unrecognized_home_share_responses': len(frame)-valid,
        'home_share_category_counts': {k: int(v) for k, v in counts.items()},
        'fraction_over_90_home': float(counts.iloc[-1]/valid) if valid else None,
        'mean_self_estimated_share_bounds_pct': [float(np.dot(counts, bounds)/valid)
                                               for bounds in ([0, 25, 50, 75, 90], [25, 50, 75, 90, 100])]
                                              if valid else None,
    }


def multiselect(frame, question, labels):
    columns = [f'FPL{question}[SQ001_SQ{i:03d}]' for i in range(1, len(labels)+1)]
    values = frame[columns]
    unexpected = ~values.isin(['', '0', '1'])
    if unexpected.to_numpy().any():
        raise ValueError(f'Unknown multiple-choice encoding for FPL{question}')
    selected = values.eq('1')
    valid = selected.any(axis=1)
    # Treat empty cells as unselected only within an answered matrix.
    # An entirely empty row indicates no answer or a question that was skipped.
    denominator = int(valid.sum())
    counts = selected.loc[valid].sum().to_numpy(dtype=int)
    return {'respondents_with_any_selection': denominator,
            'not_answered_or_not_asked': len(frame)-denominator,
            'selected_counts': dict(zip(labels, counts.tolist())),
            'fraction_of_answering_respondents': dict(zip(labels,
                (counts/denominator).tolist() if denominator else [None]*len(labels))),
            'multiple_answers_allowed': True}


def group_summary(frame, details=False):
    result = share_summary(frame)
    if details:
        mileage = pd.to_numeric(frame.FF7.where(frame.FF7.ne('')), errors='coerce')
        valid_mileage = mileage.between(0, 80000) & mileage.mod(1).eq(0)
        mileage = mileage.loc[valid_mileage]
        result['self_reported_annual_mileage_km'] = {
            'valid_responses': len(mileage),
            'missing_or_invalid_responses': len(frame)-len(mileage),
            'zero_mileage_responses': int(mileage.eq(0).sum()),
            'quantiles': dict(zip(['p10', 'median', 'p90'], mileage.quantile([.1, .5, .9]).tolist()))
                         if len(mileage) else None,
        }
        frequency = frame['FPL4[SQ001]'].value_counts().reindex(FREQUENCIES, fill_value=0)
        result['home_frequency'] = {
            'valid_responses': int(frequency.sum()), 'counts': {k: int(v) for k, v in frequency.items()},
            'not_answered_or_not_asked': len(frame)-int(frequency.sum())}
        result['typical_home_charging_clock_bins'] = multiselect(frame, 5, TIME_BINS)
        result['typical_home_starting_soc_bins'] = multiselect(frame, 6, SOC_BINS)
        result['typical_home_charge_completion'] = multiselect(frame, 7, ['full_80_to_100', 'top_up'])
    return result


def summarize(frame):
    data = interpret(frame)
    resident = data.resident.eq('yes')
    main = resident & data.reference_type.eq('BEV')
    masks = {
        'all_respondents': pd.Series(True, index=data.index),
        'BEV_reference_resident': main,
        'PHEV_reference_resident': resident & data.reference_type.eq('PHEV'),
        'single_BEV_resident': main & data.bev_count.eq(1) & data.phev_count.eq(0),
    }
    groups = {name: group_summary(data.loc[mask], details=True) for name, mask in masks.items()}
    for pv in ['yes', 'no']:
        for access in ['free', 'paid', 'none', 'not_employed']:
            mask = main & data.pv.eq(pv) & data.work_access.eq(access)
            groups[f'BEV_resident_pv_{pv}_work_{access}'] = group_summary(data.loc[mask], details=True)
    groups['BEV_resident_private_vehicle'] = group_summary(data.loc[main & data.FF4.eq('Ein Privatfahrzeug')])
    groups['BEV_resident_company_vehicle'] = group_summary(data.loc[main & data.FF4.eq('Einen Dienstwagen')])
    quality = {
        'rows': len(data),
        'reference_type_counts': {str(k): int(v) for k, v in data.reference_type.value_counts().items()},
        'reference_type_basis_counts': {str(k): int(v) for k, v in data.loc[main, 'type_basis'].value_counts().items()},
        'invalid_fleet_count_rows': int(data.invalid_fleet_counts.sum()),
        'contradictory_reference_type_rows': int(data.type_conflict.sum()),
        'BEV_resident_unknown_pv': int((main & data.pv.isna()).sum()),
        'BEV_resident_unknown_work_access': int((main & data.work_access.isna()).sum()),
        'BEV_reference_unknown_residence': int((data.reference_type.eq('BEV') & data.resident.isna()).sum()),
        'BEV_resident_missing_bev_count': int((main & data.bev_count.isna()).sum()),
        'BEV_resident_missing_phev_count': int((main & data.phev_count.isna()).sum()),
    }
    for name, allowed in [('FAH6', ['Ja', 'Nein']), ('FOL2', WORK_LABELS), ('FPL8', SHARE_LABELS),
                          ('FPL4[SQ001]', FREQUENCIES), ('FF3Antrieb', [BEV, PHEV])]:
        quality[f'unrecognized_{name}_rows'] = int((data[name].ne('') & ~data[name].isin(allowed)).sum())
    return {'data_quality': quality, 'groups': groups}
