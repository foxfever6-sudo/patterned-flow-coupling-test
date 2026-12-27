# PF-J6 — Gated Kalman candidate: FALSIFIED as stated
## Protocol committed before test seeds: ae53c563de1ab4d3d662bb77b5913aae1c5f398f

Calibration 901-910 (B1+B2 only, per class): tanh mu=0.3 q=1e-3
theta_gk=0.700 theta_sel=0.771; linear mu=0.1 q=1e-4 theta_gk=0.735
theta_sel=0.771. Test 1001-1040 run once, 1,280 rows, wall 105s.
(One pre-calibration bug: Pool forked before CAL_DATA built; fixed,
no test seed had run.)

## Primary outcome: FAILED — M1, M3, M4, M5, M6 triggered; M2 not
Pooled R2 / update rate / MAC-step:
- cont_kalman    0.431 / 100%  / 13,602
- gated_kalman   0.381 / 27.5% /  4,322  (31.8% of Kalman MAC)
- selective_bare 0.391 / 26.4% /  4,179
- cont_nlms      0.318 / 100%  /  1,042

Paired gated - cont Kalman = **-0.050 R2 [-0.054,-0.046]**, 5/320 wins.
Efficiency case is real (M2 passes: 31.8% MAC, 27.5% updates) but the
accuracy cost is 2.5x the pre-registered non-inferiority margin.
Gated - selective = -0.010 [-0.020,+0.001]: the candidate is dominated
by the existing selective niche at slightly lower compute (M3).

## Where it breaks
- Both classes: tanh -0.069 (0/160 wins), linear -0.031 (M6).
- Heavy tail worst: B4 -0.086 (M5). Gate chases outliers; Kalman
  process noise accumulated over gaps amplifies them.
- Amplitude drift: B3 delta -0.032, but block rates freeze/flood as
  predicted for a bare threshold: 26.8% / 0.43% (x0.25) / 83.1% (x4) /
  37.3% (M4). Note selective_bare *beat* cont_kalman on B3
  (0.338 vs 0.228) — trace-cap forgetting is amplitude-robust in a way
  neither Kalman variant is here.
- Closest bench B2 AR2: -0.033 at 15.6% updates — still outside margin.

## Honest bottom line
Gated Kalman (bare error threshold, gap-accumulated process noise) is
not the hardware candidate as defined: it pays Kalman's covariance cost
on update steps without keeping Kalman's accuracy, and selective
trace-cap RLS dominates it pooled. Architecture learning layer stays:
Kalman accuracy ceiling, selective efficiency niche, NLMS tanh-scoped.
A scale-normalized gate was already falsified combined with Huber
(PF-J4); a normalized gated-Kalman would be a new candidate needing its
own protocol, not a rescue of this one.
Supervision: true error every step in gated arms — update compute saved,
labels not. MAC proxy, not joules. Linear clip fraction max 4.0%
(B3 x4 block); tanh unclipped by construction.

Files: PROTOCOL.md, src/pf_j6.py, src/analyze.py,
results/trials.csv, results/pf_j6_summary.json,
results/calibration.json, results/run_info.json, results/pf_j6_plot.png.
Next per team protocol: Dove audit first, then Gemini; Claude daily brief.
Nothing publishes without Jessica's yes.
