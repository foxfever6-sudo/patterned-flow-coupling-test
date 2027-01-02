# PF-J32 — Redesign After PF-J31 Pilot Floor Failure: Disentangling Organised Flow from Local Wiring in Compositional Fixed-World Sequential Reasoning

**Status:** Calibration-stage code written (pre-calibration, pre-audit). The learnability pilot passed at budget `25,000`. Calibration has not been run. Confirmatory test remains sealed.  
**Exploratory label:** Exploratory: AI-only audits, no human auditor. Not a conformant pre-registered confirmatory study at this stage.  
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
- **Calibration (`10` seeds):** `24101–24110` — untouched. Calibration-stage code is written; calibration has not been run.
- **Confirmatory test (`n = 50` seeds):** `24201–24250` — untouched.

## Contents

- `PROTOCOL.md` — Pre-registration protocol (revision 1). Byte-unchanged from the protocol-only commit.
- `SEED_CHECK.md` — Repository-wide seed and `STREAM_BASE` collision check. Byte-unchanged from the protocol-only commit.
- `README.md` — This overview.
- `src/pf_j32.py` — Five-arm implementation, seed/tag firewall, pilot, calibration, and freeze. `--stage test` remains hard-disabled.
- `src/analyze.py` — Standalone analysis for `--stage pilot|calibration|freeze`. Does not import `src/pf_j32.py`. Verifies stage cache-manifest SHA-256s before reading scores.
- `results/` — Learnability-pilot outputs (seeds `24001–24005`). Unchanged by this calibration-code commit.

`PROTOCOL.md` and `SEED_CHECK.md` still carry some pre-push draft phrasing, left byte-unchanged as required: `PROTOCOL.md` line 8 (`Proposed target folder (upon PI approval to push)`), `PROTOCOL.md` line 11 (`Pre-registration protocol draft only. Nothing in this document authorises code, a commit, a push, a pilot, calibration, a test, or any seed generation.`), and `SEED_CHECK.md` line 9 (`PF-J32 Proposed Fresh Ranges`).

## Implementation notes

- Source pins: task/world/training/readout conventions from `pf-j30-compositional-fixed-world/src/pf_j30.py` at `807089b9d96d8098274941a64d6f57015a7dc98b`; `S` / `F_mod` mask wiring and standalone-analysis isolation from `pf-j31-locality-vs-flow/src/pf_j31.py` at `6260184386017925bf27b35c3cbba02361de1a2c`, with `STREAM_BASE = 2610000`.
- RNG: `np.random.default_rng(2610000 + seed * 100 + tag)`. Test seeds `24201–24250` and tags `8, 15, 20, 21, 22` stay refused. Calibration seeds `24101–24110` are allowed only inside `--stage calibrate`.
- Pilot: fixed `lr = 3e-3`, `wd = 1e-4`. Sequential joint Step 1 + Step 2 on `{25,000; 50,000}`. Selected budget `25,000`.
- Calibration (coded, not run): budget read from `results/pilot_summary.json` and asserted `== 25000`. Grid `lr ∈ {3e-4, 1e-3, 3e-3, 1e-2, 2e-2, 3e-2}` × `wd ∈ {0, 1e-4, 1e-3}` = `18` trials × `5` arms × `10` seeds = `900` runs. Objective: mean `val_d3_sys` over seeds `24101–24110`; ties lower `lr`, then lower `wd`. Edge selections (`lr ∈ {3e-4, 3e-2}` or `wd ∈ {0, 1e-3}`) are flagged with the runner-up interior point and validation gap. Non-finite runs score `0` and are never rerun. Structural invariants on seed `24101`. No depth `4–6` generation on calibration seeds. Resume skips completed score rows and evaluates existing checkpoints without retraining; any resume is logged as a deviation. `--stage freeze` writes `results/freeze.json` and generates no `tag = 20` query.
- Calibration tags, when calibration is later authorised: `1, 2, 3, 5, 6, 7, 9, 10, 11, 12, 14, 16, 17`. Tags `4, 8, 13, 15, 18–23, 99` remain refused on calibration seeds. Tag `21` is a confirmatory bootstrap stream referenced at seed `24101` and is not instantiated during calibration.
- Zero-fan-in rule: if any `F_mod` unit has `in_degree(i) == 0`, row `i` of `W` stays zero, no RNG draws are consumed for that row, and no exception is raised. No guard aborts a run.
- `--stage test` raises. `--stage static-masks` remains restricted to seed `24001`.
- Deviation logging for calibration writes `results/calibration.json["execution_deviations"]`, `results/calibration_run_info.json["execution_deviations"]`, and this README, per protocol §9.
- Calibration analysis and freeze must run on the same VM that produced the calibration checkpoints, with `/tmp/pf_j32_ckpts` (or `PF_J32_CKPT`) intact. The calibration cache manifest hashes those checkpoint files; a missing or moved checkpoint directory fails SHA-256 verification.
- The calibration cache manifest hashes only immutable stage inputs (`calibration_scores.csv`, `calibration_diagnostics.json`, `calibration_runner.json`, `seed24101_invariants.json`, grid/selected CSVs, and `cal_*.pt` checkpoints). `calibration.json` and `calibration_run_info.json` are rewritten by standalone analysis and are not hashed.

## Pre-pilot check

`--stage static-masks` was run on seed `24001` only after the code was written and before the code commit. Result: `pass: true`. Tags instantiated: `2`, `3`, `5` on seed `24001` only.

Audit-only execution: the independent code audit ran an end-to-end smoke test of a /tmp copy of the code with non-study scratch seeds 90001-90002, scratch STREAM_BASE 1000 and tiny budgets (20/40 steps), outside the repo; no study seed or stream was used.

## Learnability pilot (seeds 24001–24005)

Command: `python3 src/pf_j32.py --stage pilot --workers 4`, then standalone `python3 src/analyze.py --stage pilot` once.

- Fixed setting: `lr = 3e-3`, `wd = 1e-4`.
- Trained budgets: `25,000` only (`25` runs = `5` arms × `5` seeds; `625,000` arm-steps). Budget `50,000` was not trained.
- Step 1 at `25,000`: **PASS**. `tag = 13` was generated after that Step 1 pass. Step 2 at `25,000`: **PASS**.
- Selected budget: **`25,000`**. Pilot outcome: **PASS**.
- Non-finite runs: `0`.
- Wall clock: stage `786.4 s`.
- Deviations: **None**.
- Calibration seeds `24101–24110` and test seeds `24201–24250` were not touched during the pilot. `tag = 20` was not generated.

Per-arm pilot numbers are recorded in `results/` for the gate record only. They are not used to compare arms and may never be used to redesign PF-J32 or any successor study.

## Calibration stage (coded, not run)

This commit writes calibration and freeze code only, including the B1/B2 re-audit fixes. `--stage calibrate` has not been executed. No calibration seed or stream has been instantiated. Calibration deviations: **None**.

An independent re-audit of this calibration-stage code is required before any calibration run.

## Governance

Do not run calibration, start the confirmatory test, or touch test seeds without Jessica Fox's explicit yes at each remaining gate: independent calibration-code audit → calibration → confirmatory test.
