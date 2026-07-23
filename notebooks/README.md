# Exploratory notebooks (archived, not maintained)

These are the original lab-notebook-style scripts from the first version of this
analysis: ad hoc, run line-by-line in IPython against the Gaudi stack, and in
places intentionally incomplete. They are kept for history and are **not** part
of the maintained, tested code in `lcstar_analysis/`. Expect broken fragments,
undefined names, and (in `example.py`) leftover Python-2 syntax.

`script_v3.py` was the previous "current best" pipeline. It has been superseded
by `lcstar_analysis/run_acceptance.py` (which fixes two silent bugs it contained:
a dict keyed by store-index but read by PID, and a `set` indexed positionally).
It is archived here for reference only.

The working, tested pipeline is `lcstar_analysis/run_acceptance.py`.
