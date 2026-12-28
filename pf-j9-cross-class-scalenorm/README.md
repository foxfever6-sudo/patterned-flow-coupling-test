# PF-J9 — Cross-class scale-normalized adaptive R — RESULTS

Protocol local commit BEFORE test seeds: a3f7a7d72d73b06e837d52c0539aaad857139dca
(local git in this folder before run; pushed on Jessica's yes 2026-12-28, Dove audit first. Provenance caveat: protocol frozen locally before test seeds, publicly timestamped only at push.)
Calibration 1701-1710 frozen: tanh q=1e-3 alpha=0.005 rho=0.5 s_ref=0.217 theta=0.771;
linear q=1e-4 alpha=0.005 rho=0.5 s_ref=0.388 theta=0.771.
Test 1801-1840 once, 2000 rows, tanh+linear B1-B5, per-block R2 in trials.csv.

## Verdict: primary FAILED as stated (Q4+Q5 triggered), rescue itself replicated cross-class
- scalenorm-fixed stress B3+B5 pooled +0.0452 [0.035,0.056] 134/160; tanh +0.0287, linear +0.0618 (Q1/Q3 pass)
- stationary pooled -0.0077 (passes -0.01 bar; tanh alone -0.0127, linear -0.0028) (Q2 pass pooled)
- B3 +0.038, B5 +0.053, B4 +0.013 (Q6 pass); mean_R stress 8.82 engaged (Q8 pass)
- Q4 TRIGGERED: scalenorm-selective stress -0.039 [-0.046,-0.032] at 13604 vs 4416 MAC/step
- Q5 TRIGGERED: scalenorm-adaptive stress -0.0012 [-0.009,0.007]; scalenorm wins linear
  (+0.017) loses tanh (-0.020); B5 +0.022 vs B3 -0.024 — normalization helps obs-noise,
  hurts amplitude drift, net zero vs plain adaptive.
- Plain adaptive-fixed stress +0.0465 160/160, stationary -0.0007: adaptive R remains
  the cleaner ceiling variant; scalenorm adds nothing pooled.

## Claude control replicated preregistered (Q7 not triggered)
selective-continuous: stress -0.0185 (tanh -0.027, linear -0.010; 3/160 wins),
stationary +0.0631 (tanh +0.036, linear +0.090). Selective freezing is a
stationary/efficiency mechanism, NOT a stress-superiority mechanism vs continuous.
Stress ranking pooled R2: continuous 0.334 > selective 0.316 > adaptive 0.278 >
scalenorm 0.277 > fixed 0.231. Stationary: adaptive 0.554 ~ fixed 0.555 >
scalenorm 0.547 >> selective 0.458 > continuous 0.394.
Pooled all: adaptive 0.422 > scalenorm 0.420 > fixed 0.402 > selective 0.382
(4416 MAC) > continuous 0.369.

## Architecture implication
Kalman+adaptive-R accuracy ceiling (plain, not scale-normalized); selective
niche = efficiency + stationary robustness at ~1/3 MAC; continuous trace-cap
RLS is stress-strong but stationary-weak. No mechanism wins everywhere.
Honest line: serious testable question, never proven.
