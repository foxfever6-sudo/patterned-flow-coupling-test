"""PF-J28 calibration analysis and freeze writer.

Reads results/calibration_scores.csv, applies the frozen selection/tie-break
rule, estimates between-seed SDs on training-depth validation, recomputes the
power/sensitivity check, and writes calibration freeze artifacts.

The confirmatory test analysis is present and hard-disabled.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import platform
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import pf_j28 as p

BASE = p.BASE
RES = p.RES
ARMS = p.ARMS
CAL_SEEDS = p.CAL_SEEDS
TEST_SEEDS = p.TEST_SEEDS


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _norm_ppf(prob: float) -> float:
    # Acklam inverse-normal approximation.
    if not (0.0 < prob < 1.0):
        raise ValueError(prob)
    a = [
        -3.969683028665376e01,
        2.209460984245205e02,
        -2.759285104469687e02,
        1.383577518672690e02,
        -3.066479806614716e01,
        2.506628277459239e00,
    ]
    b = [
        -5.447609879822406e01,
        1.615858368580409e02,
        -1.556989798598866e02,
        6.680131188771972e01,
        -1.328068155288572e01,
    ]
    c = [
        -7.784894002430293e-03,
        -3.223964580411365e-01,
        -2.400758277161838e00,
        -2.549732539343734e00,
        4.374664141464968e00,
        2.938163982698783e00,
    ]
    d = [
        7.784695709041462e-03,
        3.224671290700398e-01,
        2.445134137142996e00,
        3.754408661907416e00,
    ]
    plow = 0.02425
    phigh = 1 - plow
    if prob < plow:
        q = math.sqrt(-2 * math.log(prob))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / (
            (((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1
        )
    if prob > phigh:
        q = math.sqrt(-2 * math.log(1 - prob))
        return -(
            (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5])
            / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
        )
    q = prob - 0.5
    r = q * q
    return (
        (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q
        / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)
    )


def paired_power_onesided(d_z: float, n: int = 40, alpha: float = 0.025) -> float:
    """Normal approximation matching the protocol's n=40 / d_z=0.55 design figure."""
    z_a = _norm_ppf(1.0 - alpha)
    return 1.0 - _norm_cdf(z_a - d_z * math.sqrt(n))


def sample_sd(xs) -> float:
    arr = np.asarray(xs, dtype=np.float64)
    if arr.size < 2:
        return float("nan")
    return float(arr.std(ddof=1))


def load_scores(path: str) -> list[dict]:
    rows = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            rows.append(
                {
                    "arm": row["arm"],
                    "seed": int(row["seed"]),
                    "lr": float(row["lr"]),
                    "wd": float(row["wd"]),
                    "trial_index": int(row["trial_index"]),
                    "val_acc": float(row["val_acc"]) if row["val_acc"] not in ("", "nan") else float("nan"),
                    "val_correct": int(float(row["val_correct"])) if row["val_correct"] else 0,
                    "val_n": int(float(row["val_n"])) if row["val_n"] else 0,
                    "ok": str(row["ok"]).lower() in ("true", "1"),
                    "reason": row.get("reason", ""),
                    "seconds": float(row["seconds"]) if row["seconds"] else float("nan"),
                    "n_params": int(float(row["n_params"])) if row["n_params"] else 0,
                    "init_rng_id": int(row["init_rng_id"]) if row["init_rng_id"] else None,
                    "train_rng_id": int(row["train_rng_id"]) if row["train_rng_id"] else None,
                    "val_rng_id": int(row["val_rng_id"]) if row["val_rng_id"] else None,
                    "last_loss": float(row["last_loss"]) if row["last_loss"] not in ("", None) else float("nan"),
                }
            )
    return rows


