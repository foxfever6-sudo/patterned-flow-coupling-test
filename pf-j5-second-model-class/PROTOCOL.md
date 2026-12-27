# PF-J5 — Second model class: does anything transfer beyond tanh reservoirs?
## Protocol APPROVED by Jessica 2026-12-27 — committed before any test seed run

Shared credit: Jessica Fox (directing), Grok/Dove (science), Muse,
Gemini, ChatGPT/Ananta (audit), Claude (auditor, daily brief).
Honest line: serious testable question, never proven.
Results NOT pushed/shared until Jessica decides after seeing them.

## Why
PF-J2..J4 are one model class: N=60-120 tanh reservoirs, 1D streams,
online RLS-family readouts. Surviving claims: (a) adaptive memory peaks
at intermediate coupling (inverted-U, 23/23 conditions, break test);
(b) learning layer v3 = NLMS (efficiency) / Kalman-RLS (accuracy),
selective error gating a conditional niche (PF-J4). Ananta/Dove/Gemini
all flagged: transfer beyond tanh is untested. PF-J5 tests transfer.

## Model classes (both new)
1. linear_ssm: linear recurrent state-space, x_t=(1-a)x_{t-1}+
   a*(g*W x_{t-1}+Win*u_t), a=0.5, W 10% sparse spectral-norm scaled,
   Win~0.5N(0,1), N=80. No nonlinearity anywhere in substrate.
   States clipped at +-10 only as numerical guard (clip fraction
   reported; >1% clipped = divergent regime, labelled).
2. lif_spiking: leaky integrate-and-fire, v_t=0.9*v_{t-1}+
   g*W s_{t-1}+Win*u_t, spike s=1 if v>=1 then v=0, W 10% sparse
   scaled to spectral norm 1 then multiplied by g (g here is synaptic
   gain, grid differs), Win~0.5N(0,1), N=80. Readout features are
   exponential spike traces z_t=0.9*z_{t-1}+s_t (not raw spikes).
   Mean firing rate reported; <0.1% or >50% = degenerate regime.

## Coupling sweep (substrate claim)
Grids frozen: linear g in {0.1,0.3,0.5,0.7,0.85,1.0,1.15,1.3,1.6};
LIF g in {0.05,0.1,0.2,0.35,0.5,0.75,1.0,1.5,2.25}.
Benchmarks: Y1 white noise delay-5 memory (classic; target u[t-5]);
Y2 AR(2) drive delay-5. T=2000 (wash 200, train ridge alpha=1.0 on
first 900, test R2 last 900, offline readout — substrate capacity,
same style as original coupling sweep). Paired seeds: same W/Win/stream
across g within class.

## Online learning (learning-layer claim)
At g* per class chosen on CALIBRATION seeds only (grid point with best
mean sweep R2 pooled Y1+Y2; frozen before test), benchmarks Y1/Y2 with
delay shift 5->12 at midpoint (T=2000, prequential R2 pooled):
- cont_nlms mu tuned cal {0.1,0.3,0.5,1.0}
- cont_kalman q tuned cal {1e-4,1e-3,1e-2}, RLS P0=I no cap
- selective_bare: trace-cap RLS lambda=0.995 tr(P)<=80, update iff
  |e|>theta, theta tuned cal to ~25% rate
- frozen floor: block-1 (first 1000) updates only, trace-cap RLS
Supervision: true error every step in gated arm; gate saves update
compute not labels. MAC/step counted incl. substrate nnz.

## Seeds
Calibration 701-710 tune g*/mu/q/theta only, frozen to
calibration.json. Test 801-840 (40 fresh paired seeds) run once.
Bug fix = new labelled run, old kept.

## ONE primary outcome (pre-registered)
Transfer of inverted-U: per class, paired per-seed test R2 pooled Y1+Y2,
peak-over-grid minus max(lowest-g, highest-g) R2. Primary = the
SMALLER of the two class values (both must transfer).
Survives only if primary > 0.05 AND peak is interior grid point in
both classes AND no falsifier triggers.

## Falsifiers
- L1 Primary <=0.05 or peak at grid edge in either class -> inverted-U
  does not transfer as stated; claim scoped to tanh reservoirs.
- L2 Feasibility: LIF peak pooled R2 <0.10 -> spiking arm declared
  not-solving/infeasible in this harness (not evidence for/against
  transfer; reported as feasibility failure, primary then judged on
  linear class alone and labelled partial).
- L3 Learning ranking: selective_bare beats BOTH NLMS and Kalman by
  >0.01 pooled in either class -> v3 learning layer does not transfer;
  selective niche reopens for that class.
- L4 NLMS efficiency: NLMS within 0.02 of Kalman pooled at <1/5 MAC
  in neither class -> efficiency claim scoped to tanh.
- L5 Degenerate regimes: clip fraction >1% (linear) or firing outside
  0.1-50% (LIF) at g* -> g* invalid, class result labelled degenerate.

## Order
1. Jessica approved 2026-12-27. 2. PROTOCOL committed to GitHub before
test seeds; hash in README. 3. Calibration freeze. 4. Test once.
5. Results to Jessica first; push/share only on her yes; Claude daily
brief only.

## Not claimed
Consciousness, proof of Patterned Flow, universal law. Two toy model
classes, 1D streams, delay memory. Transfer or its absence, honestly.
