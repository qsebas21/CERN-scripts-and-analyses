"""PDG particle IDs for the signal decay, and the set we track for detection.

Charge conjugation is handled in ``decay.py`` with a ``sign`` multiplier, so
only the positive (particle) IDs live here.
"""

LCSTAR = 4214  # Λc(2625)*
LC = 4122      # Λc
PROTON = 2212
KAON = 321
PION = 211

# Particles whose hits we count when checking detector acceptance. Compared
# against ``abs(pid)`` so both charges match.
SIGNAL_PIDS = frozenset({PION, KAON, PROTON, LC, LCSTAR})
