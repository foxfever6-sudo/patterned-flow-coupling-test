"""PF-J30 analysis: pilot summaries and confirmatory test verdicts.

Pilot mode reads results/pilot_scores.csv (and pilot_heldout_floor.csv if the
floor check ran) and results/pilot_diagnostics.json. It does not generate
queries, does not touch calibration or test seeds, and does not open tag 13
or tag 20.

Test mode (`--stage test`) reads results/test_scores.csv and related test
files written by `--stage test`. It does not generate worlds or queries. The
paired bootstrap uses the declared tag-21 stream at seed 22101.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys

import numpy as np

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


def _as_bool(v) -> bool:
    if isinstance(v, bool):
        return v
    return str(v).strip().lower() in ("true", "1", "yes")


def _f(row, key, default=0.0) -> float:
    v = row.get(key, default)
    if v is None or v == "":
        return float(default)
    return float(v)


def _i(row, key, default=0) -> int:
    v = row.get(key, default)
    if v is None or v == "":
        return int(default)
    return int(float(v))


def exact_binomial_sf(k: int, n: int, prob: float) -> float:
    """One-sided exact binomial P(X >= k) for X ~ Binomial(n, prob)."""
    k = int(k)
    n = int(n)
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    # Sum in log space for large n.
    log_p = math.log(prob)
    log_q = math.log(1.0 - prob)
    logs = []
    for i in range(k, n + 1):
        logs.append(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * log_p + (n - i) * log_q)
    m = max(logs)
    return float(math.exp(m) * sum(math.exp(x - m) for x in logs))


def _average_ranks(abs_vals: np.ndarray) -> np.ndarray:
    n = len(abs_vals)
    order = np.argsort(abs_vals, kind="mergesort")
    ranks = np.empty(n, dtype=np.float64)
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs_vals[order[j + 1]] == abs_vals[order[i]]:
            j += 1
        avg = 0.5 * ((i + 1) + (j + 1))
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def wilcoxon_signed_rank_greater(x, y) -> dict:
    """One-sided paired Wilcoxon, alternative x > y.

    Pratt zeros, average-rank ties. Exact p only without ties or zeros;
    otherwise normal approximation with continuity correction.
    """
    xa = np.asarray(x, dtype=np.float64)
    ya = np.asarray(y, dtype=np.float64)
    if xa.shape != ya.shape:
        raise ValueError("paired Wilcoxon inputs must have the same shape")
    d = xa - ya
    n = int(d.size)
    if n == 0:
        return {"p": 1.0, "W": 0.0, "n": 0, "method": "empty", "n_zero": 0, "ties": False}
    abs_d = np.abs(d)
    n_zero = int(np.sum(d == 0.0))
    ranks_all = _average_ranks(abs_d)
    nonzero = d != 0.0
    ranks = ranks_all[nonzero]
    signs = d[nonzero]
    # Ties among the original absolute differences, including Pratt zeros.
    ties = len(set(float(v) for v in abs_d.tolist())) != n
    W = float(np.sum(ranks[signs > 0.0])) if ranks.size else 0.0
    use_exact = (n_zero == 0) and (not ties)
    if use_exact:
        nn = n
        max_sum = nn * (nn + 1) // 2
        counts = [0] * (max_sum + 1)
        counts[0] = 1
        for rank in range(1, nn + 1):
            for s in range(max_sum, rank - 1, -1):
                counts[s] += counts[s - rank]
        total = 1 << nn
        obs = int(round(W))
        p = sum(counts[s] for s in range(obs, max_sum + 1)) / total
        return {
            "p": float(p),
            "W": W,
            "n": n,
            "method": "exact",
            "n_zero": n_zero,
            "ties": False,
        }
    if ranks.size == 0:
        return {"p": 1.0, "W": 0.0, "n": n, "method": "all_zero", "n_zero": n_zero, "ties": ties}
    sum_r = float(np.sum(ranks))
    sum_r2 = float(np.sum(ranks ** 2))
    mu = 0.5 * sum_r
    var = 0.25 * sum_r2
    if var <= 0.0:
        p = 1.0 if W <= mu else 0.0
        z = 0.0
    else:
        z = (W - mu - 0.5) / math.sqrt(var)
        p = 1.0 - 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))
    return {
        "p": float(min(1.0, max(0.0, p))),
        "W": W,
        "n": n,
        "method": "normal_continuity",
        "n_zero": n_zero,
        "ties": bool(ties),
        "z": float(z) if var > 0.0 else 0.0,
        "mu": mu,
        "var": var,
    }


def holm_two(p_small_family: dict, alpha: float = 0.025) -> dict:
    """Holm on a two-test family: smaller vs alpha/2, then larger vs alpha."""
    items = sorted(((float(p), name) for name, p in p_small_family.items()), key=lambda t: (t[0], t[1]))
    (p1, n1), (p2, n2) = items
    pass1 = p1 <= (alpha / 2.0)
    pass2 = bool(pass1 and p2 <= alpha)
    out = {
        n1: {"p": p1, "threshold": alpha / 2.0, "pass": pass1, "rank": 1},
        n2: {"p": p2, "threshold": alpha if pass1 else alpha / 2.0, "pass": pass2, "rank": 2},
        "alpha": alpha,
        "family_pass_both": bool(pass1 and pass2),
    }
    return out


def type7_quantile(sorted_vals: np.ndarray, prob: float) -> float:
    v = np.asarray(sorted_vals, dtype=np.float64)
    n = int(v.size)
    if n == 0:
        raise ValueError("empty quantile")
    h = (n - 1) * float(prob)
    j = int(math.floor(h))
    if j >= n - 1:
        return float(v[-1])
    w = h - j
    a = float(v[j])
    b = float(v[j + 1])
    if w == 0.0:
        return a
    if (not math.isfinite(a)) or (not math.isfinite(b)):
        return float("inf")
    return a + w * (b - a)


def _better_accuracy_control(a_s: float, a_t: float) -> str:
    return "S" if a_s >= a_t else "T"


def _q_from_sums(energy: float, bits: float) -> float:
    if bits <= 0.0:
        return float("inf")
    return float(energy) / float(bits)


def _better_efficiency_control(q_s: float, q_t: float, bits_s: float, bits_t: float) -> str:
    # Tie -> S. Zero-bits controls have infinite Q.
    if bits_s <= 0.0 and bits_t <= 0.0:
        return "S"
    if q_s <= q_t:
        return "S"
    return "T"


def _ratio_R(bits_f: float, bits_c: float, e_f: float, e_c: float) -> float | None:
    if bits_f <= 0.0:
        return None
    if bits_c <= 0.0:
        return 0.0
    q_f = e_f / bits_f
    q_c = e_c / bits_c
    return q_f / q_c


def _index_rows(rows: list[dict]) -> dict:
    by = {arm: {} for arm in p.ARMS}
    for r in rows:
        by[r["arm"]][int(r["seed"])] = r
    return by


def _seed_metric(by, arm, seed, key) -> float:
    return _f(by[arm][seed], key)


def paired_bootstrap(by, seeds: list[int]) -> dict:
    """10,000 paired whole-seed resamples; restart default_rng(4620121)."""
    seeds = [int(s) for s in seeds]
    n = len(seeds)
    rng = p.make_rng(p.BOOTSTRAP_SEED, p.TAG_BOOTSTRAP)
    draws = rng.integers(0, n, size=(p.N_BOOTSTRAP, n))
    acc = {arm: np.array([_seed_metric(by, arm, s, "heldout_acc") for s in seeds], dtype=np.float64) for arm in p.ARMS}
    bits = {arm: np.array([_seed_metric(by, arm, s, "heldout_bits") for s in seeds], dtype=np.float64) for arm in p.ARMS}
    energy = {arm: np.array([_seed_metric(by, arm, s, "heldout_E_J") for s in seeds], dtype=np.float64) for arm in p.ARMS}

    delta = np.empty(p.N_BOOTSTRAP, dtype=np.float64)
    ratio = np.empty(p.N_BOOTSTRAP, dtype=np.float64)
    delta_l = np.empty(p.N_BOOTSTRAP, dtype=np.float64)
    ratio_l = np.empty(p.N_BOOTSTRAP, dtype=np.float64)
    n_zero_f = 0
    for b in range(p.N_BOOTSTRAP):
        ix = draws[b]
        a_f = float(acc["F"][ix].mean())
        a_s = float(acc["S"][ix].mean())
        a_t = float(acc["T"][ix].mean())
        a_l = float(acc["L"][ix].mean())
        delta[b] = a_f - max(a_s, a_t)
        delta_l[b] = a_f - a_l
        bf = float(bits["F"][ix].sum())
        bs = float(bits["S"][ix].sum())
        bt = float(bits["T"][ix].sum())
        bl = float(bits["L"][ix].sum())
        ef = float(energy["F"][ix].sum())
        es = float(energy["S"][ix].sum())
        et = float(energy["T"][ix].sum())
        el = float(energy["L"][ix].sum())
        if bf <= 0.0:
            n_zero_f += 1
            ratio[b] = float("inf")
            ratio_l[b] = float("inf")
            continue
        c = _better_efficiency_control(_q_from_sums(es, bs), _q_from_sums(et, bt), bs, bt)
        bc = bs if c == "S" else bt
        ec = es if c == "S" else et
        r = _ratio_R(bf, bc, ef, ec)
        ratio[b] = float("inf") if r is None else float(r)
        r_l = _ratio_R(bf, bl, ef, el)
        ratio_l[b] = float("inf") if r_l is None else float(r_l)

    def interval(vals):
        ordered = np.sort(vals)
        return {
            "lb": type7_quantile(ordered, 0.025),
            "ub": type7_quantile(ordered, 0.975),
        }

    return {
        "n_seeds": n,
        "n_resamples": p.N_BOOTSTRAP,
        "rng_id": p.BOOTSTRAP_RNG_ID,
        "n_zero_bits_F_resamples": n_zero_f,
        "Delta": interval(delta),
        "R": interval(ratio),
        "Delta_L": interval(delta_l),
        "R_L": interval(ratio_l),
    }


def _arm_pool_heldout(by, arm, seeds) -> dict:
    accs = [_seed_metric(by, arm, s, "heldout_acc") for s in seeds]
    bits = [_seed_metric(by, arm, s, "heldout_bits") for s in seeds]
    energy = [_seed_metric(by, arm, s, "heldout_E_J") for s in seeds]
    eta = [_seed_metric(by, arm, s, "heldout_eta") for s in seeds]
    correct = sum(_i(by[arm][s], "heldout_correct") for s in seeds)
    n = sum(_i(by[arm][s], "heldout_n") for s in seeds)
    per_depth = {}
    for d in (4, 5, 6):
        c = sum(_i(by[arm][s], f"heldout_d{d}_correct") for s in seeds)
        nd = sum(_i(by[arm][s], f"heldout_d{d}_n") for s in seeds)
        per_depth[str(d)] = {"correct": c, "n": nd, "acc": c / nd}
    sum_bits = float(sum(bits))
    sum_e = float(sum(energy))
    return {
        "A": float(np.mean(accs)),
        "per_seed_acc": {str(s): _seed_metric(by, arm, s, "heldout_acc") for s in seeds},
        "per_seed_eta": {str(s): _seed_metric(by, arm, s, "heldout_eta") for s in seeds},
        "pooled_correct": correct,
        "pooled_n": n,
        "pooled_acc": correct / n,
        "Bits": sum_bits,
        "E": sum_e,
        "Q": None if sum_bits <= 0.0 else sum_e / sum_bits,
        "eta_mean": float(np.mean(eta)),
        "per_depth": per_depth,
    }


def evaluate_gates_on_seeds(by, seeds: list[int], include_loso_flags: bool = False) -> dict:
    seeds = [int(s) for s in seeds]
    pooled = {arm: _arm_pool_heldout(by, arm, seeds) for arm in p.ARMS}
    a_f, a_s, a_t, a_l = pooled["F"]["A"], pooled["S"]["A"], pooled["T"]["A"], pooled["L"]["A"]
    better_acc = _better_accuracy_control(a_s, a_t)
    delta = a_f - max(a_s, a_t)
    bits_f = pooled["F"]["Bits"]
    c_eff = _better_efficiency_control(
        pooled["S"]["Q"] if pooled["S"]["Q"] is not None else float("inf"),
        pooled["T"]["Q"] if pooled["T"]["Q"] is not None else float("inf"),
        pooled["S"]["Bits"],
        pooled["T"]["Bits"],
    )
    R = _ratio_R(bits_f, pooled[c_eff]["Bits"], pooled["F"]["E"], pooled[c_eff]["E"])
    R_L = _ratio_R(bits_f, pooled["L"]["Bits"], pooled["F"]["E"], pooled["L"]["E"])
    boot = paired_bootstrap(by, seeds)

    acc_f = [_seed_metric(by, "F", s, "heldout_acc") for s in seeds]
    acc_s = [_seed_metric(by, "S", s, "heldout_acc") for s in seeds]
    acc_t = [_seed_metric(by, "T", s, "heldout_acc") for s in seeds]
    acc_l = [_seed_metric(by, "L", s, "heldout_acc") for s in seeds]
    eta_f = [_seed_metric(by, "F", s, "heldout_eta") for s in seeds]
    eta_s = [_seed_metric(by, "S", s, "heldout_eta") for s in seeds]
    eta_t = [_seed_metric(by, "T", s, "heldout_eta") for s in seeds]
    eta_l = [_seed_metric(by, "L", s, "heldout_eta") for s in seeds]

    w_acc_s = wilcoxon_signed_rank_greater(acc_f, acc_s)
    w_acc_t = wilcoxon_signed_rank_greater(acc_f, acc_t)
    w_eta_s = wilcoxon_signed_rank_greater(eta_f, eta_s)
    w_eta_t = wilcoxon_signed_rank_greater(eta_f, eta_t)
    w_acc_l = wilcoxon_signed_rank_greater(acc_f, acc_l)
    w_eta_l = wilcoxon_signed_rank_greater(eta_f, eta_l)
    p_fr1 = max(w_acc_s["p"], w_acc_t["p"])
    p_fr2 = max(w_eta_s["p"], w_eta_t["p"])
    holm_primary = holm_two({"FR1": p_fr1, "FR2": p_fr2})
    holm_fr3 = holm_two({"FR3_acc": w_acc_l["p"], "FR3_eta": w_eta_l["p"]})

    e_ok = pooled["F"]["E"] <= 1.05 * pooled[c_eff]["E"]
    e_ok_l = pooled["F"]["E"] <= 1.05 * pooled["L"]["E"]
    r_pass_point = R is not None and R <= 0.80
    r_l_pass_point = R_L is not None and R_L <= 0.80

    fr1_core = bool(delta >= 0.05 and boot["Delta"]["lb"] > 0.0 and holm_primary["FR1"]["pass"])
    fr2_core = bool(
        r_pass_point
        and boot["R"]["ub"] < 1.0
        and holm_primary["FR2"]["pass"]
        and e_ok
        and bits_f > 0.0
    )
    fr3_core = bool(
        (a_f - a_l) >= 0.05
        and boot["Delta_L"]["lb"] > 0.0
        and holm_fr3["FR3_acc"]["pass"]
        and r_l_pass_point
        and boot["R_L"]["ub"] < 1.0
        and holm_fr3["FR3_eta"]["pass"]
        and e_ok_l
        and bits_f > 0.0
    )
    out = {
        "seeds": seeds,
        "n": len(seeds),
        "pooled": pooled,
        "better_accuracy_control": better_acc,
        "C": c_eff,
        "Delta": delta,
        "R": R,
        "R_L": R_L,
        "Delta_L": a_f - a_l,
        "bootstrap": boot,
        "wilcoxon": {
            "acc_F_vs_S": w_acc_s,
            "acc_F_vs_T": w_acc_t,
            "eta_F_vs_S": w_eta_s,
            "eta_F_vs_T": w_eta_t,
            "acc_F_vs_L": w_acc_l,
            "eta_F_vs_L": w_eta_l,
            "FR1_p": p_fr1,
            "FR2_p": p_fr2,
        },
        "holm_primary": holm_primary,
        "holm_FR3": holm_fr3,
        "energy_condition_FR2": e_ok,
        "energy_condition_FR3": e_ok_l,
        "FR1_core": fr1_core,
        "FR2_core": fr2_core,
        "FR3_core": fr3_core,
        "F_bits_zero": bits_f <= 0.0,
    }
    if include_loso_flags:
        out["note"] = "core flags exclude LOSO; LOSO is applied on the full n=40 analysis"
    return out


def evaluate_fr0(rows: list[dict], shortcut_rows: list[dict], freeze: dict) -> dict:
    by = _index_rows(rows)
    seeds = list(p.TEST_SEEDS)
    cond = {}

    def pooled_split(arm, correct_key, n_key):
        c = sum(_i(by[arm][s], correct_key) for s in seeds)
        n = sum(_i(by[arm][s], n_key) for s in seeds)
        return c, n, c / n

    arm_detail = {}
    c1_ok = True
    for arm in ("F", "S", "L"):
        c, n, acc = pooled_split(arm, "val_correct", "val_n")
        pval = exact_binomial_sf(c, n, 0.125)
        n_above = sum(1 for s in seeds if _i(by[arm][s], "val_correct") >= 65)
        ok = bool(acc >= 0.175 and pval < 0.001 and n_above >= 36)
        arm_detail[arm] = {
            "split": "val_d3_sys",
            "correct": c,
            "n": n,
            "acc": acc,
            "binomial_p": pval,
            "seeds_above_chance": n_above,
            "pass": ok,
        }
        if not ok:
            c1_ok = False
    c_t, n_t, acc_t = pooled_split("T", "trainfit_d1_correct", "trainfit_d1_n")
    p_t = exact_binomial_sf(c_t, n_t, 0.125)
    n_above_t = sum(1 for s in seeds if _i(by["T"][s], "trainfit_d1_correct") >= 17)
    t_ok = bool(acc_t >= 0.175 and p_t < 0.001 and n_above_t >= 36)
    arm_detail["T"] = {
        "split": "train_d1",
        "correct": c_t,
        "n": n_t,
        "acc": acc_t,
        "binomial_p": p_t,
        "seeds_above_chance": n_above_t,
        "pass": t_ok,
        "val_d3_sys_reported": pooled_split("T", "val_correct", "val_n")[2],
    }
    if not t_ok:
        c1_ok = False
    b_val = pooled_split("B", "val_correct", "val_n")
    arm_detail["B"] = {
        "split": "val_d3_sys",
        "correct": b_val[0],
        "n": b_val[1],
        "acc": b_val[2],
        "reported_only": True,
        "enters_FR0": False,
    }
    cond["1_above_chance"] = {"pass": c1_ok, "arms": arm_detail}

    sc_correct = sum(int(r["correct"]) for r in shortcut_rows)
    sc_n = sum(int(r["n"]) for r in shortcut_rows)
    sc_acc = sc_correct / sc_n
    cond["2_shortcut_band"] = {
        "correct": sc_correct,
        "n": sc_n,
        "acc": sc_acc,
        "band": [0.105, 0.145],
        "pass": bool(0.105 <= sc_acc <= 0.145),
        "binomial_applied": False,
    }

    match = freeze.get("matching_checks", {})
    param_ok = bool(match.get("parameter_matching_pass", False))
    ops_ok = bool(match.get("operations_matching_FSTL_pass", False))
    trials_ok = all(int(freeze.get("cal_evals_distinct_per_arm", {}).get(arm, 0)) == 15 for arm in p.ARMS)
    steps_ok = all(_i(r, "budget") == int(p.CAL_BUDGET) for r in rows)
    hp_ok = True
    selected = freeze.get("selected", {})
    n_params_ok = True
    n_params_mismatch = []
    for r in rows:
        arm = r["arm"]
        if abs(_f(r, "lr") - float(selected[arm]["lr_star"])) > 1e-15:
            hp_ok = False
        if abs(_f(r, "wd") - float(selected[arm]["wd_star"])) > 1e-15:
            hp_ok = False
        got = _i(r, "n_params", default=-1)
        expected = int(p.FROZEN_PARAMS[arm])
        if got != expected:
            n_params_ok = False
            n_params_mismatch.append({"arm": arm, "seed": int(r["seed"]), "n_params": got, "expected": expected})
    cond["3_matching"] = {
        "parameter_matching_pass": param_ok,
        "operations_matching_FSTL_pass": ops_ok,
        "identical_15_tuning_trials": trials_ok,
        "identical_training_steps": steps_ok,
        "frozen_hyperparameters_used": hp_ok,
        "n_params_match_frozen": n_params_ok,
        "n_params_mismatch": n_params_mismatch,
        "B_ops_exempt": True,
        "pass": bool(param_ok and ops_ok and trials_ok and steps_ok and hp_ok and n_params_ok),
    }

    seeds_seen = sorted({int(r["seed"]) for r in rows})
    n_rows_ok = len(rows) == 200 and seeds_seen == seeds
    nonfinite = {arm: 0 for arm in p.ARMS}
    for r in rows:
        if _as_bool(r.get("diverged")) or _as_bool(r.get("heldout_nonfinite")):
            nonfinite[r["arm"]] += 1
    nf_ok = all(nonfinite[arm] <= 4 for arm in ("F", "S", "T"))
    overlap_ok = True
    overlap_detail = []
    n_overlap_checked = 0
    for seed in seeds:
        paths = p.cache_paths(seed)
        if os.path.exists(paths["data"]) and os.path.exists(paths["test_heldout"]):
            n_overlap_checked += 1
            blob = p.load_train_val_cache(seed)
            held = p.load_test_heldout_cache(seed)
            train_keys = p._split_keys_from_cache(blob, "train")
            val_keys = p._split_keys_from_cache(blob, "val")
            held_keys = set()
            for i in range(int(held["depth"].shape[0])):
                d = int(held["depth"][i])
                held_keys.add((d, int(held["starts"][i]), tuple(int(r) for r in held["rels"][i, :d])))
            bad = bool(
                train_keys & val_keys
                or train_keys & held_keys
                or val_keys & held_keys
                or len(train_keys) != p.N_TRAIN
                or len(val_keys) != p.N_VAL
                or len(held_keys) != p.N_TEST_HELDOUT
            )
            if bad:
                overlap_ok = False
                overlap_detail.append(seed)
    if n_overlap_checked != len(seeds):
        overlap_ok = False
    protocol_ok = p.git_blob_sha1(os.path.join(p.BASE, "PROTOCOL.md")) == p.PROTOCOL_BLOB
    cond["4_split_integrity_numerical"] = {
        "rows_complete": n_rows_ok,
        "seeds_seen": seeds_seen,
        "nonfinite_counts": nonfinite,
        "primary_nonfinite_le_4": nf_ok,
        "B_nonfinite_reported_only": nonfinite["B"],
        "overlap_ok": overlap_ok,
        "n_overlap_checked": n_overlap_checked,
        "overlap_fail_seeds": overlap_detail,
        "protocol_blob_unchanged": protocol_ok,
        "no_calibration_seeds": all(s not in p.CAL_SEEDS for s in seeds_seen),
        "pass": bool(n_rows_ok and nf_ok and overlap_ok and protocol_ok and n_overlap_checked == 40),
    }

    passed = all(cond[k]["pass"] for k in cond)
    return {"pass": passed, "conditions": cond}


def pool_test_diagnostics(diag: dict, rows: list[dict]) -> dict:
    per_run = diag.get("per_run", [])
    d5d6 = diag.get("d5_d6_per_seed", [])
    by = _index_rows(rows)
    seeds = list(p.TEST_SEEDS)
    out = {"D1": {}, "D2": {}, "D3": {}, "D4": {}, "classification": {}}
    for arm in p.ARMS:
        train_d = {}
        for d, n_key, c_key in (
            (1, "trainfit_d1_n", "trainfit_d1_correct"),
            (2, "trainfit_d2_n", "trainfit_d2_correct"),
            (3, "trainfit_d3_n", "trainfit_d3_correct"),
        ):
            c = sum(_i(by[arm][s], c_key) for s in seeds)
            n = sum(_i(by[arm][s], n_key) for s in seeds)
            train_d[d] = {"correct": c, "n": n, "acc": c / n}
        val_c = sum(_i(by[arm][s], "val_correct") for s in seeds)
        val_n = sum(_i(by[arm][s], "val_n") for s in seeds)
        held = _arm_pool_heldout(by, arm, seeds)
        d1 = {
            "train_d1": train_d[1],
            "train_d2": train_d[2],
            "train_d3": train_d[3],
            "val_d3_sys": {"correct": val_c, "n": val_n, "acc": val_c / val_n},
            "G_d3": train_d[3]["acc"] - (val_c / val_n),
            "heldout_d4": held["per_depth"]["4"],
            "heldout_d5": held["per_depth"]["5"],
            "heldout_d6": held["per_depth"]["6"],
            "heldout_pooled": {"correct": held["pooled_correct"], "n": held["pooled_n"], "acc": held["pooled_acc"]},
        }
        out["D1"][arm] = d1
        runs = [r for r in per_run if r.get("arm") == arm and not r.get("diverged")]
        if arm != "B" and runs:
            def _pool_probe(key):
                correct = 0
                n = 0
                per_step = {}
                for r in runs:
                    node = r.get("D2", {}).get(key)
                    if not node:
                        continue
                    correct += int(node["correct"])
                    n += int(node["n"])
                    for t, row in node.get("per_step", {}).items():
                        slot = per_step.setdefault(t, {"correct": 0, "n": 0})
                        slot["correct"] += int(row["correct"])
                        slot["n"] += int(row["n"])
                for t, slot in per_step.items():
                    slot["acc"] = slot["correct"] / slot["n"]
                return {"correct": correct, "n": n, "acc": (correct / n) if n else None, "per_step": per_step}

            out["D2"][arm] = {
                "val_d3_sys_zero_shot": _pool_probe("val_d3_sys_zero_shot"),
                "val_d3_sys_ridge": _pool_probe("val_d3_sys_ridge"),
                "heldout_zero_shot": _pool_probe("heldout_zero_shot"),
                "heldout_ridge": _pool_probe("heldout_ridge"),
            }
        else:
            out["D2"][arm] = {"applicable": False}

        if runs:
            def _pool_sc(split):
                match_c = 0
                n = 0
                n_err = 0
                agree = 0
                for r in runs:
                    node = r.get("D3", {}).get(split)
                    if not node:
                        continue
                    match_c += int(node["SC_match_correct"])
                    n += int(node["n"])
                    n_err += int(node["n_err"])
                    agree += int(node["SC_err_agree_correct"])
                return {
                    "SC_match": (match_c / n) if n else None,
                    "SC_match_correct": match_c,
                    "n": n,
                    "n_err": n_err,
                    "SC_err_agree": (agree / n_err) if n_err else None,
                    "SC_err_agree_correct": agree,
                }

            out["D3"][arm] = {"val_d3_sys": _pool_sc("val_d3_sys"), "heldout": _pool_sc("heldout")}

        A = {
            1: train_d[1]["acc"],
            2: train_d[2]["acc"],
            3: val_c / val_n,
            4: held["per_depth"]["4"]["acc"],
            5: held["per_depth"]["5"]["acc"],
            6: held["per_depth"]["6"]["acc"],
        }
        p1 = A[1]
        curve = {}
        for k, acc in A.items():
            curve[str(k)] = {
                "A": acc,
                "p1_pow_k": p1 ** k,
                "A3_geom": (A[3] ** (k / 3.0)) if A[3] > 0 else 0.0,
            }
        out["D4"][arm] = {"A": {str(k): v for k, v in A.items()}, "p1": p1, "curve": curve, "log_slope": p.ols_log_slope(A)}

        val = d1["val_d3_sys"]["acc"]
        g = d1["G_d3"]
        train_d3 = d1["train_d3"]["acc"]
        d2_t12 = None
        if arm != "B" and out["D2"][arm].get("val_d3_sys_ridge"):
            per_step = out["D2"][arm]["val_d3_sys_ridge"]["per_step"]
            ns_c = ns_n = 0
            for t in ("1", "2"):
                if t in per_step:
                    ns_c += per_step[t]["correct"]
                    ns_n += per_step[t]["n"]
            d2_t12 = (ns_c / ns_n) if ns_n else None
        sc = out["D3"].get(arm, {}).get("val_d3_sys", {}).get("SC_match")
        held_d4 = d1["heldout_d4"]["acc"]
        held_pooled = d1["heldout_pooled"]["acc"]
        compositional = (
            val >= 0.50
            and g <= 0.25
            and held_d4 >= 0.35
            and d2_t12 is not None
            and d2_t12 >= 0.35
            and sc is not None
            and sc >= 0.50
        )
        memorisation = train_d3 >= 0.85 and (
            (val < 0.35) or (held_pooled < 0.20) or (d2_t12 is not None and d2_t12 < 0.15)
        )
        label = "Compositional" if compositional else ("Memorisation" if memorisation else "Inconclusive / mixed")
        out["classification"][arm] = {
            "label": label,
            "val_d3_sys": val,
            "G_d3": g,
            "train_d3": train_d3,
            "heldout_d4": held_d4,
            "heldout_pooled": held_pooled,
            "D2_ridge_t1_t2": d2_t12,
            "D3_SC_match": sc,
            "note": "descriptive only; never alters FR0-FR3 or the verdict",
        }

    d5_pool = {"val_d3_sys": {"correct": 0, "n": 0}, "heldout": {"correct": 0, "n": 0}}
    d6_pool = {
        name: {"val_d3_sys": {"correct": 0, "n": 0}, "heldout": {"correct": 0, "n": 0}}
        for name in ("a_start", "b_last_relation", "c_start_last_relation")
    }
    for row in d5d6:
        d5_pool["val_d3_sys"]["correct"] += int(row["d5"]["val_d3_sys"]["correct"])
        d5_pool["val_d3_sys"]["n"] += int(row["d5"]["val_d3_sys"]["n"])
        if row["d5"].get("heldout"):
            d5_pool["heldout"]["correct"] += int(row["d5"]["heldout"]["pooled"]["correct"])
            d5_pool["heldout"]["n"] += int(row["d5"]["heldout"]["pooled"]["n"])
        for name in d6_pool:
            d6_pool[name]["val_d3_sys"]["correct"] += int(row["d6"][name]["val_d3_sys"]["correct"])
            d6_pool[name]["val_d3_sys"]["n"] += int(row["d6"][name]["val_d3_sys"]["n"])
            if row["d6"][name].get("heldout"):
                d6_pool[name]["heldout"]["correct"] += int(row["d6"][name]["heldout"]["pooled"]["correct"])
                d6_pool[name]["heldout"]["n"] += int(row["d6"][name]["heldout"]["pooled"]["n"])
    for block in [d5_pool["val_d3_sys"], d5_pool["heldout"]]:
        block["acc"] = block["correct"] / block["n"] if block["n"] else None
    for name in d6_pool:
        for split in ("val_d3_sys", "heldout"):
            nn = d6_pool[name][split]["n"]
            d6_pool[name][split]["acc"] = d6_pool[name][split]["correct"] / nn if nn else None
    out["D5"] = d5_pool
    out["D6"] = d6_pool
    return out


def write_test_summary() -> dict:
    p.assert_protocol_unchanged()
    rows = p.load_test_score_rows()
    if len(rows) != 200:
        raise RuntimeError(f"expected 200 test score rows, got {len(rows)}")
    shortcut_path = os.path.join(p.RES, "test_shortcut.json")
    if not os.path.exists(shortcut_path):
        raise RuntimeError("missing results/test_shortcut.json")
    with open(shortcut_path) as f:
        shortcut_rows = json.load(f)
    freeze = p.load_frozen_calibration()
    fr0 = evaluate_fr0(rows, shortcut_rows, freeze)
    by = _index_rows(rows)
    full = evaluate_gates_on_seeds(by, list(p.TEST_SEEDS))

    loso = []
    fr1_loso = True
    fr2_loso = True
    fr3_loso = True
    joint_loso = True
    loso_flips = []
    for omit in p.TEST_SEEDS:
        subset = [s for s in p.TEST_SEEDS if s != omit]
        g = evaluate_gates_on_seeds(by, subset)
        rec = {
            "omitted_seed": omit,
            "Delta": g["Delta"],
            "R": g["R"],
            "FR1_core": g["FR1_core"],
            "FR2_core": g["FR2_core"],
            "FR3_core": g["FR3_core"],
            "joint_FR1_FR2": bool(g["FR1_core"] and g["FR2_core"]),
        }
        loso.append(rec)
        if not g["FR1_core"]:
            fr1_loso = False
            loso_flips.append({"seed": omit, "gate": "FR1"})
        if not g["FR2_core"]:
            fr2_loso = False
            loso_flips.append({"seed": omit, "gate": "FR2"})
        if not g["FR3_core"]:
            fr3_loso = False
            loso_flips.append({"seed": omit, "gate": "FR3"})
        if not (g["FR1_core"] and g["FR2_core"]):
            joint_loso = False

    fr1_pass = bool(full["FR1_core"] and fr1_loso)
    fr2_pass = bool(full["FR2_core"] and fr2_loso)
    fr3_pass = bool(full["FR3_core"] and fr3_loso)

    a_f = full["pooled"]["F"]["A"]
    a_s = full["pooled"]["S"]["A"]
    a_t = full["pooled"]["T"]["A"]
    floor = bool(a_f < 0.20 and a_s < 0.20 and a_t < 0.20)
    ceiling = bool(a_f > 0.95 and a_s > 0.95 and a_t > 0.95)
    falsified = bool(
        (full["bootstrap"]["Delta"]["ub"] < 0.02)
        or (full["R"] is not None and full["bootstrap"]["R"]["lb"] >= 0.95)
        or full["F_bits_zero"]
    )
    # If F bits are zero, R interval uses inf; falsification is triggered by bits==0.
    if full["F_bits_zero"]:
        falsified = True

    kill_switch = False
    if not fr0["pass"]:
        verdict = "ASSAY INVALID / INCONCLUSIVE"
        reason = "FR0 failed"
    elif floor or ceiling:
        verdict = "INCONCLUSIVE — RANGE"
        reason = "floor" if floor else "ceiling"
    elif falsified:
        verdict = "FALSIFIED"
        reason = "kill switch"
        kill_switch = True
    elif fr1_pass and fr2_pass and joint_loso:
        verdict = "PRIMARY PASS"
        reason = "FR0, FR1 and FR2 jointly with joint LOSO"
    else:
        verdict = "INCONCLUSIVE"
        reason = "middle zone"

    diag_path = os.path.join(p.RES, "test_diagnostics.json")
    diagnostics = None
    if os.path.exists(diag_path):
        with open(diag_path) as f:
            diagnostics = pool_test_diagnostics(json.load(f), rows)
    hardware = None
    hw_path = os.path.join(p.RES, "test_hardware.json")
    if os.path.exists(hw_path):
        with open(hw_path) as f:
            hardware = json.load(f)

    summary = {
        "stage": "confirmatory_test",
        "protocol_commit": p.PROTOCOL_COMMIT,
        "protocol_blob": p.PROTOCOL_BLOB,
        "test_seeds": p.TEST_SEEDS,
        "budget": p.CAL_BUDGET,
        "frozen_hyperparameters": freeze["_selected_hp"],
        "FR0": fr0,
        "primary": {
            "A": {arm: full["pooled"][arm]["A"] for arm in p.ARMS},
            "Delta": full["Delta"],
            "R": full["R"],
            "C": full["C"],
            "Bits": {arm: full["pooled"][arm]["Bits"] for arm in p.ARMS},
            "E": {arm: full["pooled"][arm]["E"] for arm in p.ARMS},
            "Q": {arm: full["pooled"][arm]["Q"] for arm in p.ARMS},
            "bootstrap": full["bootstrap"],
            "wilcoxon": full["wilcoxon"],
            "holm_primary": full["holm_primary"],
        },
        "FR1": {"pass": fr1_pass, "core": full["FR1_core"], "loso_stable": fr1_loso},
        "FR2": {"pass": fr2_pass, "core": full["FR2_core"], "loso_stable": fr2_loso, "energy_condition": full["energy_condition_FR2"]},
        "FR3": {
            "pass": fr3_pass,
            "core": full["FR3_core"],
            "loso_stable": fr3_loso,
            "Delta_L": full["Delta_L"],
            "R_L": full["R_L"],
            "holm": full["holm_FR3"],
            "never_rescues_primary": True,
            "not_separated_from_locality_if_primary_pass_and_FR3_fail": bool(
                verdict == "PRIMARY PASS" and not fr3_pass
            ),
        },
        "B_context_only": {
            "A": full["pooled"]["B"]["A"],
            "Bits": full["pooled"]["B"]["Bits"],
            "E": full["pooled"]["B"]["E"],
            "val_d3_sys": fr0["conditions"]["1_above_chance"]["arms"]["B"],
        },
        "floor": floor,
        "ceiling": ceiling,
        "joint_LOSO": joint_loso,
        "LOSO": loso,
        "LOSO_flips": loso_flips,
        "verdict": verdict,
        "reason": reason,
        "kill_switch": kill_switch,
        "diagnostics_D1_D6": diagnostics,
        "hardware_secondary": hardware,
        "shortcut": {
            "per_seed": shortcut_rows,
            "pooled_acc": fr0["conditions"]["2_shortcut_band"]["acc"],
        },
        "pooled_heldout": full["pooled"],
        "note_diagnostics_firewalled": "D1-D6 and hardware never pass or fail FR0-FR3 or alter the verdict",
        "deviations": list(p.PRE_RUN_DEVIATIONS),
        "execution_deviations": p.collect_execution_deviations(rows, hardware),
    }
    os.makedirs(p.RES, exist_ok=True)
    with open(os.path.join(p.RES, "test.json"), "w") as f:
        json.dump(p._jsonable(summary), f, indent=2)
    with open(os.path.join(p.RES, "test_summary.json"), "w") as f:
        json.dump(p._jsonable(summary), f, indent=2)
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description="PF-J30 analysis")
    parser.add_argument("--stage", choices=("pilot", "test"), default="pilot")
    args = parser.parse_args(argv)
    if args.stage == "test":
        p.enable_test_stage()
        try:
            summary = write_test_summary()
        finally:
            p.disable_test_stage()
        print(
            json.dumps(
                {
                    "verdict": summary["verdict"],
                    "FR0": summary["FR0"]["pass"],
                    "kill_switch": summary["kill_switch"],
                },
                indent=2,
            )
        )
        return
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
