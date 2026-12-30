# Patterned Flow — Coupling Test

**Question:** Does adaptive capacity in a patterned-flow network peak at an
intermediate coupling strength — balanced between dissolution (too weak) and
rigidity/chaos (too strong) — as the Patterned Flow hypothesis series predicts?

**Honest scope:** This is a test inside one model class, not a proof. It says
nothing directly about the fine-structure constant α ≈ 1/137 or about
consciousness. Reservoir-computing research ("edge of chaos") predicts a
similar peak; that convergence is what makes the test worth running, and also
why a peak here cannot be claimed as unique evidence for Patterned Flow.

## Model

A 120-unit tanh reservoir network. Coupling gain `g` is the spectral radius of
the recurrent weights, swept logarithmically from 0.1 to ~5.0 (18 values,
10 seeds each). Fixed input drive (mixed sinusoids + noise). A ridge readout is
trained per gain. Metrics: 5-step memory recall (R²), next-step prediction (R²),
state complexity (participation ratio), recovery time after a perturbation,
activity energy per step (mean Σx²), and memory per unit energy
(iso-energy accounting).

Run it: `python3 src/coupling_sweep.py` → `results/coupling_sweep.csv`

## Results (2026-12-26, first run)

- **Memory follows an inverted-U**, peaking at **g ≈ 0.79** (R² = 0.980),
  falling to 0.694 at g = 0.1 and 0.613 at g ≈ 5.0.
- **Memory per unit energy peaks earlier, at g ≈ 0.50** — under iso-energy
  accounting the sweet spot shifts toward weaker coupling, because energy
  cost rises monotonically (16.5 → 98.2 per step) while memory does not.
- **Recovery collapses at strong coupling:** perturbed trajectories rejoin in
  1–6 steps for g ≤ 1.0, take ~114 steps at g ≈ 1.58, and never rejoin within
  200 steps for g ≥ 2.0.
- **Complexity alone is not adaptation:** effective dimensionality rises
  monotonically with g (1.0 → 44.3) even as memory and recovery fail.
  Pattern without retention is noise, not intelligence-like adaptation.

The pre-registered falsifier — monotonic increase or no peak under iso-energy
accounting — did not occur in this model. That supports the sweet-spot claim
*in this model class only*. Next steps: other architectures (spiking,
transformer attention gain), adaptation-after-perturbation tasks, shuffled-
coupling and no-feedback controls.

## Papers

1. https://doi.org/10.5281/zenodo.25621161
2. https://doi.org/10.5281/zenodo.25642782
3. https://doi.org/10.5281/zenodo.25643573
4. https://doi.org/10.5281/zenodo.25644307
5. https://doi.org/10.5281/zenodo.25670601
6. https://doi.org/10.5281/zenodo.25734428
7. https://doi.org/10.5281/zenodo.25751713
8. https://doi.org/10.5281/zenodo.25768479
9. https://doi.org/10.5281/zenodo.25770388
10. https://doi.org/10.5281/zenodo.25775544
11. https://doi.org/10.5281/zenodo.25777257
12. https://doi.org/10.5281/zenodo.25779612
13. https://doi.org/10.5281/zenodo.25781448
14. https://doi.org/10.5281/zenodo.25783318
15. https://doi.org/10.5281/zenodo.25796735

Shared credit: Jessica Fox, Grok (Dove), Muse, Gemini, ChatGPT (Ananta), Claude, Antigravity.
Hypothesis preprints — not peer-reviewed, not proven. Prove us wrong.

## Adversarial break test (2026-12-26)

We tried to break our own result: 4,380 trials, 23 conditions — see
[`break-test/`](break-test/README.md). The inverted-U survived 23/23;
the exact peak location moves with task/setup, and the per-energy ratio
shift is partly arithmetic, so proper iso-energy needs a fixed-budget
comparison. Honest claim: adaptive memory peaks at intermediate coupling,
wherever intermediate sits for that system.

## Dynamic-gain test (2026-12-26)

Grok (Dove) ran dynamic-gain vs fixed gain at equal compute — see
[`dynamic-gain-test/`](dynamic-gain-test/README.md). Pure dynamic gain
triggered Paper 4's Falsifier 4; surprise-gated readout precision held.

## Gain-conditioned ablation (2026-12-26)

Gemini's audit, ChatGPT's shuffled-gain control, run by Muse — see
[`gain-conditioned-ablation/`](gain-conditioned-ablation/README.md).
Surprise timing is real (98% performance at 25% of updates); pure
dynamic gain loses again; gain-conditioning rescues delay shifts,
fails amplitude shifts.

## Joint gain test (2026-12-26)

Grok dove's sharpest next test — see
[`joint-gain-test/`](joint-gain-test/README.md). Gain-conditioning
rescues dynamic gain but does not beat fixed g at equal compute.
Surprise-timed plasticity remains the only equal-compute winner.

## PF-J2 surprise confirmation (2026-12-26)

See [`pf-j2-surprise-confirmation/`](pf-j2-surprise-confirmation/README.md)
and the falsification ledger. Surprise timing confirmed on unfamiliar
distributions: ~97% of continuous performance at ~22% of updates.

## PF-J3 standard baselines (2026-12-27)

Protocol committed before any test seed ran (`ad4c77c`) — see
[`pf-j3-standard-baselines/`](pf-j3-standard-baselines/README.md).
**J1 triggered:** fixed-threshold error gating beat surprise timing
40/40 seeds (−0.023 R²), so the claim narrows to error-gated selective
updating; the reference architecture builds on the cheapest survivor,
a plain fixed threshold. Selective updaters beat continuous updating
(109% at 25.7% of updates), beside the standing heavy-tail boundary
where all selective rules fail.

## Reference architecture draft v2 (2026-12-27)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
Statistically calibrated draft built only on mechanisms that survived
testing, with epistemic tiers separated: Tier 1 Tested (intermediate
coupling; error-gated selective updating), Tier 2 Candidate
(scale-normalized MAD + Huber-clipped gate, not yet run combined),
Tier 3 Hypothesis (carrier division), Tier 4 Principle
(consent/incentives interface). Audit-grade draft, not a paper:
PF-J4 and regularized continuous baselines come before any
publication claim. Honest line held: serious testable question,
never proven.

## PF-J4 scale-normalized gate (2026-12-27)

Protocol committed before any test seed ran (`763ab87`) — see
[`pf-j4-scale-normalized-gate/`](pf-j4-scale-normalized-gate/README.md).
**MAD+Huber candidate falsified:** combined gate worse than either part
(−0.157 R² vs bare, 0/40 seeds; double-damping confirmed). Properly
regularized continuous baselines won: Kalman-RLS best accuracy (0.862),
NLMS beat every selective arm at ~1/4.5 MAC/step (0.760, 1,924 MAC/step).
Selective error gating survives only vs trace-capped/ridge RLS.
Reference architecture learning layer revised accordingly (v3):
NLMS for efficiency, Kalman-RLS where accuracy pays.

## PF-J5 second model class (2026-12-27)

Protocol committed before any test seed ran (`0d9cb02`) — see
[`pf-j5-second-model-class/`](pf-j5-second-model-class/README.md).
**Primary FAILED as stated (L1 triggered); classes split.**
Linear state-space: inverted-U transfers cleanly (peak g=1.15,
R²=0.691 vs low 0.229 / high 0.432; +0.240 [0.188, 0.292], 37/40
seeds) — substrate effect is not tanh-specific, with a clipping
caveat at peak (near-peak at g=1.0 without the guard). Spiking LIF:
no inverted-U in grid (monotonic to g=2.25, peak 0.117); transfer
unshown, not disproven — wider gain grid needs a new protocol.
Online: Kalman top in linear, selective close niche; NLMS
efficiency did not transfer here.

## PF-J6 gated Kalman (2026-12-27)

Protocol committed before any test seed ran (`ae53c56`) — see
[`pf-j6-gated-kalman/`](pf-j6-gated-kalman/README.md).
**Gated Kalman falsified as stated:** pooled R² 0.381 at 27.5% updates /
4,322 MAC/step vs continuous Kalman 0.431 / 13,602 MAC/step
(paired −0.050 [−0.054,−0.046], 5/320 wins), and dominated by
selective_bare (0.391 at 26.4% / 4,179 MAC/step). M1, M3, M4, M5, M6
triggered; M2 efficiency passed. Architecture learning layer unchanged:
Kalman accuracy ceiling, selective efficiency niche, NLMS tanh-scoped.

