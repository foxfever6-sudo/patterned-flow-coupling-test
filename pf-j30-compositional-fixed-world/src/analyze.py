"""PF-J30 pilot analysis: pool accuracies, apply Step 1 bars, write summaries.

Reads results/pilot_scores.csv (and pilot_heldout_floor.csv if the floor check ran)
and results/pilot_diagnostics.json. Does not generate queries, does not touch
calibration or test seeds, and does not open tag 13 or tag 20.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RES = os.path.join(BASE, "results")
SRC = os.path.join(BASE, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

import pf_j30 as p  # noqa: E402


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


def _mean_or_none(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return None
    return sum(vals) / len(vals)


def pool_diagnostics(diag: dict, rows: list[dict], held_rows: list[dict], selected) -> dict:
    per_run = diag.get("per_run", [])
    d5d6 = diag.get("d5_d6_per_seed", [])
    out = {}
    for budget in p.PILOT_BUDGETS:
        include_h = selected is not None and int(budget) == int(selected)
        budget_block = {"D1": {}, "D2": {}, "D3": {}, "D4": {}, "classification": {}}
        trainfit = trainfit_pooled(rows, budget)
        pooled_val = p.pooled_val(rows, budget)
        held_by_arm = {}
        if include_h and held_rows:
            for arm in p.ARMS:
                sel = [r for r in held_rows if r["arm"] == arm]
                held_by_arm[arm] = {
                    "pooled": {
                        "correct": sum(int(r["heldout_correct"]) for r in sel),
                        "n": sum(int(r["heldout_n"]) for r in sel),
                    },
                    "per_depth": {},
                }
                held_by_arm[arm]["pooled"]["acc"] = (
                    held_by_arm[arm]["pooled"]["correct"] / held_by_arm[arm]["pooled"]["n"]
                )
                for d in (4, 5, 6):
                    c = sum(int(r[f"heldout_d{d}_correct"]) for r in sel)
                    n = sum(int(r[f"heldout_d{d}_n"]) for r in sel)
                    held_by_arm[arm]["per_depth"][str(d)] = {"correct": c, "n": n, "acc": c / n}

        for arm in p.ARMS:
            d1 = {
                "train_d1": trainfit[arm]["per_depth"]["1"],
                "train_d2": trainfit[arm]["per_depth"]["2"],
                "train_d3": trainfit[arm]["per_depth"]["3"],
                "val_d3_sys": pooled_val[arm],
                "G_d3": trainfit[arm]["per_depth"]["3"]["acc"] - pooled_val[arm]["acc"],
            }
            if include_h and arm in held_by_arm:
                d1["heldout_d4"] = held_by_arm[arm]["per_depth"]["4"]
                d1["heldout_d5"] = held_by_arm[arm]["per_depth"]["5"]
                d1["heldout_d6"] = held_by_arm[arm]["per_depth"]["6"]
                d1["heldout_pooled"] = held_by_arm[arm]["pooled"]
            budget_block["D1"][arm] = d1

            runs = [
                r
                for r in per_run
                if r["arm"] == arm and int(r["budget"]) == int(budget) and not r.get("diverged")
            ]
            if arm != "B" and runs:
                def _pool_probe(key_path):
                    correct = 0
                    n = 0
                    per_step = {}
                    for r in runs:
                        node = r["D2"]
                        for k in key_path:
                            node = node[k]
                        correct += int(node["correct"])
                        n += int(node["n"])
                        for t, row in node.get("per_step", {}).items():
                            slot = per_step.setdefault(t, {"correct": 0, "n": 0})
                            slot["correct"] += int(row["correct"])
                            slot["n"] += int(row["n"])
                    for t, slot in per_step.items():
                        slot["acc"] = slot["correct"] / slot["n"]
                    return {
                        "correct": correct,
                        "n": n,
                        "acc": (correct / n) if n else None,
                        "per_step": per_step,
                    }

                d2 = {
                    "val_d3_sys_zero_shot": _pool_probe(["val_d3_sys_zero_shot"]),
                    "val_d3_sys_ridge": _pool_probe(["val_d3_sys_ridge"]),
                }
                if include_h:
                    d2["heldout_zero_shot"] = _pool_probe(["heldout_zero_shot"])
                    d2["heldout_ridge"] = _pool_probe(["heldout_ridge"])
                budget_block["D2"][arm] = d2
            else:
                budget_block["D2"][arm] = {"applicable": False}

            if runs:
                def _pool_sc(getter):
                    match_c = 0
                    n = 0
                    n_err = 0
                    agree = 0
                    for r in runs:
                        node = getter(r)
                        match_c += int(node["SC_match_correct"])
                        n += int(node["n"])
                        n_err += int(node["n_err"])
                        agree += int(node["SC_err_agree_correct"])
                    return {
                        "SC_match": match_c / n,
                        "SC_match_correct": match_c,
                        "n": n,
                        "n_err": n_err,
                        "SC_err_agree": (agree / n_err) if n_err else None,
                        "SC_err_agree_correct": agree,
                    }

                d3 = {"val_d3_sys": _pool_sc(lambda r: r["D3"]["val_d3_sys"])}
                if include_h:
                    d3["heldout"] = _pool_sc(lambda r: r["D3"]["heldout"])
                budget_block["D3"][arm] = d3

            A = {
                1: trainfit[arm]["per_depth"]["1"]["acc"],
                2: trainfit[arm]["per_depth"]["2"]["acc"],
                3: pooled_val[arm]["acc"],
            }
            if include_h and arm in held_by_arm:
                for d in (4, 5, 6):
                    A[d] = held_by_arm[arm]["per_depth"][str(d)]["acc"]
            p1 = A[1]
            curve = {}
            for k, acc in A.items():
                curve[str(k)] = {
                    "A": acc,
                    "p1_pow_k": p1 ** k,
                    "A3_geom": (A[3] ** (k / 3.0)) if A[3] > 0 else (0.0 if k else None),
                }
            budget_block["D4"][arm] = {
                "A": {str(k): v for k, v in A.items()},
                "p1": p1,
                "curve": curve,
                "log_slope": p.ols_log_slope(A),
            }

            # Descriptive classification only; never alters Step 1 or Step 2.
            val = pooled_val[arm]["acc"]
            g = d1["G_d3"]
            train_d3 = trainfit[arm]["per_depth"]["3"]["acc"]
            d2_t12 = None
            if arm != "B" and arm in budget_block["D2"] and budget_block["D2"][arm].get("val_d3_sys_ridge"):
                per_step = budget_block["D2"][arm]["val_d3_sys_ridge"]["per_step"]
                accs = []
                ns_c = 0
                ns_n = 0
                for t in ("1", "2"):
                    if t in per_step:
                        ns_c += per_step[t]["correct"]
                        ns_n += per_step[t]["n"]
                d2_t12 = (ns_c / ns_n) if ns_n else None
            sc = budget_block["D3"].get(arm, {}).get("val_d3_sys", {}).get("SC_match")
            held_d4 = d1.get("heldout_d4", {}).get("acc") if include_h else None
            held_pooled = d1.get("heldout_pooled", {}).get("acc") if include_h else None
            compositional = (
                val >= 0.50
                and g <= 0.25
                and held_d4 is not None
                and held_d4 >= 0.35
                and d2_t12 is not None
                and d2_t12 >= 0.35
                and sc is not None
                and sc >= 0.50
            )
            memorisation = train_d3 >= 0.85 and (
                (val < 0.35)
                or (held_pooled is not None and held_pooled < 0.20)
                or (d2_t12 is not None and d2_t12 < 0.15)
            )
            if compositional:
                label = "Compositional"
            elif memorisation:
                label = "Memorisation"
            else:
                label = "Inconclusive / mixed"
            budget_block["classification"][arm] = {
                "label": label,
                "val_d3_sys": val,
                "G_d3": g,
                "train_d3": train_d3,
                "heldout_d4": held_d4,
                "heldout_pooled": held_pooled,
                "D2_ridge_t1_t2": d2_t12,
                "D3_SC_match": sc,
                "note": "descriptive only; never alters Step 1, Step 2, or the pilot verdict",
            }
        out[str(budget)] = budget_block

    d5_pool = {"val_d3_sys": {"correct": 0, "n": 0}, "heldout": None}
    d6_pool = {
        name: {"val_d3_sys": {"correct": 0, "n": 0}, "heldout": None}
        for name in ("a_start", "b_last_relation", "c_start_last_relation")
    }
    held_d5 = {"correct": 0, "n": 0}
    held_d6 = {name: {"correct": 0, "n": 0} for name in d6_pool}
    any_held = False
    for row in d5d6:
        d5_pool["val_d3_sys"]["correct"] += int(row["d5"]["val_d3_sys"]["correct"])
        d5_pool["val_d3_sys"]["n"] += int(row["d5"]["val_d3_sys"]["n"])
        if row["d5"].get("heldout"):
            any_held = True
            held_d5["correct"] += int(row["d5"]["heldout"]["pooled"]["correct"])
            held_d5["n"] += int(row["d5"]["heldout"]["pooled"]["n"])
        for name in d6_pool:
            d6_pool[name]["val_d3_sys"]["correct"] += int(row["d6"][name]["val_d3_sys"]["correct"])
            d6_pool[name]["val_d3_sys"]["n"] += int(row["d6"][name]["val_d3_sys"]["n"])
            if row["d6"][name].get("heldout"):
                held_d6[name]["correct"] += int(row["d6"][name]["heldout"]["pooled"]["correct"])
                held_d6[name]["n"] += int(row["d6"][name]["heldout"]["pooled"]["n"])
    d5_pool["val_d3_sys"]["acc"] = d5_pool["val_d3_sys"]["correct"] / d5_pool["val_d3_sys"]["n"]
    if any_held:
        held_d5["acc"] = held_d5["correct"] / held_d5["n"]
        d5_pool["heldout"] = held_d5
    for name in d6_pool:
        d6_pool[name]["val_d3_sys"]["acc"] = (
            d6_pool[name]["val_d3_sys"]["correct"] / d6_pool[name]["val_d3_sys"]["n"]
        )
        if any_held:
            held_d6[name]["acc"] = held_d6[name]["correct"] / held_d6[name]["n"]
            d6_pool[name]["heldout"] = held_d6[name]
    out["D5"] = d5_pool
    out["D6"] = d6_pool
    return out


def write_pooled_csv(rows: list[dict], selection: dict) -> None:
    path = os.path.join(RES, "pilot_pooled.csv")
    fields = [
        "budget",
        "arm",
        "val_correct",
        "val_n",
        "val_acc",
        "train_d1_correct",
        "train_d1_n",
        "train_d1_acc",
        "trainfit_correct",
        "trainfit_n",
        "trainfit_acc",
        "trainfit_d1_acc",
        "trainfit_d2_acc",
        "trainfit_d3_acc",
        "bar_role",
    ]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for budget in p.PILOT_BUDGETS:
            pooled = selection["per_budget"][str(budget)]["pooled_val_d3_sys"]
            d1 = selection["per_budget"][str(budget)]["pooled_train_d1"]
            fit = trainfit_pooled(rows, budget)
            for arm in p.ARMS:
                w.writerow(
                    {
                        "budget": budget,
                        "arm": arm,
                        "val_correct": pooled[arm]["correct"],
                        "val_n": pooled[arm]["n"],
                        "val_acc": pooled[arm]["acc"],
                        "train_d1_correct": d1[arm]["correct"],
                        "train_d1_n": d1[arm]["n"],
                        "train_d1_acc": d1[arm]["acc"],
                        "trainfit_correct": fit[arm]["correct"],
                        "trainfit_n": fit[arm]["n"],
                        "trainfit_acc": fit[arm]["acc"],
                        "trainfit_d1_acc": fit[arm]["per_depth"]["1"]["acc"],
                        "trainfit_d2_acc": fit[arm]["per_depth"]["2"]["acc"],
                        "trainfit_d3_acc": fit[arm]["per_depth"]["3"]["acc"],
                        "bar_role": "reported_only" if arm == "B" else "enters_pilot_bars",
                    }
                )


def write_val_per_seed(rows: list[dict]) -> None:
    path = os.path.join(RES, "pilot_val_per_seed.csv")
    fields = [
        "arm",
        "seed",
        "budget",
        "val_acc",
        "val_correct",
        "val_n",
        "trainfit_d1_acc",
        "trainfit_d1_correct",
        "trainfit_d1_n",
        "trainfit_acc",
        "ok",
        "diverged",
    ]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in sorted(rows, key=lambda x: (int(x["budget"]), x["arm"], int(x["seed"]))):
            w.writerow({k: r.get(k, "") for k in fields})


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
        "reason": "no budget met the Step 1 bars; held-out pilot queries were not generated",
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
        per_arm_depth = {}
        for arm in p.ARMS:
            sel = [r for r in held_rows if r["arm"] == arm]
            correct = sum(int(r["heldout_correct"]) for r in sel)
            n = sum(int(r["heldout_n"]) for r in sel)
            per_arm[arm] = {"correct": correct, "n": n, "acc": correct / n}
            per_arm_depth[arm] = {}
            for d in (4, 5, 6):
                c = sum(int(r[f"heldout_d{d}_correct"]) for r in sel)
                nd = sum(int(r[f"heldout_d{d}_n"]) for r in sel)
                per_arm_depth[arm][str(d)] = {"correct": c, "n": nd, "acc": c / nd}
        floor_fail = all(per_arm[arm]["acc"] < p.FLOOR for arm in p.FLOOR_ARMS)
        floor = {
            "ran": True,
            "budget": int(selected),
            "n_queries": 5000,
            "per_arm": per_arm,
            "per_arm_depth": per_arm_depth,
            "outcome": "FAIL" if floor_fail else "PASS",
            "rule": "FAIL iff every one of F, S and T is < 0.20 pooled over pilot seeds and depths 4-6",
        }

    bars_pass = selected is not None
    floor_pass = bool(floor["ran"] and floor["outcome"] == "PASS")
    if not bars_pass:
        overall = "FAIL"
        stop_reason = "no listed budget met the Step 1 bars; redesign required"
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
            "D5_tag16": p.rng_id(seed, 16),
            "D6_tag17": p.rng_id(seed, 17),
        }
        if floor["ran"]:
            rng_ids[str(seed)]["pilot_heldout_tag13"] = p.rng_id(seed, 13)

    diag_path = os.path.join(RES, "pilot_diagnostics.json")
    diagnostics = None
    if os.path.exists(diag_path):
        with open(diag_path) as f:
            diagnostics = pool_diagnostics(json.load(f), rows, held_rows, selected)

    write_pooled_csv(rows, selection)
    write_val_per_seed(rows)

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
        "pooled_by_budget": {str(b): selection["per_budget"][str(b)] for b in p.PILOT_BUDGETS},
        "training_fit_diagnostic": trainfit,
        "selected_budget": selected,
        "floor_check": floor,
        "pilot_outcome": overall,
        "stop_reason": stop_reason,
        "nonfinite_runs": nonfinite,
        "diagnostics_D1_D6": diagnostics,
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
    argparse.ArgumentParser(description="PF-J30 pilot analysis").parse_args(argv)
    summary = write_summary()
    print(
        json.dumps(
            {
                k: summary[k]
                for k in ("pilot_outcome", "selected_budget", "stop_reason", "tag13_generated")
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
