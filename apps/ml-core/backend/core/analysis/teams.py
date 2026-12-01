"""Canonical team names shared by the video pipeline and the aggregators."""
from typing import Optional

# Jersey label 0 is team1. Legacy cluster names (team_0) map the same way so
# possession is not entirely booked to team 2.
TEAM1_ALIASES = {"team1", "home", "team_0", "0"}
TEAM2_ALIASES = {"team2", "away", "team_1", "1"}


def canonical_team(name) -> Optional[str]:
    """Return 'team1' or 'team2', or None when the label is unknown."""
    if name is None:
        return None
    key = str(name).strip().lower()
    if key in TEAM1_ALIASES:
        return "team1"
    if key in TEAM2_ALIASES:
        return "team2"
    return None


def team_name_from_label(label) -> Optional[str]:
    """Map a jersey cluster id (0/1) onto team1/team2."""
    if label is None:
        return None
    try:
        value = int(label)
    except (TypeError, ValueError):
        return canonical_team(label)
    if value == 0:
        return "team1"
    if value == 1:
        return "team2"
    return None
