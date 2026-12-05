"""Keep existing EV locations when increasing fleet size using nested bus selections."""
import numpy as np


def select_buses(candidate_buses, count, seed):
    buses = sorted(candidate_buses)
    if len(buses) != len(set(buses)):
        raise ValueError('Connection buses must be unique')
    if not isinstance(count, int) or not 0 <= count <= len(buses):
        raise ValueError('Count must be an integer within the available connections')
    return np.random.default_rng(seed).permutation(buses)[:count].tolist()
