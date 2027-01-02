# PF-J32 — Redesign After PF-J31 Pilot Floor Failure: Disentangling Organised Flow from Local Wiring in Compositional Fixed-World Sequential Reasoning

**Status:** Learnability pilot complete: **PASS at budget 25,000**. Independent code audit of `cee29c6` was GO (0 blockers; AI-only, no human auditor). Calibration and confirmatory test remain sealed. Calibration has not been started.  
**Exploratory label:** Exploratory: code and pilot only, with AI-only audits and no human auditor. Not a conformant pre-registered confirmatory study at this stage.  
**Audit status:** All protocol, pre-code and code audits in this workflow to date are **AI-only, with no human auditor**. Jessica Fox (PI) decides conformance classification.

## Purpose

PF-J32 is a standalone pre-registered redesign drafted after PF-J31's learnability pilot failed Step 2 (all four primary arms scored below the `0.20` pooled held-out floor at depths `4–6` at the `10,000`-step budget selected by Step 1 at `lr = 1e-3, wd = 1e-4`). Under the strict firewall (PF-J31 Protocol §3 and PI instruction), no PF-J31 results files or post-pilot README were opened, and no per-arm pilot numbers were used to drive this redesign.

PF-J32 retains the scientific question and five-arm design of PF-J31 (`F_dir` vs primary controls `L_sym, L_ring, S`, plus secondary bridge `F_mod`; exact `20,768` parameters and identical counted inference MACs across all five arms) while fixing the pilot floor-failure mechanism and process findings:
1. **Drop `10,000` steps; test `{25,000; 50,000}` steps** with **sequential joint Step 1 + Step 2 budget selection** (smallest budget passing both Step 1 and Step 2; never compares arms).
2. **Raise Step 1 `val_d3_sys` bar** to `>= 0.70` (at least one primary arm) and `>= 0.35` (all four primary arms).
3. **Raise fixed pilot learning rate** to `lr = 3e-3, wd = 1e-4` (interior point of the widened calibration grid).
4. **Incorporate PF-J31 pre-code audit notes (N1, N3–N6) and process fixes:** explicit undirected-neighbourhood/path-length disclosure for `F_dir` vs `L_sym`, pinned `S` and `F_mod` wiring algorithms, pinned source commits, stage-appropriate deviation logging and standalone `analyze.py` rerun policy, pre-pilot static checks restricted to seed `24001` only (never `tag = 13`), and a mandatory **independent code audit (GO/NO-GO)** before running the pilot.

## Reserved Fresh Seeds

- **`STREAM_BASE`:** `2610000` (RNG envelope `5,010,101 .. 5,035,099`, verified collision-free against `origin/main` at `6260184` / `00572514`).
- **Pilot (`5` seeds):** `24001–24005` — used in the authorised learnability pilot.
- **Calibration (`10` seeds):** `24101–24110` — untouched.
- **Confirmatory test (`n = 50` seeds):** `24201–24250` — untouched.

## Contents

- `PROTOCOL.md` — Pre-registration protocol (revision 1). Byte-unchanged from the protocol-only commit.
- `SEED_CHECK.md` — Repository-wide seed and `STREAM_BASE` collision check. Byte-unchanged from the protocol-only commit.
- `README.md` — This overview.
- `src/pf_j32.py` — Five-arm implementation, seed/tag firewall, sequential pilot gates, and `--stage static-masks`. Unchanged from code commit `cee29c6`.
- `src/analyze.py` — Standalone pure-read pilot analysis. Does not import `src/pf_j32.py`. Unchanged from code commit `cee29c6`.
- `results/` — Learnability-pilot outputs (seeds `24001–24005`).

`PROTOCOL.md` and `SEED_CHECK.md` still carry some pre-push draft phrasing, left byte-unchanged as required: `PROTOCOL.md` line 8 (`Proposed target folder (upon PI approval to push)`), `PROTOCOL.md` line 11 (`Pre-registration protocol draft only. Nothing in this document authorises code, a commit, a push, a pilot, calibration, a test, or any seed generation.`), and `SEED_CHECK.md` line 9 (`PF-J32 Proposed Fresh Ranges`).

## Implementation notes

