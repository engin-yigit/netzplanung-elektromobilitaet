"""Consistent German display labels for the two simulated fleets."""

FLEET_NAMES = {1042: "Flotte A", 2042: "Flotte B"}


def fleet_name(seed: int) -> str:
    return FLEET_NAMES[seed]


def fleet_variant(seed: int, threshold: float, separator: str = " · ") -> str:
    return f"{fleet_name(seed)}{separator}Ladeschwelle {threshold * 100:.0f} %"
