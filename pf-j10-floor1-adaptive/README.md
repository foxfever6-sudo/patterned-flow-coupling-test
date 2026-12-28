# PF-J10 — Floor-1 scale-normalized adaptive R — RESULTS

Protocol separate local commit BEFORE test seeds: a2535c5e9fc0d114169eb3b19b1a617db1880399
(local git in this folder; pushed at Jessica's yes 2026-12-28. Provenance caveat: protocol frozen locally before test seeds, publicly timestamped only at push; code committed with results.)
Calibration 1901-1910 frozen: tanh q=1e-3 alpha=0.005 rho=0.5 s_ref=0.220 theta=0.771;
linear q=1e-4 alpha=0.005 rho=0.5 s_ref=0.379 theta=0.771.
Test 2001-2040 once, 2400 rows (6 arms), tanh+linear B1-B5, per-block R2 in trials.csv.

## Verdict: primary FAILED as stated (R7 triggered) — floor1 beats slope/plain, but not selective pooled stress
- floor1-slope pooled stress +0.0008 [0.0002,0.0013] seedCI [0.0003,0.0012] 83/160 (R1 pass, tiny; tanh -0.0015, linear +0.0031)
- floor1-plain adaptive pooled stress +0.0089 [0.004,0.0138] 121/160 (R2 pass); equal-block stress +0.0331; post-shock +0.1235 (R9 pass)
- floor1-slope equal-block stress +0.0021 (R3 pass); post-shock +0.0003
- floor1-fixed stress +0.0597 150/160, tanh +0.0551 linear +0.0644 (R5 pass); stationary -0.0035 (R4 pass); B4 +0.0332 (R6 pass); mean_R stress 8.77 (R8 pass)
- R7 TRIGGERED: floor1-selective pooled stress -0.030 [-0.036,-0.024] at 13601 vs 4407 MAC/step — still redundant vs selective niche on variance-weighted pooled stress (though floor1 equal-block stress +0.1405 and post-shock +0.256 vs selective)
- Slope control itself: slope-plain stress +0.0081, stationary -0.0115 vs fixed. So most of floor1's gain over plain is stronger damping slope (1/s_ref), floor/intercept adds only +0.0008 pooled stress but rescues stationary cost (floor1-slope stationary +0.0078).
- Plain adaptive-fixed stress +0.0509 160/160, stationary +0.0001 (replicates).
- Selective-continuous: stress -0.0199 0/160, stationary +0.0598 (Claude narrowing replicates again).

Stress pooled R2: continuous 0.327 > selective 0.307 > floor1 0.2775 > slope 0.2767 > plain 0.2686 > fixed 0.2177.
Equal-block stress: floor1 0.4571 > slope 0.4551 > continuous 0.4323 > plain 0.4240 > fixed 0.3877 > selective 0.3167.
Post-shock (B3+B5 block4): floor1 0.5814 ~ slope 0.5811 > plain 0.4579 > continuous 0.4536 > fixed 0.3714 > selective 0.3254.
All-bench pooled: floor1 0.4159 > plain 0.4121 > slope 0.4118 > fixed 0.3868 > selective 0.3698 > continuous 0.3598.
Stationary: plain 0.5510 ~ fixed 0.5508 > floor1 0.5473 > slope 0.5395 >> selective 0.4571 > continuous 0.3973.

## Architecture implication
Floor1 is now the best continuous Kalman variant pooled/equal-block/post-shock, but margin over slope-matched is tiny pooled (+0.0008) and negative in tanh; honest claim = stronger slope does most work, floor buys stationary safety. Selective niche (efficiency, variance-weighted stress) and continuous trace-cap stress strength unchanged. No mechanism wins everywhere.
Honest line: serious testable question, never proven.