- Source pins: task/world/training/readout conventions from `pf-j30-compositional-fixed-world/src/pf_j30.py` at `807089b9d96d8098274941a64d6f57015a7dc98b`; `S` / `F_mod` mask wiring and standalone-analysis isolation from `pf-j31-locality-vs-flow/src/pf_j31.py` at `6260184386017925bf27b35c3cbba02361de1a2c`, with `STREAM_BASE = 2610000`.
- RNG: `np.random.default_rng(2610000 + seed * 100 + tag)`. Pilot-stage firewall assert-refuses calibration seeds `24101–24110`, test seeds `24201–24250`, and reserved/confirmatory tags (`4, 8, 15, 18–23, 99`, plus `13` until a Step 1 pass, plus `20–22`).
- Pilot: fixed `lr = 3e-3`, `wd = 1e-4`. Train `25,000` first. Train `50,000` from scratch from the same initialisation and the same `tag = 6` data-order prefix only if `25,000` fails Step 1 or Step 2. Step 1: at least one primary arm `>= 0.70` and each primary arm `>= 0.35` on pooled `val_d3_sys`. `tag = 13` is instantiated only for a budget that passed Step 1. Step 2 fails iff all four primary arms `< 0.20` pooled on held-out depths `4–6`. Select the smallest budget passing both; otherwise stop for redesign. No arm comparison in gating.
- Held-out generator shared by `tag = 13` and `tag = 20`: depths `4, 5, 6` in order, without replacement from sorted lists, all queries before candidate sets within each depth (PF-J30/PF-J31 convention; audit note NB2). `tag = 20` remains hard-refused in this pre-pilot code.
- Zero-fan-in rule: if any `F_mod` unit has `in_degree(i) == 0`, row `i` of `W` stays zero, no RNG draws are consumed for that row, and no exception is raised.
- `--stage static-masks` is restricted to seed `24001` only. `--stage calibrate` and `--stage test` raise. `--stage` is required so a bare invocation cannot start the pilot.
- Deviation logging writes `results/pilot_summary.json["execution_deviations"]`, `results/pilot_run_info.json["execution_deviations"]`, and this README, per protocol §9.
- This code implements the learnability-pilot stage only. Calibration and confirmatory-test stages are hard-disabled pending later PI approval.

## Pre-pilot check

`--stage static-masks` was run on seed `24001` only after the code was written and before the code commit. It built `F_dir` / `L_sym` / `L_ring` / `S` / `F_mod` masks, verified `nnz = 3,072`, `k_in = k_out = 12` and `0` self-loops on the four primary arms, `L_sym` / `L_ring` symmetry, `F_mod` organised-flow support, parameter count `20,768`, and the zero-fan-in init path. It instantiated tags `2` (`F_mod` mask), `3` (`S` rewiring) and `5` (synthetic zero-fan-in `F_mod` init) on seed `24001` only. It refused seeds `24002–24005` for this pre-pilot check, refused calibration/test seeds, and refused `tag = 13`. No worlds, queries, training, calibration seeds, or test seeds were generated.

Command: `python3 src/pf_j32.py --stage static-masks --seed 24001`

Result: `pass: true`, `seeds: [24001]`, `tag13_generated: false`, `worlds_generated: false`, `queries_generated: false`, `training_ran: false`. All recorded checks were `ok: true`. A follow-up invocation with `--seed 24002` raised `ForbiddenSeed` and instantiated no stream.

Audit-only execution: the independent code audit ran an end-to-end smoke test of a /tmp copy of the code with non-study scratch seeds 90001-90002, scratch STREAM_BASE 1000 and tiny budgets (20/40 steps), outside the repo; no study seed or stream was used.

## Learnability pilot (seeds 24001–24005)

Command: `python3 src/pf_j32.py --stage pilot --workers 4`, then standalone `python3 src/analyze.py --stage pilot` once.

- Fixed setting: `lr = 3e-3`, `wd = 1e-4`.
- Trained budgets: `25,000` only (`25` runs = `5` arms × `5` seeds; `625,000` arm-steps). Budget `50,000` was not trained.
- Step 1 at `25,000`: **PASS** (at least one primary arm `>= 0.70` and each primary arm `>= 0.35` on pooled `val_d3_sys`, `2,560` queries).
- `tag = 13` was generated after that Step 1 pass. Step 2 at `25,000`: **PASS** (floor fails iff all four primary arms `< 0.20` pooled on depths `4–6`).
- Selected budget: **`25,000`**. Pilot outcome: **PASS**.
- Non-finite runs: `0`.
- Wall clock: training/gating `779.1 s`; floor check `2.9 s`; diagnostics `4.7 s`; stage `786.4 s` (`2027-01-02T00:43:32Z` to `2027-01-02T00:56:38Z`).
- Deviations: **None**.
- Calibration seeds `24101–24110` and test seeds `24201–24250` were not touched. `tag = 20` was not generated.

Per-arm pilot numbers are recorded in `results/` for the gate record only. They are not used to compare arms and may never be used to redesign PF-J32 or any successor study.

## Governance

Do not start calibration or the confirmatory test, or touch calibration/test seeds, without Jessica Fox's explicit yes at each remaining gate: calibration → confirmatory test.
