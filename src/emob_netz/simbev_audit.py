"""Audit complete SimBEV event sequences before network allocation."""
import re
import numpy as np
import pandas as pd


def probability_key(name, region='LR_Klein'):
    match = re.fullmatch(r'(distance|speed|stand)_'+re.escape(region)+r'_(\d+_.+)\.csv', name)
    if not match:
        return None
    purpose = re.sub(r'^\d+_', '', match[2])
    return match[1], 'private' if purpose == 'ridesharing' else purpose


def restore_omitted_idle(frame, step_minutes=15):
    """The source omits the remaining dwell time after urban fast charging. Restore only a stationary gap with unchanged state of charge before the next trip. Reject other gaps and overlaps. Record provenance on inserted rows. Actual connection availability is unobserved."""
    rows, inferred_steps = [], 0
    for i, row in enumerate(frame.to_dict('records')):
        rows.append({**row, 'event_provenance':'source'})
        if i == len(frame)-1:
            continue
        following = frame.iloc[i+1]
        end = row['event_start']+row['event_time']
        gap = following.event_start-end
        if gap == 0:
            continue
        if (gap < 0 or row.get('charging_use_case') != 'urban_fast'
                or row['energy_grid'] <= 0 or row['location'] in ['driving', 'hpc']
                or following.location != 'driving' or following.energy_battery > 0
                or (following.energy_battery == 0 and following.get('distance',0) <= 0)
                or abs(row['soc_end']-following.soc_start) > 1e-6):
            raise ValueError(f'Unresolved gap or overlap. Cannot restore dwell time: row={i}, gap={gap}, previous={row}, next={following.to_dict()}')
        idle = {**row, 'timestamp':pd.Timestamp(row['timestamp'])+pd.Timedelta(minutes=row['event_time']*step_minutes),
                'event_start':end, 'event_time':gap, 'soc_start':row['soc_end'], 'soc_end':row['soc_end'],
                'energy_battery':0., 'energy_grid':0., 'distance':0.,
                'charging_use_case':'', 'event_provenance':'source_model_idle_after_urban_fast'}
        for field in ['station_charging_capacity', 'average_charging_power']:
            if field in idle:
                idle[field] = 0.
        if 'use_case' in idle:
            idle['use_case'] = 'idle_reconstructed'
        if 'destination' in idle:
            idle['destination'] = ''
        rows.append(idle)
        inferred_steps += gap
    return pd.DataFrame(rows), int(inferred_steps)


