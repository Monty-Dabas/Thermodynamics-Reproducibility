# Adaptive recognition of signed Raman area: minimum conditional follow-up

30 December 2026. This applies [adaptive recognition completion](https://github.com/Monty-Dabas/Recognition-Kernel-Framework/pull/25)
to the frozen T02 Raman fit archive, preserving the existing
[retained response audit](RETAINED_RESPONSE_AUDIT.md). No new measurement,
physical law, reversible loop, entropy production or confidence interval.

Let A be the exact signed trapezoidal area center, with independent
deterministic contribution radii r_i = k w_i (s_ci+s_hi). Its interval is
[A-R,A+R], R=sum r_i. A strict sign is recognized iff |A|>R.
For **conditional acquisition design only**, suppose a paired difference at
temperature i were remeasured exactly and its value equaled the archived
center. Then its contribution radius becomes zero without moving A.
A bank S suffices iff sum_(i outside S) r_i < |A|. For any fixed cardinality
m, the m largest radii maximize removed radius by exchange: replacing a
selected smaller term by a larger unselected one cannot decrease the removal.
The first successful prefix of descending radii is therefore the minimum
cardinality equal-cost bank, including the strict boundary. If A=0 no bank
can succeed under this center-preserving idealization.

This is ordinary exact interval design in recognition language. A real follow-up
may change the center, have residual error, or correlate errors. Recompute the
interval from the actual calibrated reading and retain the prior evidence.
The plan is not a certificate of future sign or permission to perform the
experiment; there is no acquisition or release modification.

The exact source SHA-256 is checked and original area intervals reproduced.
At k=5, two of four archived loops already recognize area sign. For spot 2 G,
ideal exact paired replacements at 450, 500 K would suffice; for spot 2 2D,
450, 500, 400, 350 K would suffice (ascending order is not an experiment
instruction). At k=1, only spot 2 2D requires follow-up, with three temperatures.
These counts are conditional on exact center-preserving replacements and
equal costs; they do not assert real measurement savings. The exhaustive
conventional subset baseline ties all eight archive cases. 567 finite integer
controls (7 centers × 3^4 radius banks) compare against exhaustive subsets;
zero-center and equality controls preserve abstention. The same 300 K return
gap may be a separate target and must not be inferred from area alone.

    python -B scripts/replay_adaptive_raman.py --self-test
    python -OB scripts/replay_adaptive_raman.py --self-test
    python -B scripts/replay_adaptive_raman.py

[Exact certificate](ADAPTIVE_RAMAN_AREA.json).
