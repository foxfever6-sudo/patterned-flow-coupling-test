# PF-J7 — Adaptive-noise Kalman: PARTIAL rescue, primary FAILED (N3, N6)
## Protocol committed before test seeds: 61045e46fbd400b8d67ea8d086d37f3fc2803b6e

Calibration 1101-1110 (B1+B2 stationary only, per class): tanh mu=0.3
q=1e-3 alpha=0.005 rho=0.5 theta_sel=0.771; linear mu=0.1 q=1e-4
alpha=0.005 **rho=0.0** theta_sel=0.771 — calibration itself switched
adaptation OFF for linear_ssm (rho=0 recovers fixed Kalman exactly, by
design). Test 1201-1240 run once, 1,600 rows, wall 177s.

## Primary outcome: FAILED as stated — N3, N6 triggered; N1,N2,N4,N5,N7 not
Pooled R2 / update rate / MAC-step / memory floats:
- fixed_kalman    0.397 / 100%  / 13,598 / 6,480
- adaptive_kalman 0.407 / 100%  / 13,602 / 6,481
- selective_bare  0.380 / 28.3% /  4,415 / 6,480
- cont_nlms       0.289 / 100%  /  1,038 /    80

Paired adaptive - fixed, stress benches (B3+B5): **+0.024 R2
[+0.020,+0.029]**, clearing the +0.02 bar (N1 not triggered) — but
entirely tanh: tanh stress +0.049 [0.045,0.052], 80/80 wins; linear
exactly 0.000 because rho=0 was frozen (N6 triggered: claim scoped to
tanh, and the linear arm tested nothing — calibration verdict, not a
stress verdict, for that class).
Stationary (B1+B2): +0.0003 [-0.0002,+0.0008] — no stationary cost
(N2 not triggered; B1 +0.0025, B2 -0.0018).
B3 amplitude +0.025 (40/80, all tanh), B5 obs-noise +0.024 (40/80, all
tanh), B4 heavy tail +0.002 (N7 not triggered). Mean R rose to 1.86 on
B3 / 1.35 on B5 vs 1.10-1.13 stationary — adaptation engaged where
intended, at negligible extra compute (+4 MAC/step).

## Where it still loses
Selective_bare dominates the stress benches outright: selective - fixed
on B3+B5 = +0.089 [0.079,0.098], 160/160 wins; adaptive - selective =
-0.064 [-0.076,-0.053] at ~3x selective's MAC (N3 triggered). Adaptive
R partially rescues fixed Kalman (B3 0.222->0.247, B5 0.220->0.244) but
comes nowhere near selective freezing (B3 0.338, B5 0.282). Freezing
remains the amplitude/noise-robust mechanism in this harness; damping
the gain is a weaker version of the same protection.

## Honest bottom line
Adaptive observation noise (R=1+rho*EWMA(e^2), stationary-calibrated)
is a real, cheap, stationary-safe partial rescue of fixed Kalman under
amplitude drift and observation-noise stress — in tanh, where
calibration kept it on. It does not displace selective_bare, does not
transfer as configured to linear_ssm (switched off by calibration, so
untested there under stress), and earns no new architecture layer:
Kalman accuracy ceiling (adaptive-R variant preferable in tanh),
selective efficiency/robustness niche, NLMS tanh-scoped. A forced-rho
linear arm or adaptive-R + selective combination would be a new
candidate/protocol, not a rescue of this one.
Supervision: true error every step in all arms. MAC proxy, not joules.
Linear clip fraction max 6.6% (B3 x4 block).

Files: PROTOCOL.md, src/pf_j7.py, src/analyze.py,
results/trials.csv, results/pf_j7_summary.json, results/calibration.json,
results/run_info.json, results/pf_j7_plot.png.
Results pushed at Jessica's direction 2026-12-27. Next per team
protocol: Dove audit first, then Gemini; Claude daily brief.
Nothing publishes beyond the team without Jessica's yes.
