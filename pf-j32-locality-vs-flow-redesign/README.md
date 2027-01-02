# PF-J32 — Redesign After PF-J31 Pilot Floor Failure: Disentangling Organised Flow from Local Wiring in Compositional Fixed-World Sequential Reasoning

**Status:** Protocol (revision 1): pre-code; pushed with Jessica's explicit yes (protocol only); no code, no seeds generated, no run.  
**Audit status:** All protocol, pre-code and code audits in this workflow to date are **AI-only, with no human auditor**. Jessica Fox (PI) decides conformance classification.

## Purpose

PF-J32 is a standalone pre-registered redesign drafted after PF-J31's learnability pilot failed Step 2 (all four primary arms scored below the `0.20` pooled held-out floor at depths `4–6` at the `10,000`-step budget selected by Step 1 at `lr = 1e-3, wd = 1e-4`). Under the strict firewall (PF-J31 Protocol §3 and PI instruction), no PF-J31 results files or post-pilot README were opened, and no per-arm pilot numbers were used to drive this redesign.

PF-J32 retains the scientific question and five-arm design of PF-J31 (`F_dir` vs primary controls `L_sym, L_ring, S`, plus secondary bridge `F_mod`; exact `20,768` parameters and identical counted inference MACs across all five arms) while fixing the pilot floor-failure mechanism and process findings:
1. **Drop `10,000` steps; test `{25,000; 50,000}` steps** with **sequential joint Step 1 + Step 2 budget selection** (smallest budget passing both Step 1 and Step 2; never compares arms).
2. **Raise Step 1 `val_d3_sys` bar** to `>= 0.70` (at least one primary arm) and `>= 0.35` (all four primary arms).
3. **Raise fixed pilot learning rate** to `lr = 3e-3, wd = 1e-4` (interior point of the widened calibration grid).
4. **Incorporate PF-J31 pre-code audit notes (N1, N3–N6) and process fixes:** explicit undirected-neighbourhood/path-length disclosure for `F_dir` vs `L_sym`, pinned `S` and `F_mod` wiring algorithms, pinned source commits, stage-appropriate deviation logging and standalone `analyze.py` rerun policy, pre-pilot static checks restricted to seed `24001` only (never `tag = 13`), and a mandatory **independent code audit (GO/NO-GO)** before running the pilot.

## Reserved Fresh Seeds (Untouched)

- **`STREAM_BASE`:** `2610000` (RNG envelope `5,010,101 .. 5,035,099`, verified collision-free against `origin/main` at `6260184` / `00572514`).
- **Pilot (`5` seeds):** `24001–24005`
- **Calibration (`10` seeds):** `24101–24110`
- **Confirmatory test (`n = 50` seeds):** `24201–24250`

## Contents (Local Draft Only)

- `PROTOCOL.md` — Pre-registration protocol (revision 1).
- `README.md` — This overview.
- `SEED_CHECK.md` — Repository-wide seed and `STREAM_BASE` collision check.
- `AUDIT.md` — Self-audit report (AI-only, no human auditor) and firewall file-read log.

## Governance

Do not commit, push, write code, generate seeds, or run any stage without Jessica Fox's explicit yes at each gate: protocol freeze → pre-code audit → code → independent code audit → pilot → calibration → confirmatory test.