def select_hyperparameters(rows: list[dict]) -> dict:
    configs = p.grid_configs()
    selected = {}
    for arm in ARMS:
        scored = []
        for t_i, (lr, wd) in enumerate(configs):
            accs = []
            for seed in CAL_SEEDS:
                match = [
                    r
                    for r in rows
                    if r["arm"] == arm and r["seed"] == seed and r["lr"] == lr and r["wd"] == wd
                ]
                if len(match) != 1:
                    raise RuntimeError(f"missing/duplicate score {arm} seed={seed} lr={lr} wd={wd}")
                if not match[0]["ok"] or not math.isfinite(match[0]["val_acc"]):
                    raise RuntimeError(f"non-finite calibration run {arm} {seed} {lr} {wd}")
                accs.append(match[0]["val_acc"])
            mean_acc = float(np.mean(accs))
            scored.append(
                {
                    "trial_index": t_i,
                    "lr": lr,
                    "wd": wd,
                    "mean_val_acc": mean_acc,
                    "per_seed_val_acc": {str(s): a for s, a in zip(CAL_SEEDS, accs)},
                    "sd_val_acc": sample_sd(accs),
                }
            )
        # Max mean val acc; ties -> lower lr, then lower wd.
        scored_sorted = sorted(scored, key=lambda d: (-d["mean_val_acc"], d["lr"], d["wd"]))
        best = scored_sorted[0]
        selected[arm] = {
            "lr_star": best["lr"],
            "wd_star": best["wd"],
            "mean_val_acc": best["mean_val_acc"],
            "sd_val_acc": best["sd_val_acc"],
            "per_seed_val_acc": best["per_seed_val_acc"],
            "lr_edge": best["lr"] in (min(p.LR_GRID), max(p.LR_GRID)),
            "wd_edge": best["wd"] in (min(p.WD_GRID), max(p.WD_GRID)),
            "grid": scored,
            "cal_evals_total": TRIALS_TOTAL_PER_ARM,
            "cal_evals_distinct": p.TRIALS_PER_ARM,
        }
    return selected


TRIALS_TOTAL_PER_ARM = p.TRIALS_PER_ARM * len(CAL_SEEDS)


def file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def matching_checks() -> dict:
    seed = p.INVARIANT_SEED
    masks = p.masks_for_seed(seed)
    counts = {}
    for arm in ("F", "S", "T", "L"):
        params = p.init_rnn_params(seed, arm, masks[arm])
        counts[arm] = p.count_params(arm, params)
    counts["B"] = p.count_params("B", p.init_B_params(seed))
    ops = {arm: p.count_ops(arm) for arm in ARMS}
    f_p = counts["F"]
    f_m = ops["F"]["n_mac"]
    param_rows = {}
    ops_rows = {}
    param_ok = True
    ops_ok = True
    for arm in ARMS:
        rel_p = (counts[arm] - f_p) / f_p
        param_rows[arm] = {
            "count": counts[arm],
            "rel_to_F": rel_p,
            "within_1pct": abs(rel_p) <= 0.01,
        }
        if abs(rel_p) > 0.01:
            param_ok = False
        rel_m = (ops[arm]["n_mac"] - f_m) / f_m
        ops_rows[arm] = {
            "n_mac": ops[arm]["n_mac"],
            "n_read": ops[arm]["n_read"],
            "n_write": ops[arm]["n_write"],
            "E_primary_per_item_J": ops[arm]["E_primary_per_item_J"],
            "rel_to_F": rel_m,
            "gated": arm != "B",
            "within_5pct": abs(rel_m) <= 0.05 if arm != "B" else None,
            "exempt_from_ops_rule": arm == "B",
        }
        if arm != "B" and abs(rel_m) > 0.05:
            ops_ok = False
    return {
        "reference_seed_for_structure": seed,
        "parameters": param_rows,
        "operations": ops_rows,
        "parameter_matching_pass": param_ok,
        "operations_matching_FSTL_pass": ops_ok,
        "B_ops_exempt": True,
        "tuning_trials_per_arm": p.TRIALS_PER_ARM,
        "training_steps": p.N_STEPS,
        "identical_data_order": True,
    }


def rng_inventory() -> dict:
    used = []
    for seed in CAL_SEEDS:
        for tag, purpose in (
            (1, "F_init"),
            (2, "F_mask"),
            (3, "S_rewire"),
            (4, "L_construction_reserved_unused_deterministic"),
            (5, "B_init"),
            (6, "train_data_and_order"),
            (7, "cal_val_data"),
            (9, "S_init"),
            (10, "T_init"),
            (11, "L_init"),
        ):
            used.append(
                {
                    "seed": seed,
                    "tag": tag,
                    "rng_id": p.rng_id(seed, tag),
                    "purpose": purpose,
                    "instantiated": tag != 4,
                }
            )
    return {
        "STREAM_BASE": p.STREAM_BASE,
        "formula": "np.random.default_rng(2210000 + seed * 100 + tag)",
        "cal_streams": used,
        "bootstrap_declared_unused_in_calibration": {
            "seed": 20101,
            "tag": 21,
            "rng_id": p.rng_id(20101, 21),
            "note": "declared; not used during calibration",
        },
        "test_seeds_reserved_unused": TEST_SEEDS,
        "heldout_tag_20_never_instantiated": True,
        "confirmatory_tag_8_never_instantiated": True,
        "hardware_tag_22_never_instantiated": True,
    }