def audit_events(frame, *, origin, evaluation_start, evaluation_end, capacity_kwh=60,
                 efficiency=.9, step_minutes=15, balance_tolerance=.05,
                 soc_rounding_allowance=.0002, charge_rounding_tolerance=.0011):
    if (not np.isfinite([capacity_kwh,efficiency,step_minutes,balance_tolerance,
                         soc_rounding_allowance,charge_rounding_tolerance]).all()
            or capacity_kwh <= 0 or step_minutes <= 0 or not 0 < efficiency <= 1
            or min(balance_tolerance,soc_rounding_allowance,charge_rounding_tolerance) < 0):
        raise ValueError('Invalid audit units or precision tolerances')
    columns = ['event_start', 'event_time', 'soc_start', 'soc_end', 'energy_battery', 'energy_grid', 'distance']
    values = frame[columns].to_numpy(dtype=float)
    if len(frame) == 0 or not np.isfinite(values).all():
        raise ValueError('Empty event sequence or non-finite values')
    starts, durations = frame.event_start.to_numpy(), frame.event_time.to_numpy()
    if ((starts < 0).any() or (durations < 0).any()
            or not np.equal(starts, np.floor(starts)).all()
            or not np.equal(durations, np.floor(durations)).all()):
        raise ValueError('Invalid event positions or durations')
    zero = durations == 0
    if (np.abs(frame.loc[zero, ['energy_battery', 'energy_grid', 'distance']].to_numpy()) > 1e-8).any():
        raise ValueError('Nonzero energy or distance in a zero-duration event')
    frame = frame.loc[~zero].reset_index(drop=True)
    if frame.empty:
        raise ValueError('No positive-duration events')
    frame, inferred_steps = restore_omitted_idle(frame, step_minutes)
    starts, durations = frame.event_start.to_numpy(), frame.event_time.to_numpy()
    if len(frame) == 0 or not np.array_equal(starts[1:], (starts+durations)[:-1]):
        raise ValueError('Missing or overlapping event intervals')
    timestamp = pd.DatetimeIndex(pd.to_datetime(frame.timestamp))
    expected = pd.Timestamp(origin) + pd.to_timedelta(starts*step_minutes, unit='min')
    if not timestamp.equals(expected):
        raise ValueError('Timestamps and time-step units do not match')
    soc = frame[['soc_start', 'soc_end']].to_numpy()
    if (soc < -1e-6).any() or (soc > 1+1e-6).any():
        raise ValueError('State of charge is outside battery limits')
    if not np.allclose(frame.soc_start.iloc[1:], frame.soc_end.iloc[:-1], atol=1e-6, rtol=0):
        raise ValueError('Battery state was reset or is discontinuous')
    energy = frame.energy_battery.to_numpy()
    grid = frame.energy_grid.to_numpy()
    delta = (frame.soc_end.to_numpy()-frame.soc_start.to_numpy())*capacity_kwh
    if np.max(np.abs(delta-energy)) > capacity_kwh*soc_rounding_allowance+charge_rounding_tolerance:
        raise ValueError('Event energy differs from the rounded state of charge')
    balance = float(delta.sum()-energy.sum())
    if abs(balance) > balance_tolerance:
        raise ValueError(f'Full-history energy balance violated: {balance} kWh')
    charging = energy > 0
    if ((grid < 0).any() or (frame.distance < 0).any()
            or np.max(np.abs(energy[charging]-efficiency*grid[charging]), initial=0) > charge_rounding_tolerance
            or (np.abs(grid[energy < 0]) > 1e-8).any()):
        raise ValueError('AC and battery energy limits are inconsistent')
    a = (pd.Timestamp(evaluation_start)-pd.Timestamp(origin)).total_seconds()/(step_minutes*60)
    b = (pd.Timestamp(evaluation_end)-pd.Timestamp(origin)).total_seconds()/(step_minutes*60)
    if starts[0] > a or (starts+durations)[-1] < b:
        raise ValueError('Evaluation interval extends beyond the source horizon')
    overlap = np.maximum(0, np.minimum(starts+durations, b)-np.maximum(starts, a))
    fraction = overlap/durations
    moving = energy < 0
    return {
        'events': len(frame), 'zero_duration_markers': int(zero.sum()),
        'reconstructed_idle_hours': inferred_steps*step_minutes/60,
        'evaluation_days': float((b-a)*step_minutes/1440),
        'evaluation_distance_km': float((frame.distance.to_numpy()[moving]*fraction[moving]).sum()),
        'evaluation_driving_kwh': float((-energy[moving]*fraction[moving]).sum()),
        'evaluation_home_hours': float(overlap[frame.location.eq('home').to_numpy()].sum()*step_minutes/60),
        'full_history_balance_error_kwh': abs(balance),
        'max_event_soc_energy_error_kwh': float(np.max(np.abs(delta-energy))),
        'min_soc': float(soc.min()), 'max_soc': float(soc.max()),
        'boundary_policy': 'Strecken und Fahrenergie an der Auswertegrenze werden zeitanteilig aufgeteilt. Die Batteriebilanz wird über die vollständige Ereignisfolge geprüft.',
        'idle_policy': 'Nur der stationäre Modellzustand nach städtischer Schnellladung wird mit konstantem Ladezustand rekonstruiert. Ob das Fahrzeug angeschlossen war, bleibt unbekannt.',
    }
