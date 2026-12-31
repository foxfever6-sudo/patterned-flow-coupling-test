"""PF-J29 pilot analysis: pool held-back depth-3 accuracies, apply bars, write summaries.

Reads results/pilot_scores.csv (and pilot_heldout_floor.csv if the floor check ran).
Does not generate queries, does not touch calibration or test seeds, and does not
open tag 13 or tag 20.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RES = os.path.join(BASE, "results")
SRC = os.path.join(BASE, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

import pf_j29 as p  # noqa: E402


def _read_csv(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def trainfit_pooled(rows: list[dict], budget: int) -> dict:
    out = {}
    for arm in p.ARMS:
        sel = [r for r in rows if r["arm"] == arm and int(r["budget"]) == int(budget)]
        correct = sum(int(r["trainfit_correct"]) for r in sel)
        n = sum(int(r["trainfit_n"]) for r in sel)
        per_depth = {}
        for d in p.TRAIN_DEPTHS:
            c = sum(int(r[f"trainfit_d{d}_correct"]) for r in sel)
            nd = sum(int(r[f"trainfit_d{d}_n"]) for r in sel)
            per_depth[str(d)] = {"correct": c, "n": nd, "acc": c / nd}
        out[arm] = {"correct": correct, "n": n, "acc": correct / n, "per_depth": per_depth}
    return out


def write_summary() -> dict:
    p.assert_protocol_unchanged()
    rows = _read_csv(p.scores_csv_path())
    if len(rows) != 3 * 5 * 5:
        raise RuntimeError(f"expected 75 pilot score rows, got {len(rows)}")
    selection = p.select_budget(rows)
    selected = selection["selected_budget"]
    trainfit = {str(b): trainfit_pooled(rows, b) for b in p.PILOT_BUDGETS}

    held_rows = _read_csv(os.path.join(RES, "pilot_heldout_floor.csv"))
    floor = {
        "ran": False,
        "reason": "no budget met the training-depth bars; held-out pilot queries were not generated",
        "outcome": None,
        "per_arm": None,
    }
    if selected is None:
        if held_rows:
            raise RuntimeError("held-out floor CSV exists but no budget met the bars")
    else:
        if len(held_rows) != 25:
            raise RuntimeError(f"expected 25 held-out rows at the selected budget, got {len(held_rows)}")
        budgets = {int(r["budget"]) for r in held_rows}
        if budgets != {int(selected)}:
            raise RuntimeError(f"held-out rows are not confined to selected budget {selected}: {budgets}")
        per_arm = {}
        for arm in p.ARMS:
            sel = [r for r in held_rows if r["arm"] == arm]
            correct = sum(int(r["heldout_correct"]) for r in sel)
            n = sum(int(r["heldout_n"]) for r in sel)
            per_arm[arm] = {"correct": correct, "n": n, "acc": correct / n}
        floor_fail = all(per_arm[arm]["acc"] < p.FLOOR for arm in p.FLOOR_ARMS)
        floor = {
            "ran": True,
            "budget": int(selected),
            "n_queries": 5000,
            "per_arm": per_arm,
            "outcome": "FAIL" if floor_fail else "PASS",
            "rule": "FAIL iff every one of F, S and T is < 0.20 pooled over pilot seeds and depths 4-6",
        }

    bars_pass = selected is not None
    floor_pass = bool(floor["ran"] and floor["outcome"] == "PASS")
    if not bars_pass:
        overall = "FAIL"
        stop_reason = "no listed budget met the training-depth bars; redesign required"
    elif not floor_pass:
        overall = "FAIL"
        stop_reason = "held-out floor check failed at the selected budget; redesign required"
    else:
        overall = "PASS"
        stop_reason = None

    nonfinite = [
        {
            "arm": r["arm"],
            "seed": int(r["seed"]),
            "budget": int(r["budget"]),
            "reason": r["reason"],
            "diverge_step": r["diverge_step"],
        }
        for r in rows
        if str(r["diverged"]).lower() in ("true", "1")
    ]
    rng_ids = {}
    for seed in p.PILOT_SEEDS:
        rng_ids[str(seed)] = {
            "world_tag12": p.rng_id(seed, 12),
            "heldback_select_tag14": p.rng_id(seed, 14),
            "train_candidates_and_order_tag6": p.rng_id(seed, 6),
            "val_candidates_tag7": p.rng_id(seed, 7),
            "F_init_tag1": p.rng_id(seed, 1),
            "S_init_tag9": p.rng_id(seed, 9),
            "T_init_tag10": p.rng_id(seed, 10),
            "L_init_tag11": p.rng_id(seed, 11),
            "B_init_tag5": p.rng_id(seed, 5),
            "F_mask_tag2": p.rng_id(seed, 2),
            "S_rewire_tag3": p.rng_id(seed, 3),
            "L_construction_tag4": "reserved_not_drawn",
        }
        if floor["ran"]:
            rng_ids[str(seed)]["pilot_heldout_tag13"] = p.rng_id(seed, 13)

    summary = {
        "stage": "learnability_pilot",
        "protocol_commit": p.PROTOCOL_COMMIT,
        "protocol_blob": p.PROTOCOL_BLOB,
        "pilot_seeds": p.PILOT_SEEDS,
        "calibration_seeds": p.CAL_SEEDS,
        "test_seeds": p.TEST_SEEDS,
        "calibration_seeds_touched": False,
        "test_seeds_touched": False,
        "tag20_touched": False,
        "tag13_generated": bool(floor["ran"]),
        "lr": p.PILOT_LR,
        "wd": p.PILOT_WD,
        "budgets": list(p.PILOT_BUDGETS),
        "pooled_heldback_depth3": {
            str(b): selection["per_budget"][str(b)] for b in p.PILOT_BUDGETS
        },
        "training_fit_diagnostic": trainfit,
        "selected_budget": selected,
        "floor_check": floor,
        "pilot_outcome": overall,
        "stop_reason": stop_reason,
        "nonfinite_runs": nonfinite,
        "rng_ids": rng_ids,
        "n_score_rows": len(rows),
        "n_heldout_rows": len(held_rows),
    }
    os.makedirs(RES, exist_ok=True)
    with open(os.path.join(RES, "pilot.json"), "w") as f:
        json.dump(summary, f, indent=2)
    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)
    return summary


def main(argv=None):
    argparse.ArgumentParser(description="PF-J29 pilot analysis").parse_args(argv)
    summary = write_summary()
    print(json.dumps({k: summary[k] for k in ("pilot_outcome", "selected_budget", "stop_reason", "tag13_generated")}, indent=2))


if __name__ == "__main__":
    main()