def library_versions() -> dict:
    versions = {
        "python": sys.version,
        "platform": platform.platform(),
        "numpy": np.__version__,
    }
    try:
        import torch

        versions["torch"] = torch.__version__
    except ImportError:
        versions["torch"] = None
    return versions


def code_hashes() -> dict:
    files = [
        os.path.join(BASE, "src", "pf_j28.py"),
        os.path.join(BASE, "src", "analyze.py"),
        os.path.join(BASE, "PROTOCOL.md"),
    ]
    out = {}
    for path in files:
        out[os.path.relpath(path, BASE)] = file_sha256(path)
    return out


def run_test_analysis(*_a, **_k):
    raise p.TestStageDisabled("PF-J28 test analysis is hard-disabled in this calibration freeze.")


def freeze(wall_clock_s: float | None = None) -> dict:
    scores_path = os.path.join(RES, "calibration_scores.csv")
    rows = load_scores(scores_path)
    expected = len(ARMS) * p.TRIALS_PER_ARM * len(CAL_SEEDS)
    if len(rows) != expected:
        raise RuntimeError(f"expected {expected} calibration rows, found {len(rows)}")
    seeds_seen = sorted({r["seed"] for r in rows})
    if seeds_seen != CAL_SEEDS:
        raise RuntimeError(f"calibration scores contain unexpected seeds: {seeds_seen}")
    if any(s in TEST_SEEDS for s in seeds_seen):
        raise RuntimeError("test seed found in calibration scores")

    selected = select_hyperparameters(rows)
    match = matching_checks()

    # Between-seed SDs on selected-HP training-depth validation accuracy.
    arm_sd = {}
    for arm in ARMS:
        accs = [selected[arm]["per_seed_val_acc"][str(s)] for s in CAL_SEEDS]
        bits = []
        eta = []
        e_item = match["operations"][arm]["E_primary_per_item_J"]
        e_run = e_item * p.N_VAL  # calibration uses 2,000 val items, not 3,000 test items
        for a in accs:
            b = p.delivered_bits_per_item(1.0 - a)
            bits.append(p.N_VAL * b)
            eta.append((p.N_VAL * b) / e_run if e_run > 0 else 0.0)
        arm_sd[arm] = {
            "sd_val_acc": sample_sd(accs),
            "mean_val_acc": float(np.mean(accs)),
            "sd_bits_cal_val": sample_sd(bits),
            "sd_eta_cal_val": sample_sd(eta),
            "limitation": "estimated on training-depth validation (2,000 items), not held-out depths 6-8",
        }

    paired = {}
    for ctrl in ("S", "T", "L", "B"):
        diffs = [
            selected["F"]["per_seed_val_acc"][str(s)] - selected[ctrl]["per_seed_val_acc"][str(s)]
            for s in CAL_SEEDS
        ]
        sd = sample_sd(diffs)
        d_z_for_0_05 = (0.05 / sd) if sd > 0 else float("inf")
        power = paired_power_onesided(d_z_for_0_05) if math.isfinite(d_z_for_0_05) else 1.0
        mde_90 = 0.55 * sd  # protocol design d_z=0.55 at ~90% power, n=40
        paired[f"F_minus_{ctrl}"] = {
            "sd_paired_val_acc": sd,
            "mean_paired_val_acc": float(np.mean(diffs)),
            "d_z_if_delta_0_05": d_z_for_0_05,
            "power_n40_alpha025_onesided_for_delta_0_05": power,
            "mde_accuracy_at_protocol_dz_0_55": mde_90,
            "protocol_n_unchanged": 40,
            "protocol_thresholds_unchanged": True,
        }

    design_power = paired_power_onesided(0.55, n=40, alpha=0.025)
    sensitivity = {
        "protocol_design": {
            "n": 40,
            "d_z": 0.55,
            "alpha_onesided": 0.025,
            "stated_power": 0.90,
            "recomputed_normal_approx_power": design_power,
        },
        "from_calibration_sds": paired,
        "cannot_change_n_or_thresholds": True,
        "limitation": (
            "SDs and this sensitivity check use training-depth validation accuracy "
            "on calibration seeds 20101-20110. Held-out depths 6-8 remain sealed, "
            "so these SDs are not held-out test SDs."
        ),
        "inadequate_sample_would_require_amendment": True,
    }

    live_total = len(rows)
    live_distinct = len({(r["arm"], r["lr"], r["wd"]) for r in rows})

    freeze_obj = {
        "protocol_commit": p.PROTOCOL_COMMIT,
        "protocol_blob": p.PROTOCOL_BLOB,
        "stage": "calibration_freeze",
        "test_stage_ran": False,
        "heldout_test_items_generated": False,
        "cal_seeds": CAL_SEEDS,
        "test_seeds": TEST_SEEDS,
        "test_seeds_status": "reserved/unused",
        "cal_evals_total": live_total,
        "cal_evals_distinct": live_distinct,
        "cal_evals_distinct_per_arm": {arm: p.TRIALS_PER_ARM for arm in ARMS},
        "cal_evals_total_per_arm": {arm: TRIALS_TOTAL_PER_ARM for arm in ARMS},
        "selected": {
            arm: {
                "lr_star": selected[arm]["lr_star"],
                "wd_star": selected[arm]["wd_star"],
                "mean_val_acc": selected[arm]["mean_val_acc"],
                "sd_val_acc": selected[arm]["sd_val_acc"],
                "lr_edge": selected[arm]["lr_edge"],
                "wd_edge": selected[arm]["wd_edge"],
                "per_seed_val_acc": selected[arm]["per_seed_val_acc"],
                "grid": selected[arm]["grid"],
            }
            for arm in ARMS
        },
        "between_seed_sd": arm_sd,
        "paired_sd_and_sensitivity": sensitivity,
        "matching_checks": match,
        "energy_constants": {
            "c_MAC_J": p.C_MAC,
            "c_read_J": p.C_READ,
            "c_write_J": p.C_WRITE,
            "memory_rule": "each counted MAC charged two 32-bit reads and one 32-bit write",
        },
        "hardware_secondary": {
            "status": "NOT RUN",
            "reason": "protocol places interleaved hardware measurement after the confirmatory test sweep; not required for calibration",
        },
        "rng": rng_inventory(),
        "library_versions": library_versions(),
        "code_sha256": code_hashes(),
        "wall_clock_calibration_s": wall_clock_s,
        "limitations": [
            "Between-seed SDs use training-depth validation, because held-out depths remain sealed.",
            "Power/sensitivity is reported only and cannot change n=40 or any threshold.",
        ],
    }

    os.makedirs(RES, exist_ok=True)
    cal_path = os.path.join(RES, "calibration.json")
    root_path = os.path.join(BASE, "calibration.json")
    for path in (cal_path, root_path):
        with open(path, "w") as f:
            json.dump(freeze_obj, f, indent=2)

    # Per-seed selected-HP table
    sel_csv = os.path.join(RES, "calibration_selected_per_seed.csv")
    with open(sel_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["arm", "seed", "lr_star", "wd_star", "val_acc", "bits_cal_val", "eta_cal_val"])
        for arm in ARMS:
            e_run = match["operations"][arm]["E_primary_per_item_J"] * p.N_VAL
            for s in CAL_SEEDS:
                acc = selected[arm]["per_seed_val_acc"][str(s)]
                bits = p.N_VAL * p.delivered_bits_per_item(1.0 - acc)
                eta = bits / e_run
                w.writerow([arm, s, selected[arm]["lr_star"], selected[arm]["wd_star"], acc, bits, eta])

    run_info = {
        "protocol_commit": p.PROTOCOL_COMMIT,
        "protocol_blob": p.PROTOCOL_BLOB,
        "stage": "calibration_freeze",
        "deviations": [],
        "implementation_interpretations_documented_in_README": True,
        "cal_seeds": CAL_SEEDS,
        "test_seeds": TEST_SEEDS,
        "test_seeds_status": "reserved/unused",
        "test_stage_ran": False,
        "heldout_depths_generated": False,
        "library_versions": library_versions(),
        "code_sha256": code_hashes(),
        "hardware_secondary": "NOT RUN (not required for calibration)",
    }
    with open(os.path.join(RES, "run_info.json"), "w") as f:
        json.dump(run_info, f, indent=2)
    return freeze_obj


def main(argv=None):
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=("freeze", "test"), default="freeze")
    ap.add_argument("--wall-clock-s", type=float, default=None)
    args = ap.parse_args(argv)
    if args.stage == "test":
        run_test_analysis()
    obj = freeze(wall_clock_s=args.wall_clock_s)
    print(json.dumps({arm: {"lr": obj["selected"][arm]["lr_star"], "wd": obj["selected"][arm]["wd_star"], "acc": obj["selected"][arm]["mean_val_acc"]} for arm in ARMS}, indent=2))


if __name__ == "__main__":
    main()
