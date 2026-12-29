# Retained signed response — bounded re-analysis of T01D and T02

29 December 2026. Transfers the new [signed seam history](https://github.com/Parveen117/Publications/blob/b881b5ceb8f60432a738e2e8864646cb80a89cb9/papers/signed-seam-history/THEOREM.md) distinction (orientation versus reduced history) and [entropy-gate robust corner rule](https://github.com/Parveen117/Publications/blob/b881b5ceb8f60432a738e2e8864646cb80a89cb9/papers/entropy-gates/THEOREM.md) to the existing frozen empirical fit outputs. It does not equate a scalar Raman area with EMK curvature or replace the original predeclared campaigns.

## Written exact bounds

T01D: For b=(B12,B13,B14,B23,B24,B34), P(b)=b1*b6-b2*b5+b3*b4. On the Cartesian product b_i ± k s_i of the archived pair estimates and their standard errors, P is affine in each coordinate separately. Repeated interpolation writes every value as a convex combination of the 64 vertex values; hence both extrema are attained by vertices. Continuity on the connected box implies zero is possible iff min <= 0 <= max. This is exact for the hypothetical box, not a statistical joint confidence region. It does not require a covariance matrix or stochastic independence and does not supersede the delta-method and bootstrap results.

T02: On the matched thermal grid, let d_i=cooling_i-heating_i (signed) and w_i the positive trapezoidal weights. The signed area A=sum w_i*d_i; the folded grid area F=sum w_i*|d_i| (not the integral of the absolute value of a linearly interpolated sign crossing). If each fit lies in its declared k-error-width box, then d_i lies in [d_i-k(s_ci+s_hi),d_i+k(s_ci+s_hi)]. Every extremum of the sum is attained by selecting the endpoint of each disjoint fit interval; the same holds for the folded grid area using the exact |d_i| interval. Swapping the branch labels negates A and leaves F unchanged. The return gap d_0 is separate: one can have zero signed area with nonclosure or nonzero signed area with closure. Both are demonstrated by exact negative controls. Neither numerical area nor endpoint nonclosure establishes a reversible transport law, a closed physical loop, entropy production, or a smooth curvature tensor. A measured return gap excludes closure only in the supplied observable and assumed error boxes, subject to the existing sample-selection and calibration limitations.

## Derived archived-fit audit

The original certificates and raw-data provenance are unchanged. The new replay uses decimal text as exact rationals, selected by the frozen loop filenames at 300 K, and uses the full precision stored fit centers and standard errors. T01D zero remains compatible at both k=1 and k=5; the latter box spans approximately [-9.308e-5, 8.716e-5]. This is consistent with the previous NOT_FALSIFIED result, not independent evidence.

| Spot | Band | Signed area range at k=5 (cm^-1 K) | Return gap range at k=5 (cm^-1) |
|---|---|---:|---:|
| 1 | G | 434.357 to 1053.739 | 4.286 to 5.621 |
| 1 | 2D | 193.495 to 982.944 | 2.482 to 4.308 |
| 2 | G | -224.773 to 616.398 | 2.157 to 3.498 |
| 2 | 2D | -583.076 to 661.609 | 4.796 to 6.665 |

All four return gaps exclude zero at both declared widths. Signed area excludes zero for 3/4 at k=1 and 2/4 at k=5, unlike a folded area which discards orientation. This is a retrospective sensitivity audit, not a new measurement or a simultaneous five-sigma statement. The paper's first-cycle hysteresis result and the prospective cycle-2 rule remain intact. A follow-up experiment should retain signed branch records, independently calibrate errors, test closure of the full observed state and apply the already predeclared repeat-cycle rule before claiming reversible curvature.

```sh
python -B scripts/run_retained_response_audit.py
python -B -m unittest discover -s tests -p test_retained_response_audit.py
```
[Exact rational replay](RETAINED_RESPONSE_AUDIT.json), including extrema witnesses and byte hashes of both source certificates.
