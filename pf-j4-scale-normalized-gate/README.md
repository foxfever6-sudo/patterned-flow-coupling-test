# PF-J4 — Scale-normalized Huber gate: candidate falsified
Protocol committed before test seeds: 763ab87a9b2e6ff5cbb0ea5cc56805a60b7cc3c7 (verified live). Results pushed 2026-12-27 at Jessica's yes.

Honest line: serious testable question, never proven. Shared credit:
Jessica Fox (directing), Grok/Dove, Muse, Gemini, ChatGPT/Ananta, Claude.

## Verdict
**The MAD+Huber candidate does not survive.** Primary outcome failed
decisively and 4 of 6 falsifiers triggered. The cheapest strong
survivors in this harness are ordinary: continuous NLMS (efficiency)
and Kalman process-noise RLS (accuracy). Selective error gating keeps
only a conditional claim vs trace-capped RLS, at ~4.5x NLMS compute.

## Setup as pre-registered
Calibration 501-510 froze: theta=0.472 (24.5% cal rate), k_mad=1.068
(25.3%), ridge alpha=0.1, Kalman q=0.01, NLMS mu=0.5, matched-step
s=1.0 (smaller s was much worse on calibration: s=0.25 R2 0.493 vs
s=1.0 0.592 — selective's win over trace-cap continuous is NOT
explained by a smaller effective step; K5 not triggered).
Test 601-640 once, 2,880 rows, wall 611s. Fresh families W1 Rossler,
W2 Henon, W3 nonlinear AR, W4 quasiperiodic, S1 amplitude
x1/x0.25/x4/x1, S2 t(3) constant amplitude.

## Pooled R2 (W1-W4+S1+S2) / update rate / MAC-per-step
| condition | R2 | rate | MAC/step |
|---|---|---|---|
| cont_kalman q=0.01 | **0.862** | 100% | 30,364 |
| cont_nlms mu=0.5 | **0.760** | 100% | **1,924** |
| bare_threshold | 0.752 | 24.7% | 8,668 |
| huber_only | 0.698 | 26.5% | 9,262 |
| mad_only | 0.683 | 25.3% | 8,909 |
| cont_tracecap / matched_step | 0.636 | 100% | 30,364 |
| cont_ridge | 0.616 | 100% | 30,364 |
| mad_huber_W100 (diagnostic) | 0.627 | 24.9% | 8,748 |
| mad_huber_W2000 (diagnostic) | 0.609 | 31.1% | 10,721 |
| **mad_huber (candidate)** | **0.595** | 23.8% | 8,470 |
| frozen | 0.366 | 25% | 8,764 |

Supervision: true error computed 100% of steps in all gated arms;
gate saves update compute, not label bandwidth. NLMS needs the error
every step too, but its update is 3N vs RLS 2N^2.

## Falsifiers
- **K1 TRIGGERED** primary: mad_huber - bare (best part) =
  **-0.157 [-0.162,-0.153], 0/40 seeds**. Also -0.088 vs mad_only,
  -0.103 vs huber_only, 0/40 each. Combination worse than either part:
  double-damping confirmed (Gemini's risk), not synergy.
- K2 not triggered: bench rates 19-28%, block rates 1.8-52.9%.
  Rate held; performance did not.
- **K3 TRIGGERED** scale: S1 mad_huber 0.692 vs bare 0.936
  (delta -0.243, 0/40). Bare did freeze at x0.25 (0.4% block rate,
  Dove reproduced) but pooled S1 R2 is dominated by the x4 block,
  where bare updates 53.5% and learns fast; MAD-only tied bare on S1
  (0.935, block rates 6/12/47/16%) — scale-normalization works,
  clipping destroys it. W100 diagnostic partly rescued S1 (0.865).
- **K4 TRIGGERED** continuous: Kalman beats candidate by 0.267
  (0/40 candidate wins); NLMS also beats every selective arm pooled
  at ~1/4.5 the MAC/step. Selective>continuous survives only vs
  trace-capped/ridge RLS, not vs properly regularized baselines.
- K5 not triggered (see s tuning above).
- **K6 TRIGGERED** heavy tail S2: mad_huber 0.505 < huber_only 0.523
  (-0.018) and < tracecap 0.521. Bare 0.515, Kalman 0.564 best.

## Mechanism reading (post-hoc, labelled)
MAD sigma shrinks as errors shrink (Henon sigma_end block1 0.07), so
the normalized gate chases small/noise errors bare threshold ignores;
bare's absolute dead-zone preserves gain for regime shifts. Huber
clipping at 3*sigma clips legitimate large regime-shift errors while
P still shrinks as if full information arrived (our implementation:
w move clipped, P update unweighted — a weighted-P Huber variant is
a different, untested candidate, not a rescue of this one).

## What survives for the reference architecture
1. Intermediate-coupling substrate (unchanged, Tier 1 scope-limited).
2. Learning rule: replace candidate gate with **NLMS continuous**
   (cheapest, pooled-best efficiency) or **Kalman-RLS** where accuracy
   pays for 2N^2 updates. Error-gated selective RLS demoted to
   conditional/niche: beats trace-cap RLS only.
3. MAD-only scale-normalization: rate-robust (S1 tie) but pooled
   -0.070 vs bare — niche for amplitude drift, not default.
4. Excluded now: MAD+Huber as specified, Huber clip c=3 unweighted,
   surprise-special, dynamic gain, bare threshold under pure
   amplitude-drop scoring (freeze real, R2 cost regime-dependent).

Next honest tests if Jessica wants: weighted-P Huber, NLMS+gate
(selective NLMS at NLMS compute), Kalman q scaling / diagonal Kalman
approximation for compute, second model class. Pushed at Jessica's yes 2026-12-27; Claude via daily brief only.
