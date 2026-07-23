"""Detector-acceptance analysis: how many complete Λc* → (Λc → pKπ) π π decays
are reconstructible in VELO, UT, and the Magnet Stations, and the gain from
adding MS coverage.

The Gaudi import lives inside ``run`` so the pure result/formatting helpers
below stay importable and testable without the LHCb stack.
"""

import argparse
from dataclasses import dataclass

from lcstar_analysis.decay import (
    find_signal_decay,
    is_reconstructible,
    particle_indices_with_hits,
)


@dataclass
class AcceptanceResult:
    vp: int
    ut: int
    ms: int

    @property
    def gain(self):
        """MS gain ``1 + ms/(vp+ut)``, or ``None`` when there is no VP+UT base."""
        base = self.vp + self.ut
        if base == 0:
            return None
        return 1 + self.ms / base


def format_summary(result):
    lines = [
        f"There are {result.vp} decays in VP.",
        f"There are {result.ut} decays in UT.",
        f"There are {result.ms} decays in MS.",
    ]
    if result.gain is None:
        lines.append("No decays in VP + UT.")
    else:
        lines.append(f"The total gain is {result.gain}.")
    return "\n".join(lines)


def run(input_file, n_events):
    """Process ``n_events`` from ``input_file`` and tally reconstructible decays."""
    from lcstar_analysis.gaudi_setup import configure_gaudi

    app_mgr, evt = configure_gaudi(input_file)
    vp = ut = ms = 0

    for _ in range(n_events):
        app_mgr.run(1)
        parts = evt["/Event/MC/Particles"]
        if not parts:
            break
        decay = find_signal_decay(parts)
        if decay is None:
            continue

        vp_hits = particle_indices_with_hits(evt["/Event/MC/VP/Hits"])
        ut_hits = particle_indices_with_hits(evt["/Event/MC/UT/Hits"])
        ms_hits = particle_indices_with_hits(evt["/Event/MC/MS/Hits"])

        vp += int(is_reconstructible(decay, vp_hits, strict_lc=True))
        ut += int(is_reconstructible(decay, ut_hits, strict_lc=True))
        ms += int(is_reconstructible(decay, ms_hits, strict_lc=False))

    return AcceptanceResult(vp, ut, ms)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_file", help="PFN path to the .sim file")
    parser.add_argument("-n", "--n-events", type=int, default=1000)
    parser.add_argument("-o", "--output", default="output.txt")
    args = parser.parse_args()

    summary = format_summary(run(args.input_file, args.n_events))
    with open(args.output, "w", encoding="utf-8") as handle:
        handle.write(summary + "\n")
    print(summary)


if __name__ == "__main__":
    main()
