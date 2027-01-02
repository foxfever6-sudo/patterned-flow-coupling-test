"""PF-J32 standalone analysis: pilot, calibration, and freeze summaries.

This script is a pure-read CLI. It reads cached scores and manifests from
disk and does not import src/pf_j32.py, so it cannot duplicate module-level
stage flags (PF-J30 analysis crash). It does not generate worlds, queries,
or RNG streams, and it does not touch test seeds or tags 15/20/21/22.

A standalone analysis may only be rerun with disclosure (protocol §9).

Exploratory: AI-only audits, no human auditor. Not a conformant pre-registered confirmatory study at this stage.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import sys

import numpy as np

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RES = os.path.join(BASE, "results")

PROTOCOL_SHA256 = "2f85a6d2968a7b7f786d92598243022076384fbd74c02909e80c12999fff19b8"
PROTOCOL_BLOB = "9e2dd02b1a4d6d2a4ff5d94e510f6ba09314cb4a"
PROTOCOL_COMMIT = "69e08bd87167ced320748572929dbf4ef821d652"
PF_J30_SOURCE_COMMIT = "807089b9d96d8098274941a64d6f57015a7dc98b"
PF_J31_SOURCE_COMMIT = "6260184386017925bf27b35c3cbba02361de1a2c"

STREAM_BASE = 2_610_000
PILOT_SEEDS = [24001, 24002, 24003, 24004, 24005]
CAL_SEEDS = list(range(24101, 24111))
TEST_SEEDS = list(range(24201, 24251))
PILOT_BUDGETS = (25_000, 50_000)
TRAIN_DEPTHS = (1, 2, 3)
ARMS = ("F_dir", "L_sym", "L_ring", "S", "F_mod")
PRIMARY_ARMS = ("F_dir", "L_sym", "L_ring", "S")
BAR_ANY = 0.70
BAR_EACH = 0.35
FLOOR = 0.20
PILOT_LR = 3e-3
PILOT_WD = 1e-4
STATUS_QUALIFICATION = (
    "Exploratory: AI-only audits, no human auditor. "
    "Not a conformant pre-registered confirmatory study at this stage."
)
LR_GRID = (3e-4, 1e-3, 3e-3, 1e-2, 2e-2, 3e-2)
WD_GRID = (0.0, 1e-4, 1e-3)
TRIALS_PER_ARM = len(LR_GRID) * len(WD_GRID)
EDGE_LR = (3e-4, 3e-2)
EDGE_WD = (0.0, 1e-3)
PROTOCOL_PLANNING_SD = 0.024690
PROTOCOL_N = 50
N_VAL = 512
C_MAC = 4.6e-12
C_READ = 5.0e-12
C_WRITE = 5.0e-12


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def git_blob_sha1(path: str) -> str:
    data = open(path, "rb").read()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def assert_protocol_unchanged() -> None:
    path = os.path.join(BASE, "PROTOCOL.md")
    digest = sha256_file(path)
    blob = git_blob_sha1(path)
    if digest != PROTOCOL_SHA256:
        raise RuntimeError(f"PROTOCOL.md sha256 {digest} != frozen {PROTOCOL_SHA256}")
    if blob != PROTOCOL_BLOB:
        raise RuntimeError(f"PROTOCOL.md blob {blob} != frozen {PROTOCOL_BLOB}")


def rng_id(seed: int, tag: int) -> int:
    return STREAM_BASE + int(seed) * 100 + int(tag)


def _read_csv(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def _read_json(path: str):
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def trainfit_pooled(rows: list[dict], budget: int) -> dict:
    out = {}
    for arm in ARMS:
        sel = [r for r in rows if r["arm"] == arm and int(r["budget"]) == int(budget)]
        correct = sum(int(r["trainfit_correct"]) for r in sel)
        n = sum(int(r["trainfit_n"]) for r in sel)
        per_depth = {}
        for d in TRAIN_DEPTHS:
            c = sum(int(r[f"trainfit_d{d}_correct"]) for r in sel)
            nd = sum(int(r[f"trainfit_d{d}_n"]) for r in sel)
            per_depth[str(d)] = {"correct": c, "n": nd, "acc": c / nd}
        out[arm] = {"correct": correct, "n": n, "acc": correct / n, "per_depth": per_depth}
    return out


def pooled_val(rows: list[dict], budget: int) -> dict:
    out = {}
    for arm in ARMS:
        sel = [r for r in rows if r["arm"] == arm and int(r["budget"]) == int(budget)]
        if len(sel) != len(PILOT_SEEDS):
            raise RuntimeError(
                f"expected {len(PILOT_SEEDS)} pilot seeds for {arm} budget {budget}, got {len(sel)}"
            )
        correct = sum(int(r["val_correct"]) for r in sel)
        n = sum(int(r["val_n"]) for r in sel)
        out[arm] = {"correct": correct, "n": n, "acc": correct / n}
    return out


def pooled_train_d1(rows: list[dict], budget: int) -> dict:
    out = {}
    for arm in ARMS:
        sel = [r for r in rows if r["arm"] == arm and int(r["budget"]) == int(budget)]
        correct = sum(int(r["trainfit_d1_correct"]) for r in sel)
        n = sum(int(r["trainfit_d1_n"]) for r in sel)
        out[arm] = {"correct": correct, "n": n, "acc": correct / n}
    return out


def bars_for_budget(pooled: dict) -> dict:
    bar_a = any(pooled[arm]["acc"] >= BAR_ANY for arm in PRIMARY_ARMS)
    bar_b = all(pooled[arm]["acc"] >= BAR_EACH for arm in PRIMARY_ARMS)
    return {
        "bar_a_0_70_at_least_one_primary_val_d3_sys": bool(bar_a),
        "bar_b_0_35_each_primary_val_d3_sys": bool(bar_b),
        "all_bars_met": bool(bar_a and bar_b),
        "F_mod_reported_only": pooled["F_mod"]["acc"],
        "accuracies_val_d3_sys": {arm: pooled[arm]["acc"] for arm in ARMS},
    }


def trained_budgets(rows: list[dict]) -> list[int]:
    present = sorted({int(r["budget"]) for r in rows})
    return [b for b in PILOT_BUDGETS if b in present]


def select_budget(rows: list[dict]) -> dict:
    """Step 1 per trained budget. Joint selection is applied with floor checks."""
    per_budget = {}
    step1_pass = []
    for budget in trained_budgets(rows):
        pooled = pooled_val(rows, budget)
        pooled_d1 = pooled_train_d1(rows, budget)
        bars = bars_for_budget(pooled)
        per_budget[str(budget)] = {
            "pooled_val_d3_sys": pooled,
            "pooled_train_d1": pooled_d1,
            "bars": bars,
        }
        if bars["all_bars_met"]:
            step1_pass.append(int(budget))
    return {
        "per_budget": per_budget,
        "step1_passing_budgets": step1_pass,
        "selected_budget": None,
    }


def floor_for_budget(held_rows: list[dict], budget: int) -> dict:
    rows_b = [r for r in held_rows if int(r["budget"]) == int(budget)]
    expected_held = len(ARMS) * len(PILOT_SEEDS)
    if len(rows_b) != expected_held:
        raise RuntimeError(
            f"expected {expected_held} held-out rows at budget {budget}, got {len(rows_b)}"
        )
    per_arm = {}
    per_arm_depth = {}
    for arm in ARMS:
        sel = [r for r in rows_b if r["arm"] == arm]
        correct = sum(int(r["heldout_correct"]) for r in sel)
        n = sum(int(r["heldout_n"]) for r in sel)
        per_arm[arm] = {"correct": correct, "n": n, "acc": correct / n}
        per_arm_depth[arm] = {}
        for d in (4, 5, 6):
            c = sum(int(r[f"heldout_d{d}_correct"]) for r in sel)
            nd = sum(int(r[f"heldout_d{d}_n"]) for r in sel)
            per_arm_depth[arm][str(d)] = {"correct": c, "n": nd, "acc": c / nd}
    # Pass/fail on the 0.20 floor only; never compares arms.
    floor_fail = all(per_arm[arm]["acc"] < FLOOR for arm in PRIMARY_ARMS)
    return {
        "ran": True,
        "budget": int(budget),
        "n_queries": 5000,
        "per_arm": per_arm,
        "per_arm_depth": per_arm_depth,
        "outcome": "FAIL" if floor_fail else "PASS",
        "rule": (
            "FAIL iff every one of F_dir, L_sym, L_ring and S is < 0.20 "
            "pooled over pilot seeds and depths 4-6"
        ),
    }


def joint_select(rows: list[dict], held_rows: list[dict]) -> dict:
    """Smallest budget passing both Step 1 and Step 2. Sequential; no arm comparison."""
    selection = select_budget(rows)
    trained = trained_budgets(rows)
    budget_a, budget_b = PILOT_BUDGETS
    if budget_a not in trained:
        raise RuntimeError("budget 25000 must be trained first")
    step1_a = selection["per_budget"][str(budget_a)]["bars"]["all_bars_met"]
    floors = {}
    selected = None
    step2_budgets = []

    if step1_a:
        floors[str(budget_a)] = floor_for_budget(held_rows, budget_a)
        step2_budgets.append(int(budget_a))
        if floors[str(budget_a)]["outcome"] == "PASS":
            selected = int(budget_a)
            if budget_b in trained:
                raise RuntimeError("budget 50000 was trained even though 25000 passed both gates")
            extra = [r for r in held_rows if int(r["budget"]) != int(budget_a)]
            if extra:
                raise RuntimeError("held-out rows exist for a budget that should not have been evaluated")
        else:
            if budget_b not in trained:
                raise RuntimeError("budget 50000 must be trained after 25000 fails Step 2")
    else:
        if any(int(r["budget"]) == int(budget_a) for r in held_rows):
            raise RuntimeError("tag 13 rows exist for budget 25000 which failed Step 1")
        if budget_b not in trained:
            raise RuntimeError("budget 50000 must be trained after 25000 fails Step 1")

    if selected is None and budget_b in trained:
        step1_b = selection["per_budget"][str(budget_b)]["bars"]["all_bars_met"]
        if step1_b:
            floors[str(budget_b)] = floor_for_budget(held_rows, budget_b)
            step2_budgets.append(int(budget_b))
            if floors[str(budget_b)]["outcome"] == "PASS":
                selected = int(budget_b)
        else:
            if any(int(r["budget"]) == int(budget_b) for r in held_rows):
                raise RuntimeError("tag 13 rows exist for budget 50000 which failed Step 1")

    if not step2_budgets and held_rows:
        raise RuntimeError("held-out floor CSV exists but no budget met the Step 1 bars")

    selection["selected_budget"] = selected
    selection["floors_by_budget"] = floors
    selection["budgets_trained"] = trained
    selection["budgets_evaluated_step2"] = step2_budgets
    return selection


def ols_log_slope(acc_by_depth: dict) -> dict:
    used = []
    omitted = []
    for k in sorted(acc_by_depth):
        a = acc_by_depth[k]
        if a is None:
            omitted.append(k)
            continue
        if a == 0.0:
            omitted.append(k)
            continue
        used.append((k, math.log(a)))
    if len(used) < 2:
        return {"slope": None, "used_depths": [k for k, _ in used], "omitted_zero_or_missing": omitted}
    xs = np.array([k for k, _ in used], dtype=np.float64)
    ys = np.array([y for _, y in used], dtype=np.float64)
    xbar = xs.mean()
    ybar = ys.mean()
    denom = np.sum((xs - xbar) ** 2)
    slope = float(np.sum((xs - xbar) * (ys - ybar)) / denom)
    return {"slope": slope, "used_depths": [k for k, _ in used], "omitted_zero_or_missing": omitted}


def pool_diagnostics(diag: dict, rows: list[dict], held_rows: list[dict], selected) -> dict:
    per_run = diag.get("per_run", [])
    d5d6 = diag.get("d5_d6_per_seed", [])
    out = {}
    held_budgets = {int(r["budget"]) for r in held_rows}
    for budget in trained_budgets(rows):
        include_h = int(budget) in held_budgets
        budget_block = {"D1": {}, "D2": {}, "D3": {}, "D4": {}, "classification": {}}
        trainfit = trainfit_pooled(rows, budget)
        pooled = pooled_val(rows, budget)
        held_by_arm = {}
        if include_h and held_rows:
            for arm in ARMS:
                sel = [r for r in held_rows if r["arm"] == arm and int(r["budget"]) == int(budget)]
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

        for arm in ARMS:
            d1 = {
                "train_d1": trainfit[arm]["per_depth"]["1"],
                "train_d2": trainfit[arm]["per_depth"]["2"],
                "train_d3": trainfit[arm]["per_depth"]["3"],
                "val_d3_sys": pooled[arm],
                "G_d3": trainfit[arm]["per_depth"]["3"]["acc"] - pooled[arm]["acc"],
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
            if runs:
                def _pool_probe(key_path, _runs=runs):
                    correct = 0
                    n = 0
                    per_step = {}
                    for r in _runs:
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

                def _pool_sc(getter, _runs=runs):
                    match_c = 0
                    n = 0
                    n_err = 0
                    agree = 0
                    for r in _runs:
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
            else:
                budget_block["D2"][arm] = {"applicable": True, "diverged_or_missing": True}
                budget_block["D3"][arm] = {"diverged_or_missing": True}

            A = {
                1: trainfit[arm]["per_depth"]["1"]["acc"],
                2: trainfit[arm]["per_depth"]["2"]["acc"],
                3: pooled[arm]["acc"],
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
                "log_slope": ols_log_slope(A),
            }

            val = pooled[arm]["acc"]
            g = d1["G_d3"]
            train_d3 = trainfit[arm]["per_depth"]["3"]["acc"]
            d2_t12 = None
            if arm in budget_block["D2"] and budget_block["D2"][arm].get("val_d3_sys_ridge"):
                per_step = budget_block["D2"][arm]["val_d3_sys_ridge"]["per_step"]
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
    if d5_pool["val_d3_sys"]["n"]:
        d5_pool["val_d3_sys"]["acc"] = d5_pool["val_d3_sys"]["correct"] / d5_pool["val_d3_sys"]["n"]
    if any_held:
        held_d5["acc"] = held_d5["correct"] / held_d5["n"]
        d5_pool["heldout"] = held_d5
    for name in d6_pool:
        if d6_pool[name]["val_d3_sys"]["n"]:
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
        for budget in trained_budgets(rows):
            pooled = selection["per_budget"][str(budget)]["pooled_val_d3_sys"]
            d1 = selection["per_budget"][str(budget)]["pooled_train_d1"]
            fit = trainfit_pooled(rows, budget)
            for arm in ARMS:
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
                        "bar_role": "reported_only" if arm == "F_mod" else "enters_pilot_bars",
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


def verify_cache_manifest(stage: str) -> dict:
    """N1: verify SHA-256 checksums in the stage cache manifest before reading scores."""
    path = os.path.join(RES, f"{stage}_cache_manifest.json")
    if not os.path.exists(path):
        raise RuntimeError(f"missing {stage} cache manifest: {path}")
    with open(path) as f:
        manifest = json.load(f)
    mismatches = []
    for item in manifest.get("files", []):
        fpath = item["path"]
        if not os.path.isabs(fpath):
            fpath = os.path.join(BASE, fpath)
        if not os.path.exists(fpath):
            mismatches.append({"path": item["path"], "error": "missing"})
            continue
        digest = sha256_file(fpath)
        if digest != item["sha256"]:
            mismatches.append({"path": item["path"], "expected": item["sha256"], "got": digest})
    if mismatches:
        raise RuntimeError(f"{stage} cache manifest SHA-256 mismatch: {mismatches}")
    return manifest


def write_summary() -> dict:
    assert_protocol_unchanged()
    verify_cache_manifest("pilot")
    rows = _read_csv(os.path.join(RES, "pilot_scores.csv"))
    trained = trained_budgets(rows)
    expected_rows = len(ARMS) * len(PILOT_SEEDS) * len(trained)
    if len(trained) not in (1, 2) or len(rows) != expected_rows:
        raise RuntimeError(
            f"expected {len(ARMS) * len(PILOT_SEEDS)} score rows per trained budget "
            f"in {{25000}} or {{25000, 50000}}, got {len(rows)} rows for budgets {trained}"
        )
    held_rows = _read_csv(os.path.join(RES, "pilot_heldout_floor.csv"))
    selection = joint_select(rows, held_rows)
    selected = selection["selected_budget"]
    trainfit = {str(b): trainfit_pooled(rows, b) for b in trained}

    tag13_generated = bool(selection["budgets_evaluated_step2"])
    floor = {
        "ran": tag13_generated,
        "reason": (
            None
            if tag13_generated
            else "no budget met the Step 1 bars; held-out pilot queries were not generated"
        ),
        "outcome": (
            "PASS" if selected is not None else ("FAIL" if tag13_generated else None)
        ),
        "per_budget": selection["floors_by_budget"],
        "selected_budget": selected,
        "rule": (
            "FAIL iff every one of F_dir, L_sym, L_ring and S is < 0.20 "
            "pooled over pilot seeds and depths 4-6"
        ),
    }

    if selected is not None:
        overall = "PASS"
        stop_reason = None
    elif not selection["step1_passing_budgets"]:
        overall = "FAIL"
        stop_reason = "no listed budget met the Step 1 bars; redesign required"
    else:
        overall = "FAIL"
        stop_reason = "no listed budget passed both Step 1 and Step 2; redesign required"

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
    for seed in PILOT_SEEDS:
        rng_ids[str(seed)] = {
            "world_tag12": rng_id(seed, 12),
            "heldback_select_tag14": rng_id(seed, 14),
            "train_candidates_and_order_tag6": rng_id(seed, 6),
            "val_candidates_tag7": rng_id(seed, 7),
            "F_dir_init_tag1": rng_id(seed, 1),
            "S_init_tag9": rng_id(seed, 9),
            "L_sym_init_tag10": rng_id(seed, 10),
            "L_ring_init_tag11": rng_id(seed, 11),
            "F_mod_init_tag5": rng_id(seed, 5),
            "F_mod_mask_tag2": rng_id(seed, 2),
            "S_rewire_tag3": rng_id(seed, 3),
            "deterministic_masks_tag4": "reserved_not_drawn",
            "D5_tag16": rng_id(seed, 16),
            "D6_tag17": rng_id(seed, 17),
        }
        if floor["ran"]:
            rng_ids[str(seed)]["pilot_heldout_tag13"] = rng_id(seed, 13)
        rng_ids[str(seed)]["confirmatory_heldout_tag20"] = "sealed_not_drawn"

    diag_path = os.path.join(RES, "pilot_diagnostics.json")
    diagnostics = None
    if os.path.exists(diag_path):
        with open(diag_path) as f:
            diagnostics = pool_diagnostics(json.load(f), rows, held_rows, selected)

    run_info = _read_json(os.path.join(RES, "pilot_run_info.json")) or {}
    deviations = list(run_info.get("execution_deviations") or [])

    write_pooled_csv(rows, selection)
    write_val_per_seed(rows)

    summary = {
        "stage": "learnability_pilot",
        "protocol_commit": PROTOCOL_COMMIT,
        "protocol_blob": PROTOCOL_BLOB,
        "protocol_sha256": PROTOCOL_SHA256,
        "pf_j30_source_commit": PF_J30_SOURCE_COMMIT,
        "pf_j31_source_commit": PF_J31_SOURCE_COMMIT,
        "pilot_seeds": PILOT_SEEDS,
        "calibration_seeds": CAL_SEEDS,
        "test_seeds": TEST_SEEDS,
        "calibration_seeds_touched": False,
        "test_seeds_touched": False,
        "tag20_touched": False,
        "tag13_generated": bool(floor["ran"]),
        "lr": PILOT_LR,
        "wd": PILOT_WD,
        "budgets": list(PILOT_BUDGETS),
        "budgets_trained": trained,
        "budgets_evaluated_step2": selection["budgets_evaluated_step2"],
        "pooled_by_budget": {str(b): selection["per_budget"][str(b)] for b in trained},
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
        "execution_deviations": deviations,
        "analysis_standalone": True,
        "analysis_imports_pf_j32": False,
        "status_qualification": STATUS_QUALIFICATION,
    }
    os.makedirs(RES, exist_ok=True)
    with open(os.path.join(RES, "pilot_summary.json"), "w") as f:
        json.dump(summary, f, indent=2)
    with open(os.path.join(RES, "pilot.json"), "w") as f:
        json.dump(summary, f, indent=2)
    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    if run_info:
        run_info["pilot_outcome"] = overall
        run_info["selected_budget"] = selected
        run_info["stop_reason"] = stop_reason
        run_info["floor_check_ran"] = bool(floor["ran"])
        run_info["floor_check_outcome"] = floor.get("outcome")
        run_info["tag13_generated"] = bool(floor["ran"])
        run_info["execution_deviations"] = deviations
        run_info["standalone_analysis_ran"] = True
        run_info["status_qualification"] = STATUS_QUALIFICATION
        with open(os.path.join(RES, "pilot_run_info.json"), "w") as f:
            json.dump(run_info, f, indent=2)
    return summary


def hp_key(lr, wd) -> tuple[str, str]:
    return (f"{float(lr):.8g}", f"{float(wd):.8g}")


def grid_configs() -> list[tuple[float, float]]:
    return [(float(lr), float(wd)) for lr in LR_GRID for wd in WD_GRID]


def sample_sd(xs) -> float:
    arr = np.asarray(xs, dtype=np.float64)
    if arr.size < 2:
        return float("nan")
    return float(arr.std(ddof=1))


def delivered_bits_per_item(error_rate: float, k: int = 8) -> float:
    e = float(error_rate)
    if e >= 1.0 - 1.0 / k:
        return 0.0
    if e <= 0.0:
        return math.log2(k)
    hb = -e * math.log2(e) - (1.0 - e) * math.log2(1.0 - e)
    b = math.log2(k) - hb - e * math.log2(k - 1)
    return 0.0 if b < 0.0 else b


def _is_edge(lr: float, wd: float) -> bool:
    return float(lr) in EDGE_LR or float(wd) in EDGE_WD


def select_calibration_hyperparameters(rows: list[dict]) -> dict:
    selected = {}
    for arm in ARMS:
        scored = []
        for t_i, (lr, wd) in enumerate(grid_configs()):
            accs = []
            for seed in CAL_SEEDS:
                match = [
                    r for r in rows
                    if r["arm"] == arm
                    and int(r["seed"]) == seed
                    and hp_key(r["lr"], r["wd"]) == hp_key(lr, wd)
                ]
                if len(match) != 1:
                    raise RuntimeError(f"missing/duplicate score {arm} seed={seed} lr={lr} wd={wd}")
                acc = float(match[0]["val_acc"])
                diverged = str(match[0]["diverged"]).lower() in ("true", "1")
                if diverged or (not math.isfinite(acc)):
                    acc = 0.0
                accs.append(acc)
            scored.append(
                {
                    "trial_index": t_i,
                    "lr": lr,
                    "wd": wd,
                    "mean_val_acc": float(np.mean(accs)),
                    "per_seed_val_acc": {str(s): a for s, a in zip(CAL_SEEDS, accs)},
                    "sd_val_acc": sample_sd(accs),
                    "edge": _is_edge(lr, wd),
                    "interior": not _is_edge(lr, wd),
                }
            )
        scored_sorted = sorted(scored, key=lambda d: (-d["mean_val_acc"], d["lr"], d["wd"]))
        best = scored_sorted[0]
        interior = [d for d in scored_sorted if d["interior"]]
        runner = interior[0] if interior else None
        selected[arm] = {
            "lr_star": best["lr"],
            "wd_star": best["wd"],
            "mean_val_acc": best["mean_val_acc"],
            "sd_val_acc": best["sd_val_acc"],
            "per_seed_val_acc": best["per_seed_val_acc"],
            "lr_edge": best["lr"] in EDGE_LR,
            "wd_edge": best["wd"] in EDGE_WD,
            "edge_selection": bool(best["edge"]),
            "runner_up_interior": (
                None
                if runner is None
                else {
                    "lr": runner["lr"],
                    "wd": runner["wd"],
                    "mean_val_acc": runner["mean_val_acc"],
                    "validation_gap": best["mean_val_acc"] - runner["mean_val_acc"],
                }
            ),
            "grid": scored,
        }
    return selected


def calibration_between_seed_sds(selected: dict) -> dict:
    n_mac = 3 * (256 * 256 + 256 * 36) + 32 * 256
    e_item = C_MAC * n_mac + C_READ * (2 * n_mac) + C_WRITE * n_mac
    e_run = e_item * N_VAL
    arm_sd = {}
    for arm in ARMS:
        accs = [selected[arm]["per_seed_val_acc"][str(s)] for s in CAL_SEEDS]
        bits = [N_VAL * delivered_bits_per_item(1.0 - a) for a in accs]
        eta = [(b / e_run) if e_run > 0 else 0.0 for b in bits]
        arm_sd[arm] = {
            "sd_val_acc": sample_sd(accs),
            "mean_val_acc": float(np.mean(accs)),
            "sd_bits_cal_val": sample_sd(bits),
            "sd_eta_cal_val": sample_sd(eta),
            "limitation": "estimated on val_d3_sys (512 items/seed), not held-out depths 4-6",
        }
    return arm_sd


def n50_sensitivity_check(selected: dict) -> dict:
    paired = {}
    for ctrl in ("L_sym", "L_ring", "S"):
        diffs = [
            selected["F_dir"]["per_seed_val_acc"][str(s)] - selected[ctrl]["per_seed_val_acc"][str(s)]
            for s in CAL_SEEDS
        ]
        sd = sample_sd(diffs)
        se = (sd / math.sqrt(PROTOCOL_N)) if math.isfinite(sd) else float("nan")
        paired[f"F_dir_minus_{ctrl}"] = {
            "sd_paired_val_acc": sd,
            "mean_paired_val_acc": float(np.mean(diffs)),
            "se_n50": se,
            "ci95_halfwidth_n50": (1.959963984540054 * se) if math.isfinite(se) else None,
        }
    plan_se = PROTOCOL_PLANNING_SD / math.sqrt(PROTOCOL_N)
    return {
        "protocol_design": {
            "n": PROTOCOL_N,
            "planning_sd_from_pf_j30": PROTOCOL_PLANNING_SD,
            "planning_se": plan_se,
            "planning_ci95_halfwidth": 1.959963984540054 * plan_se,
        },
        "from_calibration_sds": paired,
        "cannot_change_n_or_thresholds": True,
        "reported_only": True,
        "limitation": (
            "SDs and this sensitivity check use val_d3_sys accuracy on calibration "
            "seeds 24101-24110. Held-out depths 4-6 were not generated. "
            "Protocol n=50 and all thresholds stay fixed."
        ),
    }


def write_calibration_summary() -> dict:
    assert_protocol_unchanged()
    verify_cache_manifest("calibration")
    rows = _read_csv(os.path.join(RES, "calibration_scores.csv"))
    expected = len(ARMS) * TRIALS_PER_ARM * len(CAL_SEEDS)
    if len(rows) != expected:
        raise RuntimeError(f"expected {expected} calibration rows, got {len(rows)}")
    seeds_seen = sorted({int(r["seed"]) for r in rows})
    if seeds_seen != list(CAL_SEEDS):
        raise RuntimeError(f"unexpected calibration seeds: {seeds_seen}")
    if any(int(r["seed"]) in TEST_SEEDS for r in rows):
        raise RuntimeError("test seed found in calibration scores")
    pilot = _read_json(os.path.join(RES, "pilot_summary.json")) or {}
    budget = int(pilot.get("selected_budget"))
    if budget != 25_000:
        raise RuntimeError(f"pilot-selected budget {budget} != 25000")
    if {int(r["budget"]) for r in rows} != {budget}:
        raise RuntimeError("calibration rows are not exclusively at the pilot-selected budget")
    selected = select_calibration_hyperparameters(rows)
    run_info = _read_json(os.path.join(RES, "calibration_run_info.json")) or {}
    runner = _read_json(os.path.join(RES, "calibration_runner.json"))
    if not runner:
        raise RuntimeError("missing immutable runner record results/calibration_runner.json")
    deviations = list(run_info.get("execution_deviations") or runner.get("execution_deviations") or [])
    nonfinite = [
        {
            "arm": r["arm"],
            "seed": int(r["seed"]),
            "lr": float(r["lr"]),
            "wd": float(r["wd"]),
            "reason": r.get("reason"),
            "diverge_step": r.get("diverge_step"),
        }
        for r in rows
        if str(r["diverged"]).lower() in ("true", "1")
    ]
    diag_blob = _read_json(os.path.join(RES, "calibration_diagnostics.json")) or {}
    inv = _read_json(os.path.join(RES, "seed24101_invariants.json")) or {}
    record = {
        "stage": "calibration",
        "protocol_commit": PROTOCOL_COMMIT,
        "protocol_blob": PROTOCOL_BLOB,
        "protocol_sha256": PROTOCOL_SHA256,
        "analysis_plan_reference": (
            f"PROTOCOL.md Sections 6-8 at commit {PROTOCOL_COMMIT} (blob {PROTOCOL_BLOB})"
        ),
        "pilot_budget": budget,
        "cal_seeds": list(CAL_SEEDS),
        "pilot_seeds": list(PILOT_SEEDS),
        "test_seeds": list(TEST_SEEDS),
        "test_seeds_status": "reserved/unused",
        "test_seeds_touched": False,
        "calibration_seeds_touched": True,
        "test_stage_ran": False,
        "heldout_test_items_generated": False,
        "tag13_instantiated": False,
        "tag15_instantiated": False,
        "tag20_instantiated": False,
        "tag21_instantiated": False,
        "tag22_instantiated": False,
        "heldout_depth_4_6_generated_on_calibration_seeds": False,
        "cal_evals_total": len(rows),
        "cal_evals_distinct_per_arm": {arm: TRIALS_PER_ARM for arm in ARMS},
        "grid": {"lr": list(LR_GRID), "wd": list(WD_GRID), "n_trials_per_arm": TRIALS_PER_ARM},
        "selection_rule": (
            "mean val_d3_sys accuracy (512 queries/seed, K=8) averaged equally over "
            "calibration seeds 24101-24110; ties take lower lr, then lower wd; "
            "non-finite runs score 0 and are never rerun"
        ),
        "selected": selected,
        "edge_handling": {
            arm: {
                "edge_selection": selected[arm]["edge_selection"],
                "lr_edge": selected[arm]["lr_edge"],
                "wd_edge": selected[arm]["wd_edge"],
                "runner_up_interior": selected[arm]["runner_up_interior"],
            }
            for arm in ARMS
        },
        "between_seed_sd": calibration_between_seed_sds(selected),
        "n50_sensitivity": n50_sensitivity_check(selected),
        "diagnostics_D1_D6": runner.get("diagnostics_D1_D6", diag_blob.get("pooled")),
        "invariants_seed24101_pass": runner.get("invariants_seed24101_pass", inv.get("pass")),
        "energy_constants": runner.get("energy_constants") or {
            "c_MAC_J": C_MAC,
            "c_read_J": C_READ,
            "c_write_J": C_WRITE,
            "E_seed_J": 0.0224587776,
            "E_total_n50_J": 1.1229388800,
            "memory_rule": "each counted MAC charged two 32-bit reads and one 32-bit write",
        },
        "nonfinite_runs": nonfinite,
        "n_score_rows": len(rows),
        "wall_clock_calibration_s": runner.get("wall_clock_calibration_s", run_info.get("wall_clock_stage_s")),
        "wall_clock_training_s": runner.get("wall_clock_training_s", run_info.get("wall_clock_training_s")),
        "wall_clock_start_utc": runner.get("wall_clock_start_utc", run_info.get("started_utc")),
        "wall_clock_end_utc": runner.get("wall_clock_end_utc", run_info.get("ended_utc")),
        "execution_deviations": deviations,
        "analysis_standalone": True,
        "analysis_imports_pf_j32": False,
        "status_qualification": STATUS_QUALIFICATION,
        "code_sha256": {
            "src/pf_j32.py": sha256_file(os.path.join(BASE, "src", "pf_j32.py")),
            "src/analyze.py": sha256_file(os.path.join(BASE, "src", "analyze.py")),
            "PROTOCOL.md": sha256_file(os.path.join(BASE, "PROTOCOL.md")),
        },
        "code_git_blob": {
            "src/pf_j32.py": git_blob_sha1(os.path.join(BASE, "src", "pf_j32.py")),
            "src/analyze.py": git_blob_sha1(os.path.join(BASE, "src", "analyze.py")),
            "PROTOCOL.md": git_blob_sha1(os.path.join(BASE, "PROTOCOL.md")),
        },
    }
    with open(os.path.join(RES, "calibration.json"), "w") as f:
        json.dump(record, f, indent=2)
    if run_info:
        run_info["execution_deviations"] = deviations
        run_info["standalone_analysis_ran"] = True
        run_info["status_qualification"] = STATUS_QUALIFICATION
        with open(os.path.join(RES, "calibration_run_info.json"), "w") as f:
            json.dump(run_info, f, indent=2)
    return record


def write_freeze() -> dict:
    assert_protocol_unchanged()
    verify_cache_manifest("calibration")
    cal = _read_json(os.path.join(RES, "calibration.json"))
    if not cal:
        cal = write_calibration_summary()
    freeze = {
        "stage": "calibration_freeze",
        "protocol_commit": PROTOCOL_COMMIT,
        "protocol_blob": PROTOCOL_BLOB,
        "protocol_sha256": PROTOCOL_SHA256,
        "analysis_plan_reference": cal["analysis_plan_reference"],
        "code_git_blob": {
            "src/pf_j32.py": git_blob_sha1(os.path.join(BASE, "src", "pf_j32.py")),
            "src/analyze.py": git_blob_sha1(os.path.join(BASE, "src", "analyze.py")),
            "PROTOCOL.md": git_blob_sha1(os.path.join(BASE, "PROTOCOL.md")),
        },
        "code_sha256": {
            "src/pf_j32.py": sha256_file(os.path.join(BASE, "src", "pf_j32.py")),
            "src/analyze.py": sha256_file(os.path.join(BASE, "src", "analyze.py")),
            "PROTOCOL.md": sha256_file(os.path.join(BASE, "PROTOCOL.md")),
        },
        "pilot_budget": cal["pilot_budget"],
        "selected_hyperparameters": {
            arm: {"lr": cal["selected"][arm]["lr_star"], "wd": cal["selected"][arm]["wd_star"]}
            for arm in ARMS
        },
        "edge_handling": cal["edge_handling"],
        "between_seed_sd": cal["between_seed_sd"],
        "n50_sensitivity": cal["n50_sensitivity"],
        "energy_constants": {
            "c_MAC_J": C_MAC,
            "c_read_J": C_READ,
            "c_write_J": C_WRITE,
            "E_seed_J": 0.0224587776,
            "E_total_n50_J": 1.1229388800,
        },
        "pilot_seeds": list(PILOT_SEEDS),
        "cal_seeds": list(CAL_SEEDS),
        "test_seeds": list(TEST_SEEDS),
        "tag20_generated": False,
        "test_seeds_touched": False,
        "execution_deviations": list(cal.get("execution_deviations") or []),
        "status_qualification": STATUS_QUALIFICATION,
    }
    with open(os.path.join(RES, "freeze.json"), "w") as f:
        json.dump(freeze, f, indent=2)
    return freeze


def main(argv=None):
    parser = argparse.ArgumentParser(description="PF-J32 standalone analysis")
    parser.add_argument("--stage", choices=("pilot", "calibration", "freeze"), default="pilot")
    args = parser.parse_args(argv)
    if args.stage == "pilot":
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
        return
    if args.stage == "calibration":
        record = write_calibration_summary()
        print(json.dumps({"stage": "calibration", "pilot_budget": record["pilot_budget"], "n_score_rows": record["n_score_rows"]}, indent=2))
        return
    freeze = write_freeze()
    print(json.dumps({"stage": "freeze", "pilot_budget": freeze["pilot_budget"], "tag20_generated": False}, indent=2))


if __name__ == "__main__":
    main()
