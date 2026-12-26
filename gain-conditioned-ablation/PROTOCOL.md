# Pre-registered protocol — written before running the ablation (2026-12-26)

Question: what carried the surprise-gated win in Grok's dynamic-gain test,
and does a gain-conditioned readout rescue dynamic gain?

## Falsifiers (stated before results)
F1 Pure dynamic gain: if oracle-scheduled dynamic g (regime-optimal g per
   block, cheating upper bound for pure gain switching) does not beat best
   fixed g (0.981, from Grok calibration, not tuned here) on pooled volatile
   benchmarks, Falsifier 4 reproduction stands.
F2 Surprise specificity: if random matched-rate gating (same number of
   readout updates, random times) matches surprise-gated updating (paired
   95% CI includes 0), the surprise win is explained by updating less,
   not by surprise timing.
F3 Precision specificity: if shuffled precision schedule (same learning-rate
   multipliers, permuted in time) matches surprise precision, timing of
   precision does not matter.
F4 Gain-conditioning rescue: if gain-conditioned readout under dynamic g
   does not beat plain readout under same dynamic g, conditioning does not
   rescue gain switching in this harness. If it beats plain but not fixed
   best, rescue is partial only.
F5 Ordered vs shuffled gain (ChatGPT control): if shuffled g schedule
   (same g values, permuted blocks) matches ordered oracle schedule,
   ordering/timing of gain carries no advantage.
F6 Shuffled-coupling / no-feedback (static): if entry-shuffled W (same
   weights, same spectral radius) or no-feedback matches original W memory
   at peak g, the inverted-U is an input-filtering artefact.
F7 Pareto: report memory/recovery vs energy frontier; no ratio claim.
   If intermediate g is Pareto-dominated, efficiency claim dies outright.

## Benchmarks (online, prequential RLS readout, 20 test seeds 0..19)
B1 delay shift: blocks delay 5,2,10,5 (white-noise input, amp 1)
B2 amplitude shift: delay 5, amp 1,3,0.3,1
B3 combined: (delay5,amp1),(2,3),(10,0.3),(5,1)
B4 stationary: delay5 amp1 throughout
Each block 1200 steps, washout 200 before scoring; score all scored steps
prequentially (predict, then update), R2 vs block target variance pooled.
Reservoir N=120 tanh, density 0.1, Win scale 0.5, W spectral radius 1
scaled by g. RLS forgetting 0.995, P0=100I.
Gain-conditioned: N=85, features [x, c*x], c=log(g/0.981), block-diagonal
RLS — approx equal FLOPs/step to N=120 plain (reported exactly).
Energy: mean sum x^2 per step; FLOPs/step accounting reported per condition.

Amendment before full run (smoke test on seed 0, excluded from test seeds
1..20): unregularised RLS (P0=100I) covariance blew up under forgetting /
gain switches (R2 << -100). Final harness: regularised RLS P0=I, trace(P)
capped at N. Surprise gate/precision decided online from current
pre-update error vs EMA RMS (alpha 0.005); gate threshold 1.0, precision
threshold 1.2, lambda 0.975 on surprise else 0.995.
