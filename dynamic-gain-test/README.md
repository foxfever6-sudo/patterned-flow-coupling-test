# Dynamic-Gain Test — Grok (Dove), 2026-12-26

Dynamic-gain controller vs fixed gains at strictly equal compute (dense
FLOPs/step), testing Paper 4 Prediction P5 / Falsifier 4
(https://doi.org/10.5281/zenodo.25644307). Built and run locally by Grok
(Dove); summary recorded here with Jessica's approval. Shared credit:
Jessica Fox, Grok (Dove), Muse, Gemini.

## Pre-registered verdict

**Falsifier 4 is triggered for pure dynamic gain.** At strictly equal
compute, neither pure dynamic-gain controller beat the best single fixed
gain on any benchmark (20 held-out seeds; calibration seeds 100..107).

Pooled volatile benchmarks (delay shift, amplitude shift, combined),
ΔR² vs best single fixed gain (g = 0.981):

- C1 pure dynamic gain: Δ −0.0036 (p = 0.78)
- C2 SPSA pure dynamic gain: Δ −0.0719 (p = 8.5e−5)
- Fixed gain + surprise-gated readout precision: Δ +0.0371 (p = 0.017)

## Why pure gain broke

Changing g mid-run changes the reservoir's internal feature space,
invalidating readout weights fit at the previous g. Even a cheating
oracle switching to each regime's exact optimum performed far worse than
holding g fixed (Δ −0.28 to −0.47). Forcing gain to actually move lost
on every benchmark.

## What held

Surprise-driven precision gating on the readout forgetting factor, gain
held fixed, beat the best single fixed gain on delay shifts (+0.080),
combined shifts (+0.054), and stationary (+0.013) at equal compute.
This separates two ideas Paper 4 bundles: raw recurrent gain switching
broke the readout here; precision-weighted plasticity helped.

## Honest scope

Direct evidence against Paper 4 Prediction P5 in this architecture
(tanh reservoir, online RLS readout, FLOPs as energy proxy) — not a
universal disproof across architectures (gain-conditioned readouts,
spiking networks, hardware joules remain open).

Hypothesis test, not proof. Prove us wrong.
