# PF-J31 — Disentangling Organised Flow from Local Wiring in Compositional Fixed-World Sequential Reasoning

**Status:** Protocol only — pre-code, not run. `PROTOCOL.md` (revision 1) is drafted for pre-code audit and Jessica Fox's explicit approval. **No code has been written, no seeds have been generated, and no pilot, calibration or confirmatory run has been executed.**

## Purpose

PF-J31 is a standalone pre-registered follow-up designed to resolve the ambiguity left by PF-J30 (`807089b`, Paper 18 DOI `10.5281/zenodo.25880539`), whose confirmatory verdict was **INCONCLUSIVE (middle zone)** and in which the symmetric local ring-lattice control `L` (no organised flow) beat the organised-flow arm `F` on held-out depth `4–6` accuracy (`L = 0.314142` vs `F = 0.302858`, `Delta_L = −0.011283`).

PF-J31 promotes local wiring controls to the **primary** comparison and matches degree and locality strictly:
- **`F_dir` (PRIMARY):** directed local ring-flow (`32 × 8` stages, `4` intra-stage + `8` forward edges, exact `k_in = k_out = 12`, `nnz(W) = 3,072`).
- **`L_sym` (PRIMARY control):** stage- and distance-matched symmetric local ring (same `4` intra-stage + `4` forward + `4` backward edges, exact `k_in = k_out = 12`, `nnz(W) = 3,072`, zero net flow).
- **`L_ring` (PRIMARY control):** uniform symmetric ring lattice (`d ∈ 1..6`, exact `k_in = k_out = 12`, `nnz(W) = 3,072`, zero net flow).
- **`S` (PRIMARY control):** degree-matched global shuffle of `F_dir` (`30,720` swaps, exact `k_in = k_out = 12`, `nnz(W) = 3,072`).
- **`F_mod` (SECONDARY bridge arm):** PF-J30's 8-module acyclic organised flow scaled to `nnz(W) = 3,072`.

All five arms have exact `20,768` parameters and identical counted inference MACs at every depth `1–6`.

## Reserved Fresh Seeds (Untouched)

- **`STREAM_BASE`:** `2510000` (RNG envelope `4,810,101 .. 4,835,099`, verified collision-free against `origin/main` at `b76049d`).
- **Pilot (`5` seeds):** `23001–23005`
- **Calibration (`10` seeds):** `23101–23110`
- **Confirmatory test (`n = 50` seeds):** `23201–23250`

## Contents

- `PROTOCOL.md` — Frozen pre-registration protocol (revision 1, pre-code).

## Governance

Do not write code, generate seeds, or run any stage without: (1) a passing read-only pre-code audit, and (2) Jessica Fox's explicit yes for each stage (pilot → calibration → confirmatory test).
