"""Pair complete source weeks by weekday and local clock time."""
import numpy as np
import pandas as pd


class IncompleteWeekError(ValueError):
    """A boundary or clock change prevents a complete 672-step week."""


def paired_week(grid_time, vehicle_time, grid_start, vehicle_start):
    """Match each complete Monday-to-Monday week by weekday and local time. Grid timestamps are time-zone-aware and synthetic vehicle profiles use local clock labels. Exclude daylight-saving transition weeks to preserve driving events and charging energy. Treat each weekly block independently."""
    grid, vehicle = pd.DatetimeIndex(grid_time).as_unit('ns'), pd.DatetimeIndex(vehicle_time).as_unit('ns')
    if grid.tz is None or vehicle.tz is not None:
        raise ValueError('Expected time-zone-aware grid timestamps and naive synthetic timestamps')
    for index in (grid, vehicle):
        if index.hasnans or not index.is_unique or not index.is_monotonic_increasing:
            raise ValueError('Invalid or ambiguous source calendar')
        if not (np.diff(index.asi8) == pd.Timedelta(minutes=15).value).all():
            raise ValueError('Expected continuous quarter-hour steps in elapsed and source time')
    starts = [pd.Timestamp(grid_start), pd.Timestamp(vehicle_start)]
    if starts[0].tz is None:
        starts[0] = starts[0].tz_localize(grid.tz)
    if str(starts[0].tz) != str(grid.tz) or starts[1].tz is not None:
        raise ValueError('Time zone differs at the start')
    for start in starts:
        if start.weekday() != 0 or start != start.normalize():
            raise ValueError('Blocks must begin on Monday at local midnight')
    positions = []
    for index, start in zip((grid, vehicle), starts):
        # DateOffset preserves local midnight across daylight-saving transitions.
        end = start + pd.DateOffset(days=7)
        selected = np.flatnonzero((index >= start) & (index < end))
        if len(selected) != 672 or index[selected[0]] != start:
            raise IncompleteWeekError('Incomplete block or daylight-saving transition week')
        positions.append(selected)
    g, v = grid[positions[0]], vehicle[positions[1]]
    if not (np.array_equal(g.weekday, v.weekday) and np.array_equal(g.hour, v.hour)
            and np.array_equal(g.minute, v.minute)):
        raise ValueError('Mapping by clock time or weekday failed')
    return pd.DataFrame({'grid_step': positions[0], 'vehicle_step': positions[1],
                         'grid_time': g, 'vehicle_clock_label': v})
