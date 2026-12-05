"""Model state-dependent home charging with fixed external offers and tracked shortfalls."""
import numpy as np
from numba import njit
from emob_netz.operating_cases import OPERATING_CASES, SIMBEV_CONFIG, STUDY_CONFIG

_DEFAULT_TARGET = OPERATING_CASES["fleets"]["start_thresholds"][0]
_STEP_HOURS = SIMBEV_CONFIG["step_minutes"] / 60

@njit(cache=True)
def step(energy, active, drive, home, external, cap, target, threshold, limits,
         eta=STUDY_CONFIG["charging_efficiency"], dt=_STEP_HOURS):
    """Use current information only. A charging request remains active while power is limited."""
    ext=np.minimum(external,np.maximum(0.,cap-energy+drive)/eta)
    available=energy+eta*ext
    unmet=np.maximum(0.,drive-available)
    end=np.maximum(0.,available-drive)
    on=home & (active | (end<cap*threshold-1e-8))
    power=np.where(on,np.minimum(limits,np.maximum(0.,cap*target-end)/(eta*dt)),0.)
    end+=power*eta*dt
    on=on & (end<cap*target-1e-8)
    return end,on,power,unmet,external-ext

@njit(cache=True)
def history(drive, home, external, cap=float(STUDY_CONFIG["capacity_kwh"]),
            target=_DEFAULT_TARGET, threshold=_DEFAULT_TARGET,
            initial=STUDY_CONFIG["initial_soc"], limits=None,
            home_station_kw=float(STUDY_CONFIG["home_station_kw"])):
    n,T=drive.shape
    e=np.full(n,cap*initial);active=np.zeros(n,dtype=np.bool_)
    energies=np.empty((n,T+1));energies[:,0]=e
    power=np.zeros((n,T));unmet=np.zeros((n,T))
    home_limits = np.full(n, home_station_kw) if limits is None else limits
    if home_limits.shape != (n,) or not np.isfinite(home_limits).all() or (home_limits < 0.).any():
        raise ValueError("Expected one finite nonnegative power limit per vehicle")
    for t in range(T):
        e,active,p,u,r=step(e,active,drive[:,t],home[:,t],external[:,t],cap,target,threshold,home_limits)
        energies[:,t+1]=e;power[:,t]=p;unmet[:,t]=u
    return energies,power,unmet