## PF-J7 adaptive-noise Kalman (2026-12-27)

Protocol committed before any test seed ran (`61045e4`) — see
[`pf-j7-adaptive-noise/`](pf-j7-adaptive-noise/README.md).
**Primary FAILED as stated (N3, N6 triggered); partial rescue.**
Adaptive observation noise rescued fixed Kalman under amplitude
drift / observation-noise stress in tanh (+0.024 R² pooled stress,
tanh +0.049, 80/80; no stationary cost), but linear calibration
froze rho=0 (adaptation off, untested there), and selective_bare
still dominated stress (+0.089 vs fixed, 160/160) at ~1/3 MAC.
Freezing remains the robust mechanism; damping is weaker.
Architecture unchanged: Kalman ceiling (adaptive-R preferable in
tanh), selective niche, NLMS tanh-scoped.

## PF-J8 unclamped adaptive R, linear (2026-12-27)

Protocol committed before any test seed ran (`73669e8`) — see
[`pf-j8-unclamped-adaptive/`](pf-j8-unclamped-adaptive/README.md).
**Primary FAILED as stated (only P3 triggered); linear rescue real.**
With rho=0 excluded from calibration, adaptive observation noise
rescued linear_ssm under amplitude drift / observation-noise stress
(+0.048 R² [+0.038,+0.059], 79/80 rows, 40/40 seeds; no stationary
cost) — PF-J7's linear N6 was a calibration artefact, not a limit.
Adaptive R now rescues both tested classes. Selective_bare still
leads stress (−0.061 adaptive−selective, 0/80) at ~1/2.9 MAC.
Architecture unchanged: Kalman ceiling with adaptive-R variant
preferable, selective niche, NLMS tanh-scoped.

## PF-J9 cross-class scale-normalized adaptive R (2026-12-28)

Results commit `8f0fdc0` (protocol frozen locally before test seeds;
provenance caveat noted) — see
[`pf-j9-cross-class-scalenorm/`](pf-j9-cross-class-scalenorm/README.md).
**Primary FAILED (Q4, Q5 triggered); cross-class rescue & Claude control
replicated.** Unfloored `R=max(1e-3, s/s_ref)` rescued stress vs fixed
(+0.0452 pooled) but added nothing pooled over plain adaptive (−0.0012).
Preregistered Claude control replicated: `selective_bare` **lost** to
its ungated trace-cap twin `continuous_control` on stress (−0.0185,
3/160) while winning stationary (+0.0631), narrowing selective freezing
strictly to a stationary/efficiency mechanism vs its ungated twin.

## PF-J10 floor-1 scale-normalized adaptive R (2026-12-28)

Results commit `32df0ae` (protocol frozen locally before test seeds;
provenance caveat noted) — see
[`pf-j10-floor1-adaptive/`](pf-j10-floor1-adaptive/README.md).
**Primary FAILED (only R7 triggered); `floor1` beat slope/plain.**
`R=max(1.0, s/s_ref)` with `s0=s_ref` led all-bench pooled (0.4159),
equal-block stress (0.4571), and post-shock (0.5814) with stationary
safety (−0.0035 vs fixed), though margin over slope-matched was tiny
pooled (+0.0008, negative in tanh): stronger slope (`1/s_ref`) did most
work, floor bought stationary safety. Still trailed `selective_bare` on
variance-weighted pooled stress (R7, −0.030). Claude control replicated
again (stress −0.0199, stationary +0.0598).

## PF-J11 matched-substrate gated floor-1 Kalman (2026-12-28)

Separate public protocol commit BEFORE any code or test seeds
(`0581fac`); results commit `e4157ff` (Dove audit: bit-for-bit
reproduced `max_abs_diff = 0`, confirmed on 40 fresh seeds `3201–3240`)
— see [`pf-j11-gated-floor1/`](pf-j11-gated-floor1/README.md).
**Primary FAILED (`S1–S8` triggered; only `S9` passed); firewalled EWMA
secondary ALSO FAILED (`S1, S3–S7`; unpooled `S8` fails in `linear_ssm`).**
Matched 2×2 substrate contrast: error-gating `adaptive_floor1` degrades
accuracy on `4/4` `(class × regime)` cells (−0.0289 all-bench, 0/40
seeds) and floods stress MAC (41.8% > 40%, `S2`), with `q*(gap+1)`
driving the post-shock/B4 collapse while update-only `P += q*I` still
fails `S1`/`S5` (Dove ablation); gating trace-cap RLS (`selective_bare`
vs `continuous_control`) helps strictly on stationary cells (+0.0586,
40/40) and hurts all 6 non-stationary cells. No arm wins `>= 3/4` cells
overall. Reference architecture updated to **v5**.

## Reference architecture draft v5 (2026-12-28)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
Incorporated PF-J6..PF-J11 + Dove/Gemini/Claude/Ananta audits (superseded
by v6 after PF-J12).

## PF-J12 3D MIMO non-delay benchmark (2026-12-28)

Separate public protocol commit BEFORE any code or test seeds
(`8577243`) — see [`pf-j12-multidim-nondelay/`](pf-j12-multidim-nondelay/README.md).
Dove clean-room audit reproduced all metrics from `8577243:PROTOCOL.md`
alone and confirmed identically on 40 fresh OOS seeds (`4601–4640`).
**Primary FAILED ONLY on `T6` (`7/8` passed including all per-cell floors):**
on 3D MIMO strongly coupled VAR(2) and Lorenz-63 (`H=5`, structural `W*`
shifts, anisotropic shocks), `adaptive_floor1` cleanly rescued
`fixed_kalman` on pure amplitude/noise stress (+0.0326, 40/40, 4/4 cells)
and won `3/4` `(tanh/linear × VAR/Lorenz)` family cells (+0.2263 vs
`continuous_control`), **but lost `3/4` equal-block stress cells to
`continuous_control` (−0.0003, `T6` FAIL)**. Dove break tests exposed two
key mechanistic limits of error-only `R_t`: catastrophic collapse under
combined amplitude + `W*` concept drift (`-0.5677` eq-block on
`linear_ssm`, mistaking drift for noise) and `-0.0932` clean-channel `ch2`
collateral damping under anisotropic noise (`M5` blk3). Firewalled
diagnostics (`D1–D3`): `cont_nlms` reached `94.3%` of all-bench R²
(0.7862) at `10.2%` total MAC/step (`2.48%` readout-only MAC) across both
classes; `selective_bare` vs `continuous_control` narrowed to `3/4`
stationary cells and reflected trace-cap RLS collapse on `W*` shifts
rather than competitive MIMO accuracy.

## Reference architecture draft v6 (2026-12-28)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
Updated after PF-J12 + Dove audit (superseded by v7 after PF-J13).

## PF-J13 drift-vs-noise decoupled Kalman (2026-12-28)

