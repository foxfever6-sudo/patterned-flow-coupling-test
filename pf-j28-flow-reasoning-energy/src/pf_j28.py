"""PF-J28: Organised Flow vs Shuffled, Static & Local Controls (Joules per Bit).

Implements frozen PROTOCOL.md at commit 404ed233b982c2303933efb9c27e0dbb9ffcbe1a
(blob 9f787577f389e934da953b7e48d2d7f351d7dfea).

This module implements every arm, the task generator, counted-operation modelled
energy, bits/eta, the 6-trial tuning grid, and the selection rule. The default
CLI runs seed-20101 structural invariants and then the CALIBRATION stage only
(seeds 20101-20110, depths 2-4). The confirmatory TEST stage is present and
hard-disabled: it refuses to run, never instantiates test-seed RNGs, and never
generates depths 6-8.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("PYTHONHASHSEED", "0")

import numpy as np

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RES = os.path.join(BASE, "results")
CACHE = os.environ.get("PF_J28_CACHE", "/tmp/pf_j28_cache")

PROTOCOL_COMMIT = "404ed233b982c2303933efb9c27e0dbb9ffcbe1a"
PROTOCOL_BLOB = "9f787577f389e934da953b7e48d2d7f351d7dfea"

STREAM_BASE = 2_210_000
CAL_SEEDS = list(range(20101, 20111))
TEST_SEEDS = list(range(20201, 20241))  # reserved / unused
INVARIANT_SEED = 20101

N_ENT = 16
N_REL = 4
K_ANS = 8
N_UNITS = 256
N_MOD = 8
MOD_SIZE = 32
N_RNN_STEPS = 8
ALPHA = 0.5
INPUT_DIM = 1072
N_NNZ_W = 2944
B_HIDDEN = 216

N_TRAIN = 50_000
N_VAL = 2_000
N_TEST_ITEMS = 3_000  # declared; never generated in this calibration freeze
TRAIN_DEPTH_COUNTS = {2: 16_667, 3: 16_667, 4: 16_666}
VAL_DEPTH_COUNTS = {2: 667, 3: 667, 4: 666}
TEST_DEPTHS = (6, 7, 8)  # sealed

BATCH = 128
N_STEPS = 20_000
ADAM_BETA1 = 0.9
ADAM_BETA2 = 0.999
ADAM_EPS = 1e-8

LR_GRID = (1e-3, 3e-3, 1e-2)
WD_GRID = (0.0, 1e-4)
TRIALS_PER_ARM = 6

C_MAC = 4.6e-12
C_READ = 5.0e-12
C_WRITE = 5.0e-12

ARMS = ("F", "S", "T", "L", "B")
INIT_TAG = {"F": 1, "S": 9, "T": 10, "L": 11, "B": 5}

# Frozen counted MACs per inference (Section 10.5).
FROZEN_MACS = {"F": 2_723_840, "S": 2_723_840, "T": 2_723_840, "L": 2_723_840, "B": 281_664}
FROZEN_PARAMS = {"F": 281_744, "S": 281_744, "T": 281_744, "L": 281_744, "B": 282_112}

TEST_STAGE_ENABLED = False  # hard-disabled for this freeze


class TestStageDisabled(RuntimeError):
    pass


class ForbiddenSeed(RuntimeError):
    pass


def grid_configs():
    cfgs = []
    for lr in LR_GRID:
        for wd in WD_GRID:
            cfgs.append((float(lr), float(wd)))
    if len(cfgs) != TRIALS_PER_ARM:
        raise RuntimeError("tuning grid is not exactly 6 trials")
    return cfgs


def rng_id(seed: int, tag: int) -> int:
    if not (1 <= tag <= 99):
        raise ValueError(f"tag {tag} outside 1..99")
    return STREAM_BASE + int(seed) * 100 + int(tag)


def assert_seed_allowed(seed: int, tag: int, *, allow_bootstrap: bool = False) -> None:
    seed = int(seed)
    tag = int(tag)
    if seed in TEST_SEEDS:
        raise ForbiddenSeed(
            f"refusing test seed {seed} (tag={tag}): test seeds 20201-20240 are reserved/unused"
        )
    if seed not in CAL_SEEDS:
        raise ForbiddenSeed(f"refusing undeclared seed {seed}")
    if tag == 20:
        raise ForbiddenSeed("refusing tag=20: held-out test data is sealed until the final freeze")
    if tag == 8:
        raise ForbiddenSeed("refusing tag=8: training-depth validity data is for confirmatory seeds only")
    if tag == 22:
        raise ForbiddenSeed("refusing tag=22: hardware interleaving is not part of calibration")
    if tag == 21 and not allow_bootstrap:
        raise ForbiddenSeed("tag=21 is reserved for the paired bootstrap after the test freeze")
    if tag not in {1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 21}:
        raise ForbiddenSeed(f"refusing unused/reserved tag {tag}")


def make_rng(seed: int, tag: int, *, allow_bootstrap: bool = False) -> np.random.Generator:
    assert_seed_allowed(seed, tag, allow_bootstrap=allow_bootstrap)
    return np.random.default_rng(rng_id(seed, tag))


def delivered_bits_per_item(error_rate: float, k: int = K_ANS) -> float:
    """Symmetric K-option channel bits; clipped to 0 at or below chance."""
    e = float(error_rate)
    if e >= 1.0 - 1.0 / k:
        return 0.0
    if e <= 0.0:
        return math.log2(k)
    hb = 0.0
    if 0.0 < e < 1.0:
        hb = -e * math.log2(e) - (1.0 - e) * math.log2(1.0 - e)
    b = math.log2(k) - hb - e * math.log2(k - 1)
    return 0.0 if b < 0.0 else b


def modelled_energy(n_mac: int) -> dict:
    n_read = 2 * int(n_mac)
    n_write = int(n_mac)
    e = C_MAC * n_mac + C_READ * n_read + C_WRITE * n_write
    return {
        "n_mac": int(n_mac),
        "n_read": n_read,
        "n_write": n_write,
        "E_primary_per_item_J": e,
        "c_mac_J": C_MAC,
        "c_read_J": C_READ,
        "c_write_J": C_WRITE,
    }


# ---------------------------------------------------------------------------
# Task generator (depths 2-4 only in this freeze)
# ---------------------------------------------------------------------------

def _reachable_exact(graph: np.ndarray, start: int, depth: int) -> list[int]:
    """Entities reachable from start in exactly `depth` relation steps."""
    if depth < 0:
        return []
    current = {int(start)}
    for _ in range(depth):
        nxt = set()
        for ent in current:
            for r in range(N_REL):
                nxt.add(int(graph[r, ent]))
        current = nxt
        if not current:
            break
    return sorted(current)


def _follow(graph: np.ndarray, start: int, rels: np.ndarray) -> tuple[int, tuple[int, ...]]:
    ent = int(start)
    seq = [ent]
    for r in rels:
        ent = int(graph[int(r), ent])
        seq.append(ent)
    return ent, tuple(seq)


def generate_item(rng: np.random.Generator, depth: int) -> dict:
    if depth in TEST_DEPTHS or depth >= 6:
        raise ForbiddenSeed("refusing to generate held-out depths 6-8")
    if depth not in (2, 3, 4):
        raise ValueError(f"calibration generator only emits depths 2-4, got {depth}")

    graph = rng.integers(0, N_ENT, size=(N_REL, N_ENT), dtype=np.int16)
    # Entity labels randomised by a uniform permutation.
    perm = rng.permutation(N_ENT).astype(np.int16)
    relabeled = np.empty_like(graph)
    for r in range(N_REL):
        for src in range(N_ENT):
            relabeled[r, perm[src]] = perm[int(graph[r, src])]
    graph = relabeled

    # Presentation order of the 64 edges is randomised (encoding is a dense table).
    edges = [(r, src, int(graph[r, src])) for r in range(N_REL) for src in range(N_ENT)]
    order = rng.permutation(len(edges))
    graph_from_edges = np.full((N_REL, N_ENT), -1, dtype=np.int16)
    for idx in order:
        r, src, dst = edges[int(idx)]
        graph_from_edges[r, src] = dst
    if np.any(graph_from_edges < 0):
        raise RuntimeError("edge presentation failed to cover the graph")
    graph = graph_from_edges

    start = int(rng.integers(0, N_ENT))
    rels = rng.integers(0, N_REL, size=depth, dtype=np.int16)
    correct, seq = _follow(graph, start, rels)

    neigh = set(_reachable_exact(graph, start, depth - 1)) | set(
        _reachable_exact(graph, start, depth + 1)
    )
    neigh.discard(correct)
    pref = sorted(neigh)
    if len(pref) >= 7:
        distractors = [int(x) for x in rng.choice(pref, size=7, replace=False)]
    else:
        remaining = [e for e in range(N_ENT) if e != correct and e not in neigh]
        need = 7 - len(pref)
        extra = [int(x) for x in rng.choice(remaining, size=need, replace=False)] if need else []
        distractors = pref + extra
        rng.shuffle(distractors)

    slot = int(rng.integers(0, K_ANS))
    candidates = np.empty(K_ANS, dtype=np.int16)
    di = 0
    for s in range(K_ANS):
        if s == slot:
            candidates[s] = correct
        else:
            candidates[s] = distractors[di]
            di += 1
    if len(set(int(c) for c in candidates)) != K_ANS:
        raise RuntimeError("candidate set is not unique")
    if int(candidates[slot]) != correct:
        raise RuntimeError("correct slot mismatch")

    return {
        "graph": graph,
        "start": start,
        "rels": rels,
        "depth": depth,
        "correct": correct,
        "seq": seq,
        "candidates": candidates,
        "slot": slot,
    }


def encode_item(item: dict) -> np.ndarray:
    x = np.zeros(INPUT_DIM, dtype=np.float32)
    graph = item["graph"]
    offset = 0
    for r in range(N_REL):
        for src in range(N_ENT):
            x[offset + int(graph[r, src])] = 1.0
            offset += N_ENT
    x[1024 + int(item["start"])] = 1.0
    rels = item["rels"]
    for t, r in enumerate(rels):
        x[1040 + t * N_REL + int(r)] = 1.0
    return x


def generate_split(seed: int, tag: int, depth_counts: dict[int, int]) -> dict:
    rng = make_rng(seed, tag)
    items = []
    for depth, n in depth_counts.items():
        for _ in range(n):
            items.append(generate_item(rng, depth))
    order = rng.permutation(len(items))
    items = [items[int(i)] for i in order]
    n = len(items)
    x = np.stack([encode_item(it) for it in items], axis=0)
    cand = np.stack([it["candidates"] for it in items], axis=0).astype(np.int64)
    slot = np.array([it["slot"] for it in items], dtype=np.int64)
    depth = np.array([it["depth"] for it in items], dtype=np.int16)
    correct = np.array([it["correct"] for it in items], dtype=np.int16)
    seqs = [it["seq"] for it in items]
    fingerprints = [
        hashlib.sha256(
            it["graph"].tobytes()
            + bytes([it["start"], it["depth"], it["slot"], it["correct"]])
            + it["rels"].tobytes()
            + it["candidates"].tobytes()
        ).hexdigest()
        for it in items
    ]
    answers = [int(it["correct"]) for it in items]
    slots = [int(it["slot"]) for it in items]
    return {
        "x": x,
        "cand": cand,
        "slot": slot,
        "depth": depth,
        "correct": correct,
        "seqs": seqs,
        "fingerprints": fingerprints,
        "answers": answers,
        "slots": slots,
        "n": n,
        "seed": seed,
        "tag": tag,
        "rng_id": rng_id(seed, tag),
    }


def cache_path(seed: int, split: str) -> str:
    os.makedirs(CACHE, exist_ok=True)
    return os.path.join(CACHE, f"seed{seed}_{split}.npz")


def load_or_generate_seed_data(seed: int) -> dict:
    if seed not in CAL_SEEDS:
        raise ForbiddenSeed(f"data generation refused for seed {seed}")
    tr_path = cache_path(seed, "train")
    va_path = cache_path(seed, "val")
    if os.path.exists(tr_path) and os.path.exists(va_path):
        tr = dict(np.load(tr_path, allow_pickle=True))
        va = dict(np.load(va_path, allow_pickle=True))
        return {"train": tr, "val": va}
    train = generate_split(seed, 6, TRAIN_DEPTH_COUNTS)
    val = generate_split(seed, 7, VAL_DEPTH_COUNTS)
    np.savez_compressed(
        tr_path,
        x=train["x"],
        cand=train["cand"],
        slot=train["slot"],
        depth=train["depth"],
        correct=train["correct"],
        fingerprints=np.array(train["fingerprints"]),
        seqs=np.array(train["seqs"], dtype=object),
        answers=np.array(train["answers"]),
        slots=np.array(train["slots"]),
        rng_id=train["rng_id"],
    )
    np.savez_compressed(
        va_path,
        x=val["x"],
        cand=val["cand"],
        slot=val["slot"],
        depth=val["depth"],
        correct=val["correct"],
        fingerprints=np.array(val["fingerprints"]),
        seqs=np.array(val["seqs"], dtype=object),
        answers=np.array(val["answers"]),
        slots=np.array(val["slots"]),
        rng_id=val["rng_id"],
    )
    return {"train": train, "val": val}


# ---------------------------------------------------------------------------
# Masks and parameters
# ---------------------------------------------------------------------------

def build_F_mask(seed: int) -> np.ndarray:
    rng = make_rng(seed, 2)
    mask = np.zeros((N_UNITS, N_UNITS), dtype=np.uint8)
    for m in range(N_MOD):
        rows = np.arange(m * MOD_SIZE, (m + 1) * MOD_SIZE)
        cols = rows
        chosen = rng.choice(MOD_SIZE * MOD_SIZE, size=256, replace=False)
        rr = rows[chosen // MOD_SIZE]
        cc = cols[chosen % MOD_SIZE]
        mask[rr, cc] = 1
    for m in range(N_MOD - 1):
        dst = np.arange((m + 1) * MOD_SIZE, (m + 2) * MOD_SIZE)
        src = np.arange(m * MOD_SIZE, (m + 1) * MOD_SIZE)
        chosen = rng.choice(MOD_SIZE * MOD_SIZE, size=128, replace=False)
        rr = dst[chosen // MOD_SIZE]
        cc = src[chosen % MOD_SIZE]
        mask[rr, cc] = 1
    if int(mask.sum()) != N_NNZ_W:
        raise RuntimeError(f"F mask nnz {int(mask.sum())} != {N_NNZ_W}")
    return mask


def _edge_list(mask: np.ndarray) -> list[tuple[int, int]]:
    dst, src = np.nonzero(mask)
    return [(int(s), int(d)) for d, s in zip(dst, src)]


def build_S_mask(seed: int, f_mask: np.ndarray) -> np.ndarray:
    rng = make_rng(seed, 3)
    mask = f_mask.copy()
    edges = _edge_list(mask)
    n_edges = len(edges)
    if n_edges != N_NNZ_W:
        raise RuntimeError("S rewiring started from wrong nnz")
    target = 10 * N_NNZ_W
    success = 0
    attempts = 0
    max_attempts = target * 100
    while success < target:
        attempts += 1
        if attempts > max_attempts:
            raise RuntimeError("S rewiring exceeded attempt cap")
        i = int(rng.integers(0, n_edges))
        j = int(rng.integers(0, n_edges))
        if i == j:
            continue
        a, b = edges[i]
        c, d = edges[j]
        # Identity / non-changing swaps are unsuccessful.
        if a == c or b == d:
            continue
        # Reject duplicates of the proposed new edges.
        if mask[d, a] or mask[b, c]:
            continue
        # Apply a->d, c->b; remove a->b, c->d.
        mask[b, a] = 0
        mask[d, c] = 0
        mask[d, a] = 1
        mask[b, c] = 1
        edges[i] = (a, d)
        edges[j] = (c, b)
        success += 1
    if int(mask.sum()) != N_NNZ_W:
        raise RuntimeError("S rewiring changed nnz")
    return mask


def build_L_mask() -> np.ndarray:
    mask = np.zeros((N_UNITS, N_UNITS), dtype=np.uint8)
    for i in range(N_UNITS):
        for dist in range(1, 6):
            mask[(i + dist) % N_UNITS, i] = 1
            mask[(i - dist) % N_UNITS, i] = 1
    for i in range(192):
        j = (i + 6) % N_UNITS
        mask[j, i] = 1
        mask[i, j] = 1
    if int(mask.sum()) != N_NNZ_W:
        raise RuntimeError(f"L mask nnz {int(mask.sum())} != {N_NNZ_W}")
    return mask


def degrees(mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    out_deg = mask.sum(axis=0)
    in_deg = mask.sum(axis=1)
    return in_deg.astype(np.int32), out_deg.astype(np.int32)


def init_rnn_params(seed: int, arm: str, mask: np.ndarray) -> dict:
    rng = make_rng(seed, INIT_TAG[arm])
    u = rng.normal(0.0, 1.0 / INPUT_DIM, size=(N_UNITS, INPUT_DIM)).astype(np.float32)
    w = np.zeros((N_UNITS, N_UNITS), dtype=np.float32)
    in_deg = mask.sum(axis=1)
    for i in range(N_UNITS):
        fan_in = int(in_deg[i])
        if fan_in <= 0:
            raise RuntimeError(f"{arm} unit {i} has zero recurrent fan-in")
        cols = np.flatnonzero(mask[i])
        w[i, cols] = rng.normal(0.0, 1.0 / fan_in, size=fan_in).astype(np.float32)
    b = np.zeros(N_UNITS, dtype=np.float32)
    wr = rng.normal(0.0, 1.0 / N_UNITS, size=(N_ENT, N_UNITS)).astype(np.float32)
    br = np.zeros(N_ENT, dtype=np.float32)
    return {"U": u, "W": w, "b": b, "Wr": wr, "br": br, "mask": mask.astype(np.uint8)}


def init_B_params(seed: int) -> dict:
    rng = make_rng(seed, INIT_TAG["B"])
    h = B_HIDDEN
    w1 = rng.normal(0.0, 1.0 / INPUT_DIM, size=(h, INPUT_DIM)).astype(np.float32)
    b1 = np.zeros(h, dtype=np.float32)
    w2 = rng.normal(0.0, 1.0 / h, size=(h, h)).astype(np.float32)
    b2 = np.zeros(h, dtype=np.float32)
    w3 = rng.normal(0.0, 1.0 / h, size=(N_ENT, h)).astype(np.float32)
    b3 = np.zeros(N_ENT, dtype=np.float32)
    return {"W1": w1, "b1": b1, "W2": w2, "b2": b2, "W3": w3, "b3": b3}


def count_params(arm: str, params: dict) -> int:
    if arm == "B":
        return int(
            params["W1"].size
            + params["b1"].size
            + params["W2"].size
            + params["b2"].size
            + params["W3"].size
            + params["b3"].size
        )
    # All stored parameters, including dense U, nonzero W, biases, readout.
    nnz = int(params["mask"].sum())
    return int(params["U"].size + nnz + params["b"].size + params["Wr"].size + params["br"].size)


def masks_for_seed(seed: int) -> dict:
    f_mask = build_F_mask(seed)
    return {
        "F": f_mask,
        "S": build_S_mask(seed, f_mask),
        "T": f_mask.copy(),
        "L": build_L_mask(),
    }


# ---------------------------------------------------------------------------
# Counted operations (dense recurrent product; U u recomputed every step)
# ---------------------------------------------------------------------------

def count_ops_rnn_inference() -> dict:
    n_mac = 0
    n_elem = {"bias_add": 0, "tanh": 0, "leak": 0, "readout_bias": 0}
    for _t in range(N_RNN_STEPS):
        n_mac += N_UNITS * N_UNITS  # dense W x
        n_mac += N_UNITS * INPUT_DIM  # U u recomputed
        n_elem["bias_add"] += N_UNITS
        n_elem["tanh"] += N_UNITS
        n_elem["leak"] += N_UNITS
    n_mac += N_ENT * N_UNITS
    n_elem["readout_bias"] += N_ENT
    out = modelled_energy(n_mac)
    out["elementwise"] = n_elem
    out["execution"] = "dense_recurrent_product"
    return out


def count_ops_B_inference() -> dict:
    n_mac = INPUT_DIM * B_HIDDEN + B_HIDDEN * B_HIDDEN + B_HIDDEN * N_ENT
    n_elem = {"bias_add": B_HIDDEN + B_HIDDEN + N_ENT, "relu": B_HIDDEN + B_HIDDEN}
    out = modelled_energy(n_mac)
    out["elementwise"] = n_elem
    out["execution"] = "dense_mlp"
    return out


def count_ops(arm: str) -> dict:
    return count_ops_B_inference() if arm == "B" else count_ops_rnn_inference()


# ---------------------------------------------------------------------------
# Models (torch)
# ---------------------------------------------------------------------------

def _require_torch():
    import torch

    torch.set_num_threads(1)
    return torch


def rnn_forward(torch, params, x, arm: str):
    U = params["U"]
    W = params["W"]
    b = params["b"]
    Wr = params["Wr"]
    br = params["br"]
    batch = x.shape[0]
    h = torch.zeros(batch, N_UNITS, dtype=x.dtype, device=x.device)
    Uu = x @ U.T  # mathematically identical; energy counting still charges 8 recomputes
    if arm == "T":
        pre1 = h @ W.T + Uu + b
        h = (1.0 - ALPHA) * h + ALPHA * torch.tanh(pre1)
        h1 = h
        frozen = h1 @ W.T + Uu + b  # W x_1 recomputed in the frozen argument
        for _t in range(1, N_RNN_STEPS):
            # Protocol: W x_1 recomputed at every step t >= 1.
            frozen = h1 @ W.T + Uu + b
            h = (1.0 - ALPHA) * h + ALPHA * torch.tanh(frozen)
    else:
        for _t in range(N_RNN_STEPS):
            pre = h @ W.T + Uu + b
            h = (1.0 - ALPHA) * h + ALPHA * torch.tanh(pre)
    logits = h @ Wr.T + br
    return logits


def mlp_forward(torch, params, x):
    z = torch.relu(x @ params["W1"].T + params["b1"])
    z = torch.relu(z @ params["W2"].T + params["b2"])
    return z @ params["W3"].T + params["b3"]


def gather_candidate_logits(torch, logits16, cand):
    return torch.gather(logits16, 1, cand)


def train_one(arm: str, seed: int, lr: float, wd: float, data: dict) -> dict:
    torch = _require_torch()
    torch.manual_seed(0)
    x_tr = torch.from_numpy(np.asarray(data["train"]["x"], dtype=np.float32))
    cand_tr = torch.from_numpy(np.asarray(data["train"]["cand"], dtype=np.int64))
    slot_tr = torch.from_numpy(np.asarray(data["train"]["slot"], dtype=np.int64))
    x_va = torch.from_numpy(np.asarray(data["val"]["x"], dtype=np.float32))
    cand_va = torch.from_numpy(np.asarray(data["val"]["cand"], dtype=np.int64))
    slot_va = torch.from_numpy(np.asarray(data["val"]["slot"], dtype=np.int64))
    n_tr = x_tr.shape[0]

    if arm == "B":
        raw = init_B_params(seed)
        params = {k: torch.nn.Parameter(torch.from_numpy(v.copy())) for k, v in raw.items()}
        tensors = list(params.values())
    else:
        masks = masks_for_seed(seed)
        raw = init_rnn_params(seed, arm, masks[arm])
        params = {
            "U": torch.nn.Parameter(torch.from_numpy(raw["U"].copy())),
            "W": torch.nn.Parameter(torch.from_numpy(raw["W"].copy())),
            "b": torch.nn.Parameter(torch.from_numpy(raw["b"].copy())),
            "Wr": torch.nn.Parameter(torch.from_numpy(raw["Wr"].copy())),
            "br": torch.nn.Parameter(torch.from_numpy(raw["br"].copy())),
        }
        mask_t = torch.from_numpy(raw["mask"].astype(np.float32))
        tensors = list(params.values())

    opt = torch.optim.Adam(
        tensors, lr=lr, betas=(ADAM_BETA1, ADAM_BETA2), eps=ADAM_EPS, weight_decay=wd
    )

    # Training order: items were already permutation-shuffled at generation (tag 6).
    # Cycle epoch-wise; each new epoch applies a further tag-6-independent sequential
    # wrap of that frozen order (the protocol freezes one training-order stream).
    idx = 0
    t0 = time.time()
    last_loss = None
    for step in range(N_STEPS):
        if idx + BATCH <= n_tr:
            sl = slice(idx, idx + BATCH)
            xb, cb, yb = x_tr[sl], cand_tr[sl], slot_tr[sl]
            idx += BATCH
        else:
            # Wrap: take the tail, then continue from the start of the same order.
            tail = n_tr - idx
            need = BATCH - tail
            xb = torch.cat([x_tr[idx:], x_tr[:need]], dim=0)
            cb = torch.cat([cand_tr[idx:], cand_tr[:need]], dim=0)
            yb = torch.cat([slot_tr[idx:], slot_tr[:need]], dim=0)
            idx = need
        if arm != "B":
            params["W"].data.mul_(mask_t)
        logits = mlp_forward(torch, params, xb) if arm == "B" else rnn_forward(torch, params, xb, arm)
        cand_logits = gather_candidate_logits(torch, logits, cb)
        loss = torch.nn.functional.cross_entropy(cand_logits, yb)
        if not torch.isfinite(loss):
            return {
                "ok": False,
                "reason": "nonfinite_loss",
                "step": step,
                "val_acc": float("nan"),
            }
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        if arm != "B":
            params["W"].data.mul_(mask_t)
        last_loss = float(loss.detach())

    # Final checkpoint validation, batched.
    correct = 0
    n_va = x_va.shape[0]
    with torch.no_grad():
        if arm != "B":
            params["W"].data.mul_(mask_t)
        for i in range(0, n_va, 256):
            xb = x_va[i : i + 256]
            cb = cand_va[i : i + 256]
            yb = slot_va[i : i + 256]
            logits = mlp_forward(torch, params, xb) if arm == "B" else rnn_forward(torch, params, xb, arm)
            pred = gather_candidate_logits(torch, logits, cb).argmax(dim=1)
            correct += int((pred == yb).sum().item())
            if not torch.isfinite(logits).all():
                return {"ok": False, "reason": "nonfinite_logits", "val_acc": float("nan")}
    val_acc = correct / n_va
    n_params = count_params(arm, raw if arm == "B" else raw)
    return {
        "ok": True,
        "val_acc": float(val_acc),
        "val_correct": int(correct),
        "val_n": int(n_va),
        "last_loss": last_loss,
        "seconds": time.time() - t0,
        "n_params": n_params,
        "train_rng_id": rng_id(seed, 6),
        "val_rng_id": rng_id(seed, 7),
        "init_rng_id": rng_id(seed, INIT_TAG[arm]),
    }


def _worker(job: dict) -> dict:
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    data = load_or_generate_seed_data(job["seed"])
    result = train_one(job["arm"], job["seed"], job["lr"], job["wd"], data)
    result.update(job)
    return result


# ---------------------------------------------------------------------------
# Invariants (seed 20101; depths 2-4 only)
# ---------------------------------------------------------------------------

def _f_has_organised_flow(mask: np.ndarray) -> bool:
    # No backward or skip-forward edges.
    for dst in range(N_UNITS):
        md = dst // MOD_SIZE
        for src in range(N_UNITS):
            if not mask[dst, src]:
                continue
            ms = src // MOD_SIZE
            if ms == md:
                continue
            if ms + 1 == md:
                continue
            return False
    return True


def run_invariants(seed: int = INVARIANT_SEED) -> dict:
    if seed != INVARIANT_SEED:
        raise RuntimeError("structural invariants are defined on seed 20101")
    report = {"seed": seed, "checks": {}, "pass": True}

    def record(name, ok, detail=None):
        report["checks"][name] = {"ok": bool(ok), "detail": detail}
        if not ok:
            report["pass"] = False

    # RNG firewall
    ids = []
    for s in CAL_SEEDS:
        for tag in (1, 2, 3, 4, 5, 6, 7, 9, 10, 11):
            ids.append(rng_id(s, tag))
    ids.append(rng_id(20101, 21))
    record("rng_ids_unique", len(ids) == len(set(ids)), {"n": len(ids)})
    record(
        "rng_envelope",
        min(ids) >= 4_220_101 and max(ids) <= 4_234_099,
        {"min": min(ids), "max": max(ids)},
    )
    refused = []
    for s in TEST_SEEDS[:1]:
        try:
            make_rng(s, 6)
            refused.append(False)
        except ForbiddenSeed:
            refused.append(True)
    try:
        make_rng(20101, 20)
        refused.append(False)
    except ForbiddenSeed:
        refused.append(True)
    record("test_and_heldout_rng_refused", all(refused), None)

    masks = masks_for_seed(seed)
    f_in, f_out = degrees(masks["F"])
    s_in, s_out = degrees(masks["S"])
    record("S_in_degree_preserved", np.array_equal(f_in, s_in), None)
    record("S_out_degree_preserved", np.array_equal(f_out, s_out), None)
    record("S_nnz", int(masks["S"].sum()) == N_NNZ_W, int(masks["S"].sum()))
    record("F_nnz", int(masks["F"].sum()) == N_NNZ_W, int(masks["F"].sum()))
    record("T_mask_equals_F", np.array_equal(masks["T"], masks["F"]), None)
    record("L_nnz", int(masks["L"].sum()) == N_NNZ_W, int(masks["L"].sum()))
    record("F_organised_flow_mask", _f_has_organised_flow(masks["F"]), None)
    record("L_not_organised_flow", not _f_has_organised_flow(masks["L"]), None)
    record("L_symmetric", np.array_equal(masks["L"], masks["L"].T), None)
    record("S_mask_differs_from_F", not np.array_equal(masks["S"], masks["F"]), None)

    params = {}
    counts = {}
    for arm in ("F", "S", "T", "L"):
        params[arm] = init_rnn_params(seed, arm, masks[arm])
        counts[arm] = count_params(arm, params[arm])
        # Frozen zeros off-mask
        off = params[arm]["W"][masks[arm] == 0]
        record(f"{arm}_offmask_zero", bool(np.all(off == 0.0)), None)
    params["B"] = init_B_params(seed)
    counts["B"] = count_params("B", params["B"])
    f_count = counts["F"]
    for arm in ARMS:
        rel = (counts[arm] - f_count) / f_count
        record(
            f"params_{arm}_within_1pct",
            abs(rel) <= 0.01,
            {"count": counts[arm], "rel": rel, "frozen": FROZEN_PARAMS[arm]},
        )
        record(f"params_{arm}_equals_frozen", counts[arm] == FROZEN_PARAMS[arm], counts[arm])

    ops = {arm: count_ops(arm) for arm in ARMS}
    f_mac = ops["F"]["n_mac"]
    for arm in ("F", "S", "T", "L"):
        rel = (ops[arm]["n_mac"] - f_mac) / f_mac
        record(
            f"ops_{arm}_within_5pct",
            abs(rel) <= 0.05,
            {"n_mac": ops[arm]["n_mac"], "rel": rel, "frozen": FROZEN_MACS[arm]},
        )
        record(f"ops_{arm}_equals_frozen", ops[arm]["n_mac"] == FROZEN_MACS[arm], ops[arm]["n_mac"])
    record("ops_B_reported", ops["B"]["n_mac"] == FROZEN_MACS["B"], ops["B"]["n_mac"])

    # T dynamics: after step 1, tanh argument uses x_1, and 8 steps run.
    torch = _require_torch()
    raw = params["T"]
    tparams = {k: torch.from_numpy(raw[k]) for k in ("U", "W", "b", "Wr", "br")}
    x = torch.zeros(1, INPUT_DIM)
    x[0, 1024] = 1.0
    with torch.no_grad():
        logits = rnn_forward(torch, tparams, x, "T")
    record("T_forward_finite", bool(torch.isfinite(logits).all()), None)
    record("T_steps", N_RNN_STEPS == 8, N_RNN_STEPS)

    # Bits at chance
    b_chance = delivered_bits_per_item(0.875)
    b_below = delivered_bits_per_item(0.9)
    b_perfect = delivered_bits_per_item(0.0)
    record("bits_zero_at_chance", b_chance == 0.0, b_chance)
    record("bits_zero_below_chance", b_below == 0.0, b_below)
    record("bits_log2k_perfect", abs(b_perfect - 3.0) < 1e-12, b_perfect)

    data = load_or_generate_seed_data(seed)
    train, val = data["train"], data["val"]
    record("train_n", int(np.asarray(train["x"]).shape[0]) == N_TRAIN, int(np.asarray(train["x"]).shape[0]))
    record("val_n", int(np.asarray(val["x"]).shape[0]) == N_VAL, int(np.asarray(val["x"]).shape[0]))
    record("input_dim", int(np.asarray(train["x"]).shape[1]) == INPUT_DIM, None)
    depths_tr = set(int(d) for d in np.asarray(train["depth"]).tolist())
    depths_va = set(int(d) for d in np.asarray(val["depth"]).tolist())
    record("train_depths_2_4_only", depths_tr <= {2, 3, 4}, sorted(depths_tr))
    record("val_depths_2_4_only", depths_va <= {2, 3, 4}, sorted(depths_va))
    record("no_heldout_depths_generated", depths_tr.isdisjoint(TEST_DEPTHS) and depths_va.isdisjoint(TEST_DEPTHS), None)

    cand_tr = np.asarray(train["cand"])
    slot_tr = np.asarray(train["slot"])
    correct_tr = np.asarray(train["correct"])
    unique_ok = True
    answer_ok = True
    for i in range(cand_tr.shape[0]):
        row = cand_tr[i]
        if len(set(int(v) for v in row)) != K_ANS:
            unique_ok = False
            break
        if int(row[int(slot_tr[i])]) != int(correct_tr[i]):
            unique_ok = False
            break
    record("unique_answers_among_K", unique_ok, None)
    slot_counts = np.bincount(np.asarray(train["slots"], dtype=np.int64), minlength=K_ANS)
    # Uniform slots: each slot near 1/8; allow generous calibration-sample band.
    slot_freq = slot_counts / slot_counts.sum()
    record(
        "balanced_answer_slots",
        bool(np.all(np.abs(slot_freq - 0.125) < 0.02)),
        {"slot_counts": slot_counts.tolist(), "slot_freq": slot_freq.tolist()},
    )
    fp_tr = set(np.asarray(train["fingerprints"]).tolist())
    fp_va = set(np.asarray(val["fingerprints"]).tolist())
    record("no_duplicate_train_fingerprints", len(fp_tr) == N_TRAIN, {"unique": len(fp_tr)})
    record("no_duplicate_val_fingerprints", len(fp_va) == N_VAL, {"unique": len(fp_va)})
    record("no_train_val_fingerprint_overlap", len(fp_tr & fp_va) == 0, {"overlap": len(fp_tr & fp_va)})

    # Answer-frequency shortcut on validation, fitted on training answers (entity ids).
    ans_tr = np.asarray(train["answers"], dtype=np.int64)
    freq = np.bincount(ans_tr, minlength=N_ENT).astype(np.float64)
    pred_ent = int(np.argmax(freq))
    cand_va = np.asarray(val["cand"])
    slot_va = np.asarray(val["slot"])
    hit = 0
    for i in range(cand_va.shape[0]):
        row = cand_va[i]
        if pred_ent in row:
            pred_slot = int(np.where(row == pred_ent)[0][0])
        else:
            pred_slot = 0
        hit += int(pred_slot == int(slot_va[i]))
    shortcut_acc = hit / cand_va.shape[0]
    record(
        "answer_frequency_shortcut_near_chance_diagnostic",
        abs(shortcut_acc - 0.125) < 0.05,
        {"acc": shortcut_acc, "note": "calibration diagnostic only; FR0 chance test is on test seeds"},
    )

    xtr = np.asarray(train["x"])
    record("zero_nan_inf_inputs", bool(np.isfinite(xtr).all()), None)
    report["param_counts"] = counts
    report["ops"] = {arm: {"n_mac": ops[arm]["n_mac"], "E_primary_per_item_J": ops[arm]["E_primary_per_item_J"]} for arm in ARMS}
    report["rng_ids_used_in_invariants"] = sorted(set(ids))
    return report


# ---------------------------------------------------------------------------
# Calibration
# ---------------------------------------------------------------------------

SCORE_FIELDS = [
    "arm",
    "seed",
    "lr",
    "wd",
    "trial_index",
    "val_acc",
    "val_correct",
    "val_n",
    "ok",
    "reason",
    "seconds",
    "n_params",
    "init_rng_id",
    "train_rng_id",
    "val_rng_id",
    "last_loss",
]


def scores_csv_path() -> str:
    os.makedirs(RES, exist_ok=True)
    return os.path.join(RES, "calibration_scores.csv")


def load_done_keys() -> set[tuple]:
    path = scores_csv_path()
    done = set()
    if not os.path.exists(path):
        return done
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            done.add((row["arm"], int(row["seed"]), float(row["lr"]), float(row["wd"])))
    return done


def append_score(row: dict) -> None:
    path = scores_csv_path()
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SCORE_FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in SCORE_FIELDS})


def run_calibration(workers: int = 4) -> None:
    os.makedirs(RES, exist_ok=True)
    inv = run_invariants(INVARIANT_SEED)
    inv_path = os.path.join(RES, "seed20101_invariants.json")
    with open(inv_path, "w") as f:
        json.dump(inv, f, indent=2)
    if not inv["pass"]:
        raise RuntimeError(f"seed-20101 invariants failed: {inv_path}")

    # Pre-generate calibration data (depths 2-4 only).
    for seed in CAL_SEEDS:
        print(f"generating calibration data seed={seed}", flush=True)
        load_or_generate_seed_data(seed)

    done = load_done_keys()
    jobs = []
    configs = grid_configs()
    for arm in ARMS:
        for t_i, (lr, wd) in enumerate(configs):
            for seed in CAL_SEEDS:
                key = (arm, seed, float(lr), float(wd))
                if key in done:
                    continue
                jobs.append(
                    {
                        "arm": arm,
                        "seed": seed,
                        "lr": float(lr),
                        "wd": float(wd),
                        "trial_index": t_i,
                    }
                )
    print(f"calibration jobs remaining: {len(jobs)} (already done {len(done)})", flush=True)
    t0 = time.time()
    n_done = 0
    if workers <= 1:
        for job in jobs:
            result = _worker(job)
            append_score(result)
            n_done += 1
            print(
                f"[{n_done}/{len(jobs)}] {result['arm']} seed={result['seed']} "
                f"lr={result['lr']} wd={result['wd']} acc={result.get('val_acc')} "
                f"ok={result.get('ok')} {result.get('seconds', 0):.1f}s",
                flush=True,
            )
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(_worker, job): job for job in jobs}
            for fut in as_completed(futs):
                result = fut.result()
                append_score(result)
                n_done += 1
                print(
                    f"[{n_done}/{len(jobs)}] {result['arm']} seed={result['seed']} "
                    f"lr={result['lr']} wd={result['wd']} acc={result.get('val_acc')} "
                    f"ok={result.get('ok')} {result.get('seconds', 0):.1f}s "
                    f"elapsed={time.time()-t0:.0f}s",
                    flush=True,
                )
    print(f"calibration training finished in {time.time()-t0:.1f}s", flush=True)


def run_test_stage(*_args, **_kwargs):
    raise TestStageDisabled(
        "PF-J28 TEST stage is hard-disabled. Confirmatory seeds 20201-20240 and "
        "held-out depths 6-8 must not be generated or evaluated until a later "
        "explicit approval after the calibration freeze. This process refuses "
        "to run the test stage."
    )


def main(argv=None):
    p = argparse.ArgumentParser(description="PF-J28 calibration-only implementation")
    p.add_argument(
        "--stage",
        choices=("invariants", "calibrate", "test"),
        default="calibrate",
        help="test is hard-disabled and will refuse",
    )
    p.add_argument("--workers", type=int, default=4)
    p.add_argument(
        "--i-understand-this-would-run-the-sealed-test",
        action="store_true",
        help="Ignored. The test stage remains hard-disabled in this freeze.",
    )
    args = p.parse_args(argv)
    if args.stage == "test" or args.i_understand_this_would_run_the_sealed_test:
        run_test_stage()
    if args.stage == "invariants":
        inv = run_invariants()
        os.makedirs(RES, exist_ok=True)
        path = os.path.join(RES, "seed20101_invariants.json")
        with open(path, "w") as f:
            json.dump(inv, f, indent=2)
        print(json.dumps({"pass": inv["pass"], "path": path}, indent=2))
        if not inv["pass"]:
            sys.exit(1)
        return
    run_calibration(workers=max(1, args.workers))


if __name__ == "__main__":
    main()
