# PF-J3 — Does surprise timing beat the standard selective-update baselines?

Shared credit: Jessica Fox (directing), Grok/Dove (science), Muse, Gemini (film),
ChatGPT/Ananta (audit), Claude (PF-J3 auditor).
Honest line: serious testable question, never proven.
Protocol approved by Jessica 2026-12-27 and committed to GitHub **before** any
test seed ran: commit `ad4c77c197609b0b5360a7dacb5f5953a4cae548`
(`pf-j3-standard-baselines/PROTOCOL.md`). Results pushed 2026-12-27 at Jessica's approval.

## Verdict: J1 triggered — the claim narrows, exactly as pre-registered

**Primary outcome (one, pre-registered): FAILED.**
D surprise − best(E/F/G) = **−0.023 R²** [−0.025, −0.021], 0/40 seeds,
pooled V1–V4. Best standard baseline was **E fixed-threshold** (0.687),
ahead of D surprise (0.664), G set-membership (0.631), F periodic (0.553).

So surprise timing is **not special** against the standard baselines. Per J1,
the honest claim becomes: *error-gated selective updating at ~26% of steps
beats continuous updating in this harness* (D 0.664 and E 0.687 vs B
continuous 0.608 — selective updaters exceeded, not merely matched, the
ceiling), and the reference architecture should be built on the cheapest
surviving mechanism — here a plain fixed error threshold, no EMA needed.

Note the budget: D's update rate on these fresh families was 25.7% pooled
(calibration 26.0%), not PF-J2's 21.9%. Baselines were matched to D's actual
rate via calibration seeds 401–410 (θ=0.526 → E 26.1% on test; δ=0.483 →
G 25.2%; k=4 → F 25.0%). Rate-matched diagnostics agree: E_rm (exact D
count, top-|e|) still beat D by +0.013 [0.011, 0.014], 40/40 — so E's win is
not "it updated more." Per benchmark, E's natural rate drifted (V2 Lorenz
only 15.5% updates yet R² 0.820 vs D 0.797 at 22.6%; V4 32.3%), which is
itself informative: a fixed absolute threshold spends updates where absolute
error is large; EMA-normalised surprise spends them relative to recent error.

## Falsifiers

- **J1 TRIGGERED** — D − best(E/F/G) = −0.023 ≤ 0.01. Claim narrows as above.
- **J2 not triggered** — periodic does not match D: D−F = +0.111 [0.109, 0.114], 40/40.
  Regular timing alone is not enough; an error signal matters.
- **J3 not triggered** — PF-J2 replicates strongly on fresh seeds/families:
  D−C = +0.118 [0.112, 0.123], 40/40.
- **J4 not triggered** — alignment matters: D−H = +0.110 [0.104, 0.116], 40/40.
- **J5 not triggered** — B−D = −0.057; near-full framing survives and then some
  (D = 109% of continuous R² at 25.7% of updates — beside the V5 boundary below).

## V5 heavy-tail boundary — reported always, beside any efficiency number

D again fails under heavy tails: R² −0.080, losing to C random (−0.011,
CI includes 0), E (−0.130), F (−0.092), G (−0.103), B (−0.178), all but C
decisively. Caveat: E/G updated ~37–38% on V5 vs D's 19.2% (rate drift), but
rate-matched E_rm was worst of all (−0.147) — top-|e| timing chases outliers.
The boundary stands in every summary.

## Accounting

MAC/step (V1–V4, gate cost included): B continuous 30,361; D 8,964;
E 9,074; F 8,762; G 19,711 (its normalised-error gate needs Px every step —
set-membership is not cheap in this form); C/H 8,960.
**The gate saves update compute, not supervision** — the error signal is
computed every step for D/E/G. Secondary: retention D/E −0.062 vs B −0.101,
G +0.078; recovery D slowest of the selective rules (279 steps vs E 234,
F 192) — no recovery advantage, consistent with PF-J2's falsified P5;
energy/success E 57.3, D 58.7, B 57.0.

## What survived, what didn't

Survived: error-gated selective updating ≫ random/periodic/shuffled timing
(+0.11), replicates on Mackey–Glass, Lorenz, regime-switching AR and
chirp+drift; selective > continuous here. Didn't: EMA-normalised *surprise*
as the special signal — a fixed absolute threshold beat it on every seed.
Ananta's next step stands: build the reference architecture only from what
survived — currently fixed-threshold error gating, with the heavy-tail
boundary and label-cost caveat attached. Claude audit of committed code and
Dove ledger review still to come (another AI is not independent human
replication — labelled as such).

## Files
- `PROTOCOL.md` — approved protocol (committed pre-run, hash above)
- `src/pf_j3.py` — calibration-then-test harness (knobs frozen to
  `results/calibration.json` before test seeds 301–340 ran once)
- `src/analyze.py`, `results/trials.csv` (2,200 rows),
  `results/pf_j3_summary.json`, `results/pf_j3_plot.png`