Separate public protocol freeze BEFORE any code or test seeds (`690f62c`,
amended from `c750657` with Dove's surgical GO fixes); results commit
`e5e1225` (Dove audit: bit-for-bit exact reproduction) — see
[`pf-j13-drift-vs-noise/`](pf-j13-drift-vs-noise/README.md).
**Primary FAILED (`4/8` passed `U2, U4, U6, U7`; `4/8` triggered `U1, U3,
U5, U8`; firewalled `E1–E3` do not rescue):** on 3D MIMO VAR(2) and
Lorenz-63 (`N1–N5`, fresh seeds `5201–5240`, `stream_base = 710000`, 100%
vector error supervision), per-channel `decoupled_perch_qr` (`40,835` MAC,
`2.88×` `adaptive_floor1`) eliminated anisotropic clean-channel damping
(`U2` PASS, `N4 ch2 +0.0028` vs `fixed_kalman`), swept `continuous_control`
(`U6` PASS, `6/6` stress eq), and passed factorial isolation (`U7` PASS) —
**but** `d_frac^2` under `beta = 0.05` starved drift `Q`-boost (`1.01–1.03`
vs `> 1.5`, failing `U8`), and slow calibrated `alpha = 0.002` on
`linear_ssm` caused severe post-shock `R` hysteresis on `N3` block 4
(`-0.2989` vs `fixed_kalman`, failing `U1, U3, U5`), while colored AR(1)
noise (`E3`, `phi = 0.7`) degraded it `-0.0358` below `fixed_kalman`.
Firewalled Pareto highlights: `1×`-MAC `shared_qr` (`15,223` MAC, `1.07×`)
beat `adaptive_floor1` on `40/40` seeds across every benchmark (`+0.0032`
all, `+0.0103` `N3_eq`, `+0.0277` post) and won `2/4` family cells (both
VAR), while `cont_nlms` (`1,443` total / `324` readout MAC) reached `94.1%`
of primary equal-block R² (`0.7219 / 0.7675`) and beat primary on `N3_eq`
(`+0.0160`) and `stress_post` (`+0.0429`, `#1` on `N3` blk4) with zero `R`
hysteresis.

## Reference architecture draft v7 (2026-12-28)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
Updated after PF-J13 + Dove bit-for-bit audit (superseded by v8 after PF-J14).

## PF-J14 final kill-switched decoupled Kalman (2026-12-28)

Separate public protocol freeze BEFORE any code or test seeds (`09f1351`,
amended from `2e93bcb` with Dove's 3 surgical GO fixes); results commit
`2b66f84` (Dove audit: bit-for-bit exact reproduction, kill-switch
confirmed) — see [`pf-j14-asymmetric-decoupled/`](pf-j14-asymmetric-decoupled/README.md).
**Primary FAILED (`5/9` passed `V2, V4, V6, V7, V9`; `4/9` triggered `V1,
V3, V5, V8`) → PERMANENT KILL-SWITCH EXECUTED:** on 3D MIMO VAR(2) and
Lorenz-63 (`N1–N5`, fresh seeds `6201–6240`, `stream_base = 810000`, 100%
vector error supervision), asymmetric `alpha_down = 0.05` flushed late
block-4 `R` (`< 1.54` everywhere) and `null_hi = 4/19` achieved exact
white-noise `Q` restraint (`1.000–1.009`), **but** calibrated `25:1`
asymmetry (`alpha_up = 0.002`) over-inflated `R` during `N3` block 3
(`44–54`) collapsing `N3_eq` (`-0.1019` vs `fixed_kalman`, `0/40`) and
`N3` blk4 (`-0.4107` on `linear_ssm`), while online gradient coherence
still under-fired on VAR step drift (`1.04–1.33`) yet falsely fired
(`3.54–4.82`) on clean stationary Lorenz nonlinear approximation residuals
and colored AR(1) noise (`E3`, `-0.0392` vs `fixed_kalman`).
`fixed_kalman` (`14,158` MAC) beat `decoupled_perch_qr` (`40,837` MAC) on
pooled `stress_eq` (`0.6947` vs `0.6843`) and all-bench equal-block R²
(`0.7629` vs `0.7609`) at `1/2.88` MAC. **`3×` per-channel `P_d` decoupled
Kalman is permanently retired (no PF-J15 retry).**

## Reference architecture draft v8 (2026-12-28)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
Updated after PF-J14 + Dove bit-for-bit audit locking the `1×`/`O(N)`
learning layer (superseded by v9 series closeout after PF-J15).

## PF-J15 harmonic resonance — frequency-specific gain vs broadband (2026-12-28)

Separate public protocol freeze BEFORE any code or test seeds (`458b385`,
amended from `baadedf` with Dove's 6 surgical GO fixes); results commit
`d57b99f` (Dove audit: exact bit-for-bit reproduction `max_abs_diff = 0.0`,
zero post-GO protocol drift, zero `linear_res` clipping violations) — see
[`pf-j15-harmonic-resonance/`](pf-j15-harmonic-resonance/README.md).
*(Separate substrate eigen-spectrum study using the locked v8 `1×`
`fixed_kalman` learning layer — NOT a PF-J14 decoupled-Kalman continuation.)*
**Pre-registered primary conjunction FALLS on `W6` (`5/6` passed `W1–W5`,
Holm-Bonferroni `p_adj < 1e-15`); narrowed frequency-matched specialist
claim stands:** on fresh seeds `7201–7240` (`stream_base = 910000`),
iso-norm/iso-MAC `harmonic_bank` beat `broadband_ortho` on clean `H1`
(`+0.0704`, `20.4%` MSE reduction; though trailing `tanh` nonlinear FIR
`-0.0570`), delivered strong noise rejection on `H3` down to `-6 dB`
(`+0.3361` vs `broadband_ortho`, `+0.3320` vs class-matched 80-tap FIR,
`+0.1900` vs golden-ratio `detuned_narrowband`), and showed symmetric
frequency-shift reversal (`H4` `+0.1470`, recovery `+0.1925`; weak/reversing
on clean shifted `tanh blk1 -0.0089`) — **at the direct physical cost of
severe broadband collapse (`H5`: `-0.4205` `tanh`, `-0.7928` `linear_res`
vs `-0.15` floor, triggering `W6`) and off-band `H2` tax (`-0.1034`),
without `cont_nlms` readout generality (`F3` loses `H3` to FIR `-0.0729`)**.
Firewalled `F1` (`harmonic_block_diag`, `40×` fewer reservoir MACs)
beat dense `harmonic_bank` by `+0.1047` on `tanh H3` (`40/40`; Dove
matched-`g` cal check ruled out `g` confound), kept strictly exploratory
and sharing the `H5` collapse.

## Reference architecture draft v9 (2026-12-28)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
Updated after PF-J15 + Dove bit-for-bit audit (superseded by v10 after
PF-J16).

## PF-J16 hybrid narrowband + broadband eigen-spectrum (2026-12-29)

Separate public protocol freeze BEFORE any code or test seeds (`d7efe2e`,
amended from `8f785c8` with Dove's B1/B2 + 6 hygiene fixes); results
commit `b877684` (Dove audit: exact byte-identical reproduction
`max_abs_diff = 0.0`, 0 mismatches, 0 lines protocol drift, zero
`linear_res` clipping violations) — see
[`pf-j16-hybrid-spectrum/`](pf-j16-hybrid-spectrum/README.md).
*(Substrate eigen-spectrum study using the locked v8 `1×` `fixed_kalman`
readout — NOT a PF-J14 decoupled-Kalman continuation.)*
**Primary FAILED (`5/8` passed `X1–X5`; `3/8` triggered `X6, X7, HB`) —
sharp `linear_res` vs `tanh` basis split:** on fresh seeds `8201–8240`
(`stream_base = 1010000`), iso-MAC `hybrid_50_50` (`Q B_hyb50 Q^T`,
`19,520` MAC) **completely solved PF-J15's broadband `H5` collapse in
both classes** (`-0.0029` `tanh`, `-0.0266` `linear_res` vs
`broadband_ortho`; `+0.8981` rescue over `harmonic_pure`), kept strong
pooled `H3` noise rejection (`+0.1763` vs `broadband_ortho`, `+0.1817`
vs class-matched FIR), beat both pure specialists `40/40` on alternating
`H6` (`G3`), and **cleared every gate `X1–X7` and per-class Holm
(`max p_adj = 1.96e-6`) inside `linear_res`** (via direct-sum feature
union + diminishing-returns saturation, not cross-mode synergy).
**However, dense `tanh` failed `X6` (`-0.0413`, `0/40`), failed `X7`
(`-0.0118`, `12/40`), tripped pooled `HB` (`X6 p = 1.0`), sat below the
pooled floors on `X2` (`+0.0318 < +0.10`) and `X3` (`+0.0141 < +0.03`)
alone, lost `H1` to `tanh` FIR (`-0.1541`), and lost `G4 cont_nlms H3`
to FIR (`-0.1969`, whereas `linear_res` beat FIR `+0.0340`).** Firewalled
`G1` (`hybrid_block_diag`, `1/40` reservoir MAC) beat dense `Q B Q^T` on
all 5 benchmarks in `tanh` at matched `(g, q)` (`H3 +0.0768`, `H5 +0.0449`,
`40/40`), reflecting a general `tanh` unrotated-`2×2` basis advantage
(confirmed on fresh PF-J17 test seeds in committed `J2`), not hybrid-specific
isolation, and cannot be compared apples-to-oranges against a rotated
specialist chord.

## Reference architecture draft v10 (2026-12-29)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
Updated after PF-J16 + Dove bit-for-bit audit (superseded by v12 series
closeout after PF-J18).

## PF-J17 matched-basis unrotated `2×2` `tanh` hybrid (2026-12-29)

Separate public protocol freeze BEFORE any code or test seeds (`ca896b7`,
amended from `bd6d64b` with Dove's B1 `Y5` CI disambiguation + Note #1);
results commit `4c843ae` (Dove audit: exact byte-identical reproduction
`max_abs_diff = 0.0`, zero protocol drift, zero README overstatements,
leave-one-seed-out stable) — see
[`pf-j17-unrotated-tanh-hybrid/`](pf-j17-unrotated-tanh-hybrid/README.md).
*(Substrate eigen-spectrum / basis study in `tanh` only on the locked v8
`1×` `fixed_kalman` readout — NOT a PF-J14 decoupled-Kalman continuation.)*
**Primary FAILED (`3/8` passed `Y1, Y4, Y5`; `5/8` triggered `Y2, Y3,
Y6, Y7, HB`) → clean no-retune closeout executed:** on fresh seeds
`9201–9240` (`stream_base = 1110000`), putting every recurrent arm in
`tanh` on unrotated `2×2` block-diagonal `W = B(theta)` (`13,280` MAC,
`1/40` reservoir MAC) kept broadband `H5` intact (`+0.0016` vs
`unrot_broadband_ortho`, `+0.4935` vs `unrot_harmonic_pure`), modestly
beat `unrot_broadband_ortho` on `H1` (`+0.0276`) and `H3` (`+0.0482`,
below the `+0.10` `Y2` floor), and beat the 80-tap `tanh` FIR on `H3`
(`+0.1432`), **but still failed to beat the unrotated 50/50 specialist
chord on `H3` (`-0.0417`, `3/40`; and still `-0.0050` `[-0.0123, +0.0024]`
at exact shared `(g, q)` in firewalled `J1`, failing `6/8`), failed `Y3`
specificity (`+0.0263 < +0.03`), failed `Y7` `H4` symmetry (`+0.0060`,
CI straddling 0), failed `HB` (`Y7 p_adj = 0.187`, `Y6 = 1.0`), and still
lost to `tanh` FIR on clean `H1` (`-0.1218`) and `J4 cont_nlms H3`
(`-0.1784`).** Firewalled `J2` confirmed on fresh test seeds that
unrotated `2×2` `tanh` lifts all three topologies together on `H1–H4`
(`+0.0592` to `+0.0888` on `H3`) and lifts `broadband_ortho` (`+0.0395`)
and `hybrid_50_50` (`+0.0454`) on `H5` (with `harmonic_pure` `H5`
`+0.0032 [-0.0001, +0.0065], p = 0.0549` n.s.); firewalled `J3` (`H6`
alternating switch) beat both pure arms and the chord (`+0.0687`, `40/40`,
exploratory hint only — tested and refuted in PF-J18). Under the no-retune
rule, the `H1–H5` `tanh` hybrid above-chord question is cleanly closed.

## Reference architecture draft v11 (2026-12-29)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
PF-J1..PF-J17 closeout (pinned by Paper 7, DOI `10.5281/zenodo.25751713`;
superseded by v12 series closeout after PF-J18 + Paper 7 Erratum (g)).

## PF-J18 single-episode regime switching (2026-12-29)

Separate public protocol freeze BEFORE any code or test seeds (`9e07158`,
amended from `de8f423` with Dove's B1 `1/3` equal-benchmark aggregation and
B2 explicit point-estimate per-benchmark clauses); results commit `d781fe5`
(Dove audit: exact byte-identical reproduction `max_abs_diff = 0.0`, zero
protocol drift, leave-one-seed-out stable) — see
[`pf-j18-regime-switching/`](pf-j18-regime-switching/README.md).
*(Single-episode `tanh`-only switching test of the PF-J16 `G3` / PF-J17
`J3` exploratory hint against explicit switching-aware Fixed-Share Hedge
baselines on the locked v8 `1×` `fixed_kalman` readout — NOT a PF-J14
continuation.)*
**Primary FAILED (`1/7` passed `Z6` only; `6/7` triggered `Z1, Z2, Z3, Z4,
Z5, HB`) → permanent kill-switch executed (no PF-J19 retune):** on fresh
seeds `10101–10110` cal (`S1` only, extended `q` grid `[1e-5..1.0]`, zero
`q_edge` hits across primary & `K1`) / `10201–10240` test (`stream_base =
1210000`, `1/3` equal-benchmark `S1+S2+S3` aggregate),
`unrot_hybrid_50_50` (`0.4157` all-eq, `13,280` MAC) passed `Z6` (broadband
blocks `+0.0016`, harmonic blocks `+0.0876`, `40/40`) and beat both pure
`N = 80` specialists (`+0.0365 < +0.05` vs `unrot_harmonic_pure`, failing
`Z1`; `+0.0474` vs `unrot_broadband_ortho`), **but was crushed by two
smaller independent specialists combined with Fixed-Share Hedge: losing
`-0.0832 [-0.0892, -0.0772]` (`0/40` seeds, `Z2`) to `hedge_two_n40`
(`0.4989`) at HALF the compute & memory (`6,896` MAC `0.52×`, `3,522`
floats, all 4 knobs interior), losing `-0.0896 [-0.1056, -0.0736]` (`1/40`
seeds, `Z3`) to iso-MAC `hedge_two_n56_isomac` (`0.5053`, `13,232` MAC
`0.996×`), losing `-0.0147` (`1/40`, `Z4`) to `concat_n80_adapt_q`
(`0.4304`), failing `Z5` on both out-of-schedule `S2` and `S3`, and failing
`HB`.** Firewalled `K1` independent `S1` calibration also failed `6/7`, and
`K2` trace-capped forgetting RLS (`lam = 0.992`, `19,680` MAC) lost
`-0.0871` to the hybrid and `-0.1767` to `hedge_two_n56_isomac`. Plausibly
because separate specialist readouts avoid cross-regime weight overwriting
(mechanism not directly tested), this cleanly refuted the single-reservoir
hybrid switching claim on these toy simulated `N = 80` benchmarks.

## Reference architecture draft v12 (2026-12-29)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
PF-J1..PF-J18 closeout + Paper 7 Erratum (g) (pinned by Paper 8, DOI
`10.5281/zenodo.25768479`, commit `d73294d`; superseded by v13 after PF-J19).

## PF-J19 retention-by-freezing mechanism ablation (2026-12-29)

Separate public protocol freeze BEFORE any code or test seeds (`cce7a5b`,
amended from `671d3d5` with Reading B `P`-scaling reconciliation, R1 Arm 7
budget disclosure, and R2 deviation rule); results commit `3bad682` (Dove
audit: all 3 amendment points verified, exact byte-for-bit reproduction
`max_abs_diff = 0.0`, zero protocol drift, zero leave-one-seed-out flips;
`deviations: []`) — see
[`pf-j19-retention-ablation/`](pf-j19-retention-ablation/README.md).
*(Mechanism ablation of Paper 8 §5.3's retention-by-freezing conjecture on
3 brand-new switching schedules `R1–R3` and fresh seeds `11101–11110` cal /
`11201–11240` test, `stream_base = 1310000` — does NOT reopen PF-J18
`Z1–Z6`, PF-J17 `H1–H5`, or PF-J14 `3×` decoupled Kalman.)*
**Primary FAILED (`2/7` passed `M5, M6` only; `5/7` triggered `M1, M2, M3,
M4, HB`) → permanent kill-switch executed (no retuning):** across all 6
primary Hedge arms (`N_s = 48`, exact `9,808` MAC `1.000×`, `4,994` floats,
`73`-eval / `72`-unique cal budget), disabling BOTH `R` and `P` scaling on
specialist pairs (`hedge_spec_n48_nofreeze`: `R_k = 1.0`, `P_k[diag] += q_h`)
cost only **`+0.0046 [+0.0013, +0.0078]`** (`29/40`, `< +0.02` `M1` bar;
`0.5111` vs `0.5065`), reversed on untuned `R2` (`-0.0071 [-0.0111, -0.0031]`,
`14/40`, failing `M2`), reversed on return-transient `r2_return100`
(`-0.0071`, `11/40`, failing `M3`), and cut off-regime weight drift by only
`+0.1777` (`1.2421` vs `1.4199`, ratio `0.8748 ≥ 0.50`, failing `M4`).
Unfrozen specialist Hedge (`0.5065`) retained `~91.5%` of Hedge's `+0.0536`
margin over `two_n48_shared_kalman` (`0.4574`, `19,008` MAC, `48` cal evals —
R1 budget asymmetry disclosed), `r_only` (`0.5128`) slightly edged `freeze`
(`-0.0017`), and `p_only` (`0.5009`) trailed `nofreeze` (`-0.0055`). On twin
50/50 hybrids (`M5` PASS), calibrated `R + P` freezing was associated with
`+0.0213 [+0.0168, +0.0257]` (`36/40`, `p_adj = 3.30e-11`) and lower-`q`
weight preservation (`drift 0.3081` vs `1.1768`; separately calibrated knobs,
no twin-hybrid locked-knob `L1` check was run), yet frozen twin hybrids
(`0.4878`) still lagged unfrozen specialists (`0.5065`). Firewalled `L1`
showed `~87%` of the locked-high-`q` gap (`+0.0354`) disappears once
`nofreeze` calibrates its own `q = 0.01`; `L3` (`N_s = 40`) confirmed a
modest `+0.0120` (`40/40`) specialist freeze gain.

## Reference architecture draft v13 (2026-12-29)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
PF-J1..PF-J19 closeout + Paper 8 DOI (`10.5281/zenodo.25768479`, commit
`bb8b3f0`; superseded by v14 after PF-J20).

## PF-J20 wider spiking LIF grid vs matched-MAC `tanh` & `linear_ssm` (2026-12-29)

Separate public protocol freeze BEFORE any code or test seeds (`9cad719`,
Dove clean first-pass GO + Jessica explicit yes); results commit `8f82c33`
(Dove static code audit GO + independent bit-for-bit scratch rerun CONFIRMED
2026-12-30: `7/8` result files SHA-256 byte-identical — `calibration.json`, all
`4` trial CSVs, `summary.json`, and plot — with only worker count `8` vs `4`
and wall times differing in `run_info.json`; exact line-by-line match to
`9cad719:PROTOCOL.md`, zero protocol drift, `deviations: []`); Paper 10 live at
Zenodo DOI `10.5281/zenodo.25775544` — see
[`pf-j20-spiking-wider/`](pf-j20-spiking-wider/README.md).
*(Direct follow-up to PF-J5's unshown spiking LIF grid on fresh seeds
`12101–12110` cal / `12201–12240` test, `stream_base = 1410000`, at exact
`1.000×` matched clocked MAC `1,120` substrate / `14,160` `fixed_kalman` /
`1,440` `cont_nlms` and matched `351`-eval calibration budget — does NOT
reopen PF-J14, PF-J17, PF-J18, or PF-J19.)*
**Primary FAILED (`2/7` passed `P2, P3` only; `5/7` triggered `P1, P4, P5,
P6, HB`) → permanent kill-switch executed (no retuning):** extending the gain
grid `10.7×` (`g ∈ [0.05..24.0]`) plus tuning `(beta_m, v_rest, Win_scale)`
and causal trace centering uncovered a **real interior inverted-U** on
`D1 + D2` peaking at `g* = 3.0` (`g_edge = false`; `0.0614 → 0.1959 → 0.1134`;
`Delta_low = +0.1345` `40/40`, `Delta_high = +0.0825` `31/40`, `P2` PASS) and
beat the PF-J5 extended-`g` control (`lif_pfj5_wide_g`, `0.1199`) by
`+0.0760 [+0.0631, +0.0889]` (`39/40`, `P3` PASS). **However, this tested
hard-reset LIF grid (`N = 80`, `10%` density, fixed `beta_z = 0.90`) failed
three decisive gates (`P1`, `P5`, `P6`) plus single-seed `P4`/`HB`:** offline
`D1 + D2` reached only `0.1959 [0.1834, 0.2083]` (`< 0.30` `P1` bar;
`D1_white_d5 = 0.0544`, `D2_ar2_d5 = 0.3373`; fixed ridge `λ = 1.0`), untuned
`D3_narma_nl` (`0.5775`, `80%` linear / `20%` nonlinear) failed `P4` and `HB`
(`p_adj = 0.1014`) when one outlier seed at `g = 24.0` (`60.7%` clip; seed
`12240` `-10.8206`) widened `Delta_high`'s CI across zero (`[-0.0976,
+1.0465]`, `38/40` wins; post-hoc non-rescuing excluding seed `12240`:
`+0.1934 [+0.1267, +0.2602]`, `37/39`), online `fixed_kalman` collapsed to
**`0.0040 [-0.0032, +0.0113]`** (`< 0.20` `P5` bar; conditional on lower
online grid edges `q* = 1e-5`, `mu* = 0.05`), and `lif_wide_tuned` lost
**`0/40` seeds across all 4 matched-MAC `P6` cells** (`-0.6809` offline /
`-0.4263` online vs `tanh_matched`; `-0.7979` offline / `-0.9335` online vs
`linear_ssm_matched`, all far below `-0.25`). Firewalled diagnostics
(`F1–F4`, cannot rescue failed primary): subtractive reset added `+0.0267` at
`g*` (peak `0.2396` at `g = 2.0`), shorter `beta_z = 0.75` added `+0.0915`
(`40/40`), causal centering lifted online Kalman `+0.0284` and NLMS `+0.0506`,
and on LIF `cont_nlms` (`0.0863`) beat `fixed_kalman` (`0.0040`, `40/40`,
algorithmic event-op proxy `606.77` sub ops/step, not measured joules).

## Reference architecture draft v14 (2026-12-29)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
PF-J1..PF-J20 closeout + Paper 8 (`10.5281/zenodo.25768479`) & Paper 10
(`10.5281/zenodo.25775544`) DOIs (commit `739f525`; superseded by v15 after
PF-J21).

## PF-J21 carrier division by length scale (2026-12-29)

Separate public protocol freeze BEFORE any code or test seeds (`f22a5ed`,
amended from `ba6b490` to resolve Dove `B1–B8` + non-blocking notes; Dove
pre-code GO + Jessica explicit yes); results commit `b274d0a` (`0` protocol
drift, `deviations: []`, Dove `N1/N2/N3` record notes logged in
[`pf-j21-carrier-length-scale/README.md`](pf-j21-carrier-length-scale/README.md))
— see [`pf-j21-carrier-length-scale/`](pf-j21-carrier-length-scale/README.md).
*(First repo test of Paper 5's abstract discrete hop/timescale carrier-role
assignment on a toy `N = 80`, `4`-module spatial ring on fresh seeds
`13101–13110` cal / `13201–13240` test, `stream_base = 1510000`, at exact
`1.000×` matched clocked MAC `1,120` substrate / `14,160` `fixed_kalman` /
`1,440` `cont_nlms`, `nnz(W) = 640`, `82` cal evals/arm, and strict spatial
input locality — no scalar physical length-scale fitted; does NOT reopen
PF-J14, PF-J17, PF-J18, PF-J19, or PF-J20.)*
**Primary FAILED (`0/7` passed: `CS1–CS6` and `HB` ALL triggered) → permanent
kill-switch executed (no retuning):** firewalled `G1` (`2,520` rows) exposed
an exact **odd/even parity-symmetry collapse** — with zero bias (`b_0 = 0`)
and odd activations (`tanh` / symmetric `clip(-10, 10)`), negating `u → −u`
strictly negates every state `h → −h`, whereas both nonlinear targets
`y_loc = tanh(2 u_m u_m')` (`d = 0`) and `y_dist = tanh(2 u_0 u_2)` (`d = 2`)
are strictly even. Consequently, every arm mean scored `R² ≤ −0.0069` on both
nonlinear components (individual seed rows reach `+0.0216`), leaving only the
linear slow archive (`1/3` variance; `R² = 0.71–0.82`) solvable.
`carrier_hierarchy` reached `0.2424 [0.2326, 0.2523]` on `C1 + C2` (`< 0.35`
`CS1` bar; `cl = 0.0`), lost to `single_slow_archive` (`0.2508`) by `−0.0084`
(`12/40`, `CS2` fail) and on untuned `C3` by `−0.0282` (`5/40`, `CS5` fail),
showed no significant gain over identical-graph nonlinearity swap
`carrier_inverted` (`+0.0012`, `p = 0.1265`, `CS3` fail) or `unseparated_mixed`
(`+0.0016`, `p = 0.1926`, `CS4` fail), and collapsed online under `fixed_kalman`
(`0.1750`, `0/40` vs all 4 single-carrier baselines, `−0.0803` to `−0.0995`,
`CS6` fail; `G3` `cont_nlms = 0.0265` vs `single_slow_archive 0.2632`). `G2`
confirmed `λ = 1.0` was optimal for every arm.

## Reference architecture draft v15 (2026-12-29)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
PF-J1..PF-J21 closeout + Papers 8–10 DOIs (`5f76fd3`; superseded by v16 after
PF-J22).

## PF-J22 coupling-transition hysteresis (2026-12-29)

Separate public protocol freeze BEFORE any code or test seeds (`9bac259`,
amended from `6701eb1` to resolve Dove `B1–B2` + `R1–R5`; Dove pre-code GO at
`20:19:23 PST` → Jessica explicit yes at `20:19:58 PST`); results commit
`5f302b7` (**Dove results audit CONFIRMED**: loop integrals matched to
`~1e-15`, `0` lines protocol drift from `9bac259`, `deviations: []`) — see
[`pf-j22-hysteresis/`](pf-j22-hysteresis/README.md).
*(First repo test of coupling-transition hysteresis — unbroken `UP → DOWN`
sweep `G_GRID = [0.20 .. 3.00]` across `13` plateaus at `L_dwell in {50, 200,
1000}` vs `1,000`-step zero-reset `STATIC` / `STATIC_PERT` on `n = 40` fresh
paired seeds `14201–14240`, `stream_base = 1610000`, `N = 80`, `nnz(W) = 640`,
`a = 0.50`, `win_scale = 0.20`, `960` MAC/step, `0` hyperparameter tuning;
does NOT reopen PF-J14 or PF-J17–PF-J21.)*
**Pre-registered verdict: `ASSAY INVALID (HY0 FAILED)` (`kill_switch_executed:
false`; neither hysteresis nor reversibility claimed, nothing concluded on
`tanh_asym`, no retuning):** mandatory positive-control validity gate `HY0` on
`sigmoid_pos_sym` cleared persistence (`0.694 >= 0.60`, `p <= 4.43e-11`,
`36/40`) but missed the `+0.05` loop-integral bar (`S_norm = +0.02448
[+0.01899, +0.02998]`, `E_norm = +0.02448`, `E_traj = +0.02576`) because
grid aliasing (`2` grid points in `(1.366, 2.116)`) plus `win_scale = 0.20`
fold-smearing left only one plateau (`g = 1.60`, `Delta_norm = +0.2493`) in
the bistable window (raw `D2` showed `+0.12030` at `win_scale = 0.05`). Under
`ASSAY INVALID`, raw `HY1–HY5` / `HB` values (`summary.json` `gates_passed: 2`
must NOT be quoted as `"2/7"`) carry no verdict, and diagnostic `D_chaos_init`
(logged 1 step post-washout) indicated weak-chaos under-decorrelation of the
`1e-6`-perturbed static twin at `g = 1.15..1.90`. Any fresh test requires a
new standalone protocol and fresh seeds `>= 15101` (PF-J23).

## Reference architecture draft v16 (2026-12-29)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
PF-J1..PF-J22 ledger (`c4c7e80`; superseded by v17 after PF-J23).

## PF-J23 coupling-transition hysteresis retest (2026-12-29)

Separate public protocol freeze BEFORE any code or test seeds (`f37282e`,
amended from `b2a3c3d` to resolve Dove `B1` data-informed disclosure + `R1`,
`R3`; Dove pre-code GO at `20:55:26 PST` → Jessica explicit yes at `20:55:53
PST`); results commit `4d2cf52` (**Dove results audit CONFIRMED**, zero
blockers, `0` lines protocol drift from `f37282e`, `deviations: []`, `0` LOSO
flips) — see [`pf-j23-hysteresis-retest/`](pf-j23-hysteresis-retest/README.md).
*(Fresh standalone coupling-transition hysteresis retest on `n = 40` disjoint
paired seeds `15201–15240`, `stream_base = 1710000`, dense non-aliased `K = 19`
`G_GRID = [0.20 .. 3.00]`, `a = 0.50`, `win_scale = 0.05` [disclosed `B1`
data-informed from PF-J22 `D2`], `lam = 0.05`, matched-dwell `O(1)` same-basin
pre-washout null `(STATIC_A, STATIC_B)`, `960` MAC/step, `0` tuning; does NOT
reopen PF-J14 or PF-J17–PF-J22.)*
**Pre-registered verdict: `PRIMARY FAILED (1/7 passed; HY0 VALID, tanh_asym
0/6) — KILL-SWITCH EXECUTED` (permanently closed for this tested `N = 80`,
`win_scale = 0.05` grid; no retuning):**
- **Mandatory positive control `HY0` (`sigmoid_pos_sym`) PASSED (`40/40`
  seeds):** `S_norm = +0.08480 [+0.07800, +0.09159]`, `E_norm = +0.08437
  [+0.07784, +0.09090]`, `E_traj = +0.08515 [+0.07848, +0.09182]` (`p <
  1e-15`), `94.7%` dwell persistence (`0.9474 >= 0.60`), `D_null_init =
  0.00051`, carving a clean `5`-plateau bistable loop (`g = 1.55 .. 1.95`, peak
  `+0.6768` at `1.75`).
- **Primary `tanh_asym` failed `0/6` (`HY1–HY5` & `HB`, every `p_adj = 1.0`,
  `0` LOSO flips):** `HY1 E_norm = +0.00046 [-0.00078, +0.00171]` (`16/40`),
  `HY2 E_traj = -0.14622 [-0.22023, -0.07221]` (`14/40`, confirming the `O(1)`
  null eliminated PF-J22's weak-chaos artifact), `HY3 E_R2 = +0.13570 [-0.28475,
  +0.55614]` (`15/40`, `H_lin = -0.02911`), `HY4 E_norm(50) = +0.00028
  [-0.00067, +0.00122]` (`24/40`) / `P_persist = +0.00032 [-0.00071, +0.00136]`
  (`14/40`), `HY5 S_norm = +0.00025 [-0.00155, +0.00206]` (`23/40`). **No
  persistent coupling-transition hysteresis was detected in `tanh_asym` within
  this tested `N = 80`, `win_scale = 0.05` grid.**

## Reference architecture draft v17 (2026-12-29)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
PF-J1..PF-J23 ledger + Papers 1–12 live DOIs (`38aa9bf` / `ff11102`; superseded
by v18 after PF-J24).

## PF-J24 heterogeneous coupled equations network (2026-12-29)

Separate public protocol freeze BEFORE any code or test seeds (`2099fbe`, clean
first-pass Dove pre-code GO at `21:55:40 PST` → Jessica explicit yes at
`21:56:04 PST`); results commit `cf287cf` (**Dove results audit CONFIRMED**,
zero blockers, `0` lines protocol drift from `2099fbe`, `deviations: []`, `0`
LOSO flips on `EN1–EN6` in `analyze.py:190` and confirmed `0` flips including
`HB`) — see [`pf-j24-equations-network/`](pf-j24-equations-network/README.md).
*(Heterogeneous `N = 80` coupled equations network combining `20` damped 2D
harmonic oscillators `O` + `40` parity-broken biased leaky `tanh` units `T` +
`20` slow piecewise-linear integrators `L` vs exact `1.000×` matched-MAC
homogeneous single-equation baselines `homog_tanh`, `homog_osc`,
`homog_slow_lin` and an uncoupled heterogeneous direct-sum control
`eq_net_uncoupled` on `n = 40` fresh paired seeds `16201–16240`, `stream_base =
1810000`, `640` off-diagonal couplings, `1,120` substrate / `14,160`
`fixed_kalman` MAC/step, `82` cal evals/arm; does NOT reopen PF-J14 or
PF-J17–PF-J23.)*
**Pre-registered verdict: `PRIMARY FAILED (2/7 passed: EN1, EN2; EN3–EN6 & HB
failed) — KILL-SWITCH EXECUTED` (permanently closed for this tested grid; no
retuning):**
- **Equation-class heterogeneity beat all three matched-MAC homogeneous
  baselines (`EN2` PASS):** `eq_net_coupled` (`0.7147`) beat `homog_tanh`
  (`+0.1364`), `homog_osc` (`+0.1685`), and `homog_slow_lin` (`+0.1641`) on
  `40/40` seeds each on `E1 + E2`, and also beat all three on untuned `E3`
  (`+0.1109` to `+0.2189`) and online `O1 + O2` `fixed_kalman` (`+0.0330` to
  `+0.1474`). *(Caveat `F4`: `homog_tanh` and `homog_osc` landed on `g_edge =
  1.25`, and `homog_tanh` and `homog_slow_lin` landed on Kalman `q_edge = 0.1`,
  so homogeneous margins are conditional on those grids.)*
- **Cross-equation recurrent coupling HURT relative to the uncoupled
  heterogeneous direct sum (`eq_net_uncoupled`), triggering the kill-switch:**
  `eq_net_coupled` lost to `eq_net_uncoupled` (`0.7366` offline / `0.4946` `E3`
  / `0.6524` online) by **`−0.0219 [−0.0310, −0.0128]`** (`9/40`, `EN3` fail),
  **`−0.0249 [−0.0352, −0.0147]`** on untuned `E3` (`9/40`, `EN4` fail), and
  **`−0.0222 [−0.0276, −0.0168]`** online (`3/40`, `EN5` fail), and missed
  `EN6`'s `nl_cross ≥ 0.20` bar (`0.1924 [0.1724, 0.2125]` vs `0.2392`
  uncoupled / `0.2433` `homog_tanh`; parity-breaking succeeded, unlike PF-J21).
  Both mixed-equation arms stayed strictly interior on all three calibration
  grids (`g_edge = q_edge = mu_edge = false`), and `eq_net_uncoupled` still won
  across `F2` ridge variants `lam ∈ {0.01, 0.1, 1.0}` and `zscore + lam = 1.0`,
  ruling out grid-edge and feature-scale artifacts.

## Reference architecture draft v18 (2026-12-29)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
PF-J1..PF-J24 ledger + Papers 1–12 live DOIs (`aaf055c`; superseded by v19
after PF-J25).

## PF-J25 parity-broken carrier division spatial ring (2026-12-29)

Separate public protocol freeze BEFORE any code or test seeds (`5b1e32b`, clean
first-pass Dove pre-code GO at `22:56:43 PST` → Jessica explicit yes at
`22:57:40 PST`); results commit `13951b8` (**Dove results audit CONFIRMED**,
zero blockers, all 8 gates matched to `≥ 6` decimals, `0` lines protocol drift
from `5b1e32b`, `deviations: []`, `0` LOSO flips across all 8 gates `CP1–CP7` +
`HB`) — see [`pf-j25-carrier-parity-break/`](pf-j25-carrier-parity-break/README.md).
*(Fresh standalone parity-broken follow-up to PF-J21 on `n = 40` disjoint paired
seeds `17201–17240`, `17101–17110` cal, `stream_base = 1910000`, `N = 80`,
`4`-module ring, `nnz(W) = 640`, fixed parity-breaking bias `b[i] = 0.50 *
b_base[i]` on every `tanh` unit and `b[i] = 0.0` on piecewise-linear units,
widened `G_GRID = [0.35..1.40]` and `Q_ONLINE = [1e-5..0.5]`, `1,120` substrate
/ `14,160` `fixed_kalman` MAC/step, `960` substrate floats, `83` cal evals/arm,
strict spatial input locality; does NOT reopen PF-J14 or PF-J15–PF-J24.)*
**Pre-registered verdict: `PRIMARY FAILED (0/8 passed: CP1–CP7 & HB all failed)
— KILL-SWITCH EXECUTED` (permanently closed for this tested grid; no retuning):**
- **Modest local parity-break only (`CP7` & `CP1` FAIL):** `carrier_hierarchy`
  lifted intra-module `y_loc` (`d = 0`) to `+0.0425 [+0.0332, +0.0519]`
  (`37/40`, far below `CP7`'s `0.15` bar), while opposite-module `y_dist`
  (`d = 2`) remained negative in every single arm (`carrier_hierarchy = −0.0507
  [−0.0577, −0.0438]`, `0/40`; all 7 arms `−0.0507` to `−0.0079`), leaving
  linear slow archive `y_arch` (`0.8103`) carrying nearly all composite `R²`
  (`C1 + C2 = 0.2675 [0.2540, 0.2809] < 0.40`).
- **Offline margins & online collapse (`CP2–CP6` & `HB` FAIL):**
  `carrier_hierarchy` beat the 3 faster single-carrier baselines (`+0.0515` to
  `+0.0614`, `38–40/40`), but edged `single_slow_archive` (`0.2569`) by only
  `+0.0106 [+0.0008, +0.0204]` (`24/40`, `< +0.03`), showed no significant gain
  over identical-graph activation swap `carrier_inverted` (`+0.0078 [−0.0007,
  +0.0164]`, `p_adj = 0.2891`, `CP3`) or `unseparated_mixed` (`+0.0075 [−0.0009,
  +0.0158]`, `p_adj = 0.2891`, `CP4`), missed untuned `C3` (`0.2491 < 0.30`,
  `CP5`), and collapsed online under `fixed_kalman` (`0.1521`, losing `0/40`
  seeds to all 6 other arms by `−0.0494` to `−0.1269`, `CP6`; `G3` `cont_nlms =
  0.0327` vs `single_slow_archive 0.2652`). All 6 non-archive arms landed
  strictly interior on `G_GRID` and all 7 arms landed strictly interior on
  `Q_ONLINE` (`single_slow_archive` hit lower `g_edge = 0.35`).

## Reference architecture draft v19 (2026-12-29)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
PF-J1..PF-J25 ledger + Papers 1–14 live DOIs (`d15399e` / `47accc7`; superseded
by v20 after PF-J26).

## PF-J26 unfrozen modular Fixed-Share Hedge vs matched-tuning shared Kalman (2026-12-30)

Separate public protocol freeze BEFORE any code or test seeds (`180bf82`, clean
first-pass Dove pre-code GO at `06:07:02 PST` / `09:07:02 EST` → Jessica
explicit yes at `06:07:51 PST` / `09:07:51 EST`); results commit `cfb4aa8`
(**Dove results audit CONFIRMED**, zero blockers, all `43` recomputed values
matched to `4` decimals, `0` protocol drift from `180bf82`, `deviations: []`,
`0` LOSO flips across all `7` gates `H1–H6` + `HB`) — see
[`pf-j26-hedge-matched-tuning/`](pf-j26-hedge-matched-tuning/README.md).
*(Fresh standalone matched-tuning test of PF-J19's `R1` caveat on `n = 40`
disjoint paired seeds `18201–18240`, `18101–18110` cal on `T1_tune_balanced`
only, `stream_base = 2010000`, exact `72` distinct calibration configs/arm and
`0` duplicates across all `6` arms, `N_s = 48` specialists `9,808` MAC / `4,994`
floats vs `N = 96` shared controls `19,008` MAC / `9,600` floats and `N = 64`
shared control `8,576` MAC / `4,352` floats; does NOT reopen PF-J14 or
PF-J15–PF-J25.)*
**Pre-registered verdict: `PRIMARY FAILED (6/7 passed: H1–H5 & HB passed; H6
failed) — KILL-SWITCH EXECUTED` (permanently closed for this tested grid; no
retuning):**
- **Grid-edge telemetry beside verdict:** `hedge_spec_n48_nofreeze` (primary),
  `two_n32_shared_kalman`, and `two_n48_mean_unfrozen` hit upper `g_edge =
  0.995`; `hedge_spec_n48_freeze` hit lower `alpha_edge = 0.001`; main shared
  controls `two_n48_shared_kalman` (`g* = 0.97, q* = 5e-4`) and
  `two_n48_shared_2q_kalman` (`g* = 0.96, q0* = 0.01, q1* = 0.001`) landed
  **strictly interior** on every grid.
- **Why `H6` failed (triggering the kill-switch):** On high-noise harmonic
  blocks (`sigma = 1.25..2.25`), `hedge_spec_n48_nofreeze` scored `0.1788
  [0.1581, 0.1996]` (below `H6`'s `0.30` floor, though `+0.1275 [+0.1166,
  +0.1385]`, `40/40`, above `two_n48_shared_kalman` `0.0513`); on broadband
  blocks, `hedge_spec_n48_nofreeze` (`0.7790`) trailed strictly-interior
  `two_n48_shared_kalman` (`0.8028`) by **`−0.0238 [−0.0301, −0.0175]`**
  (`1/40`), breaching `H6`'s `−0.02` non-inferiority margin by `0.0038`.
- **Narrowed post-failure observations (`H1–H5`, `HB`, `N1`, `N2` — NOT a
  primary pass or rescue):** Under matched `72`-config tuning,
  `hedge_spec_n48_nofreeze` (`0.4759`) beat `two_n48_shared_kalman` (`0.4237`)
  by **`+0.0521 [+0.0460, +0.0583]`** (`40/40`, `H1`), beat dual-`q`
  `two_n48_shared_2q_kalman` (`0.4436`) by **`+0.0323 [+0.0282, +0.0364]`**
  (`39/40`, `H2`), beat `two_n32_shared_kalman` (`0.4092`, `g_edge = 0.995`) by
  **`+0.0666 [+0.0542, +0.0791]`** (`39/40`, `H2`), cleared all `6/6` untuned
  `T2`/`T3` cells (`+0.0265` to `+0.0749`, `36–40/40`, `H3`, `HB` all `p_adj ≤
  3.07e-12`), beat static `two_n48_mean_unfrozen` (`0.4131`, `g_edge = 0.995`)
  by **`+0.0628 [+0.0563, +0.0692]`** (`40/40`, `H4`), and beat
  `hedge_spec_n48_freeze` (`0.4655`, `alpha_edge = 0.001`) by **`+0.0104
  [+0.0021, +0.0187]`** (`26/40`, `H5`). Firewalled `N1` showed the denser
  `72`-point grid added only **`+0.0030 [+0.0022, +0.0037]`** to
  `two_n48_shared_kalman` (`0.4237` vs `0.4207` on Hedge's `48`-point grid;
  locked to Hedge's `(g*, q*)` dropped it to `0.3550`, `+0.1208` behind Hedge),
  and `N2` showed pure modular splitting without routing hurt (`−0.0106`,
  `1/40`) while dynamic Hedge routing drove `+0.0628`.

## Reference architecture draft v20 (2026-12-30)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
PF-J1..PF-J26 ledger + Papers 1–15 live DOIs (`3a3502b` / `386ae29` / `b9dc18c`;
superseded by v21 after PF-J27).

## PF-J27 larger-N arranged-current flow (2026-12-30)

Separate public protocol freeze BEFORE any code or test seeds (`d0bcf88`, clean
first-pass Dove pre-code GO at `07:04:45 PST` / `10:04:45 EST` → Jessica
explicit yes at `07:05:10 PST` / `10:05:10 EST`); results commit `21f75ff`
(**Dove results audit CONFIRMED**, zero blockers, exact match across all `8`
gates, all `g*`/`mu*` re-derived from `calibration_scores.csv`, `0` protocol
drift from `d0bcf88`, `deviations: []`, `0` LOSO flips across all `8` gates
`AC0–AC6` + `HB`) — see
[`pf-j27-larger-n-arranged-current/`](pf-j27-larger-n-arranged-current/README.md).
*(Fresh standalone larger-`N` arranged-current test on `n = 40` disjoint paired
seeds `19201–19240`, `19101–19110` cal, `stream_base = 2110000`, `750`
injective unique RNG IDs `4,020,101..4,034,024`; `N = 320` `L = 20 × 16`
directed `H_4 / 2` forward transport + local + half-ring skip `nnz(W) = 2,560`
vs matched-`N` shuffled, undirected bidirectional, global-input random ESN, and
`4×`-smaller `N = 80` scaling pair, under `100%` identical `15 + 9 = 24`-eval
calibration grids across Arms `1–6` with full `calibration_scores.csv` and live
runtime tallies, plus explicit linear positive-control assay `AC0`; does NOT
reopen PF-J1–PF-J13 or PF-J14–PF-J26.)*
**Pre-registered verdict: `PRIMARY FAILED (2/8 passed: AC0 assay valid & AC3
narrowed post-failure observation only; AC1, AC2, AC4, AC5, AC6 & HB failed) —
KILL-SWITCH EXECUTED` (permanently closed for this tested `N = 320` / `L = 20`
family; no retuning):**
- **Grid-edge telemetry beside verdict (`D4`):** All `5` non-global `tanh` arms
  (`arranged`/`shuffled`/`bidir` `N = 320`, `arranged`/`shuffled` `N = 80`)
  landed strictly interior on `G_GRID` (`g* = 1.20`), `random_global_n320` hit
  lower `g* = 0.30`, **all `6` `tanh` arms hit lower `mu* = 0.02`** on `O1`
  `cont_nlms`, `linear_shift_pos_ctrl_n320` was interior (`g* = 0.96`), and
  `linear_shift_shuffled_n320` hit upper `g* = 0.99`.
- **Assay validated (`AC0` PASS `40/40`, zero clipping):** In the linear
  orthogonal limit, `linear_shift_pos_ctrl_n320` scored **`0.8631 [0.8487,
  0.8775]`** (`clip = 0.000000`) vs `linear_shift_shuffled_n320` (`0.5009`),
  clearing `+0.15` by **`+0.3623 [+0.3443, +0.3802]`** (`40/40`).
- **Even at `4×` larger `N = 320`, `tanh` arranged current failed to beat
  exact-weight shuffling (`AC1, AC2, AC4, AC5, AC6, HB` FAIL):**
  `arranged_current_n320` (`0.1718 [0.1552, 0.1884] < 0.45`, `A1 = +0.3679`,
  `A2 = −0.0243`; `y_short +0.0940`, `y_mid +0.3219`, `y_long +0.1012`) beat
  undirected `bidirectional_sym_n320` (`+0.0831 [+0.0652, +0.1010]`, `38/40`)
  and `random_global_n320` (`+0.3025 [+0.2840, +0.3210]`, `40/40`, `AC3`
  narrowed post-failure observation only; global drive caused `320`-feature
  ridge overfitting across all `D2` variants), **but** led exact-weight
  `shuffled_current_n320` (`0.1574`) by only **`+0.0144 [−0.0056, +0.0345]`**
  (`23/40`, `p_adj = 0.6117`, `AC2` fail), trailed `shuffled_current_n320` on
  untuned `A3` (`−0.0009 [−0.0272, +0.0253]`, `18/40`, `AC5` fail), missed the
  `AC4` `A2 > 0` clause (`−0.0013`) and `2 × 2` arrangement-by-scale interaction
  (`+0.0140 [−0.0103, +0.0383]`, `25/40`, `p_adj = 0.7534`, despite `+0.1446`
  direct `N = 320 − N = 80` scaling subject to `4×` compute and `4`-vs-`1`
  fan-in), and collapsed online under `O(N)` `cont_nlms` (`−0.0046`, all `6`
  `tanh` arms on lower `mu* = 0.02` edge, `AC6` fail). `D2` confirmed `λ = 1.0`
  was optimal for `arranged`/`shuffled`/`bidir` `N = 320`.

## Reference architecture draft v21 — PF-J1..PF-J27 Ledger (2026-12-30)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
Updated through **PF-J1..PF-J27** + all 15 published Zenodo DOIs (Papers 1–15):
keeps the `1×`/`O(N)` learning layer locked from v8, keeps all prior
PF-J14/PF-J17–PF-J21/PF-J23–PF-J26 kill-switches closed and PF-J22 as `ASSAY
INVALID / INCONCLUSIVE`, and records PF-J27's closeout (`PRIMARY FAILED 2/8`:
`AC0` assay valid `40/40` at `0.8631` vs `0.5009`, `AC3` narrowed post-failure
observation only, kill-switch executed — extending `Ablation F6` from `N = 120`
to `N = 320`: even on a validated `20`-stage multi-channel transport assay with
exact matched `24`-eval tuning, nonlinear `tanh` arranged current failed to beat
exact-weight shuffling on `A1 + A2` (`+0.0144`, ns) or untuned `A3` (`−0.0009`),
failed the `2 × 2` scaling interaction (`+0.0140`, ns), and collapsed online
under `O(N)` `cont_nlms` (`−0.0046`, all `6` `tanh` arms on lower `mu* = 0.02`
edge)). Honest line: serious testable question, never proven.
