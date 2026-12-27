# PF-J8 — Unclamped adaptive R, linear: rescue REAL, primary FAILED only on P3 (selective redundancy)
## Protocol committed before test seeds: 73669e8e2857e8e886ee55b96661346bbebc1bbd

Tightest single test chosen; harmonic-resonance gain NOT combined
(separate question, would confound both). Calibration 1401-1410
(B1+B2 stationary only, linear_ssm): q=1e-4, alpha=0.005, rho=0.5
(rho=0 excluded by design — calibration cannot clamp adaptation off),
s_ref=0.402, theta_sel=0.771. Test 1501-1540 fresh seeds + fresh
stream offset, run once, 800 rows, wall 103s. One pre-calibration
unpack bug fixed before any test seed ran.

## Primary outcome: FAILED as stated — only P3 triggered
Pooled R2 / update rate / MAC-step:
- fixed_kalman       0.334 / 100%  / 13,604
- adaptive_kalman    0.359 / 100%  / 13,608  (candidate, unclamped)
- adaptive_scalenorm 0.370 / 100%  / 13,608  (secondary, exploratory)
- selective_bare     0.355 / 30.9% /  4,765

Paired adaptive - fixed, stress B3+B5: **+0.048 R2 [+0.038,+0.059],
79/80 rows, 40/40 seeds** — clears +0.02 bar (P1 not triggered),
matching Dove's post-hoc forced-rho estimate (+0.0505) on fresh seeds.
B3 amplitude +0.081 (40/40), B5 obs-noise +0.015 (39/40) — P4/P5 not
triggered. Stationary B1+B2: -0.0007 [-0.0021,+0.0007] — no cost
(P2 not triggered; B1 +0.003, B2 -0.005). Mean R on stress 2.19
(B3 2.50, B5 1.88) — adaptation demonstrably engaged (P6 not
triggered). B4 heavy tail +0.034 (P7 not triggered).
**PF-J7's linear N6 was a calibration artefact, not a real limit:**
when rho cannot be clamped to 0, adaptive R rescues linear_ssm
under drift/noise just as it rescued tanh (+0.049 there, +0.048 here).

## Where it still loses
Selective_bare still dominates stress: selective - fixed B3+B5 =
+0.110, 80/80; adaptive - selective = -0.061 [-0.067,-0.055], 0/80,
at ~2.9x selective's MAC (P3 triggered — sole falsifier).
Secondary scale-normalized arm was stronger still (+0.068 vs fixed
stress, 79/80, stationary -0.001) but also loses to selective
(-0.042, 2/80) — exploratory, earns no claim without its own protocol.

## Honest bottom line
Adaptive observation noise is a real, cheap (+4 MAC/step),
stationary-safe partial rescue of fixed Kalman under amplitude drift
and observation-noise stress in BOTH tested classes — PF-J7 tanh,
PF-J8 linear once unclamped. It does not displace selective_bare
freezing, which remains the robust/efficient stress mechanism;
architecture unchanged (Kalman ceiling with adaptive-R variant
preferable, selective niche, NLMS tanh-scoped). Next candidate if
Jessica wants: scale-normalized R as primary, or adaptive+selective
combination — new protocol either way. Harmonic resonance remains
untested (Paper 4 shore).
Supervision: true error every step. MAC proxy, not joules.
Linear clip fraction max 0.56%.

Files: PROTOCOL.md, src/pf_j8.py, src/analyze.py,
results/trials.csv, results/pf_j8_summary.json, results/calibration.json,
results/run_info.json, results/pf_j8_plot.png.
Results pushed at Jessica's yes. Next per team protocol:
Dove audit first, then Gemini; Claude daily brief only.
Nothing publishes beyond the team without Jessica's yes.
