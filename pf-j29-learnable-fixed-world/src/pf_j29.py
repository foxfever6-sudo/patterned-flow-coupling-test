"""PF-J29: Learnable fixed-world sequential composition — learnability pilot.

Implements frozen PROTOCOL.md at commit bd6655ce9f136b26b5bfc59edf3c02005b4d11b5
(blob 0426870986ed7b222c7953d21f1447b25a9b3451).

This module implements the world, sequential encoding, arms F/S/T/L/B, matching,
and the Section 3 learnability pilot. Calibration seeds 21101-21110 and test
seeds 21201-21240 are refused. Tag 20 (confirmatory held-out) is refused.
Pilot held-out queries (tag 13) are generated only after a budget is selected
by the training-depth bars, and only at that budget.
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
from itertools import product

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("PYTHONHASHSEED", "0")

import numpy as np

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RES = os.path.join(BASE, "results")
CACHE = os.environ.get("PF_J29_CACHE", "/tmp/pf_j29_cache")
CKPT = os.environ.get("PF_J29_CKPT", "/tmp/pf_j29_ckpts")

PROTOCOL_COMMIT = "bd6655ce9f136b26b5bfc59edf3c02005b4d11b5"
PROTOCOL_BLOB = "0426870986ed7b222c7953d21f1447b25a9b3451"

STREAM_BASE = 2_310_000
PILOT_SEEDS = list(range(21001, 21006))
CAL_SEEDS = list(range(21101, 21111))  # reserved / unused in this stage
TEST_SEEDS = list(range(21201, 21241))  # reserved / unused
INVARIANT_SEED = 21001  # pilot-only structural self-check; 21101 is sealed

N_ENT = 16
N_REL = 4
K_ANS = 8
N_UNITS = 256
N_MOD = 8
MOD_SIZE = 32
ALPHA = 0.5
RNN_INPUT_DIM = 20
B_INPUT_DIM = 40
N_REL_SLOTS = 6
N_NNZ_W = 2944
B_HIDDEN = 86
S_SWAPS = 29_440

N_DEPTH3 = 1024
N_VAL = 205
N_TRAIN = 1139
N_TRAIN_D1 = 64
N_TRAIN_D2 = 256
N_TRAIN_D3 = 819
TRAIN_DEPTHS = (1, 2, 3)
PILOT_HELDOUT_COUNTS = {4: 334, 5: 333, 6: 333}
N_PILOT_HELDOUT = 1000

BATCH = 128
PILOT_BUDGETS = (20_000, 50_000, 100_000)
PILOT_LR = 1e-3
PILOT_WD = 0.0
ADAM_BETA1 = 0.9
ADAM_BETA2 = 0.999
ADAM_EPS = 1e-8

BAR_ANY = 0.50
BAR_EACH = 0.175
FLOOR = 0.20

C_MAC = 4.6e-12
C_READ = 5.0e-12
C_WRITE = 5.0e-12

ARMS = ("F", "S", "T", "L", "B")
RECURRENT_ARMS = ("F", "S", "T", "L")
FLOOR_ARMS = ("F", "S", "T")
INIT_TAG = {"F": 1, "S": 9, "T": 10, "L": 11, "B": 5}

# Tags permitted during the learnability pilot. Tag 13 is gated separately.
PILOT_TAGS_ALWAYS = {1, 2, 3, 5, 6, 7, 9, 10, 11, 12, 14}
TAG_L_RESERVED = 4
TAG_PILOT_HELDOUT = 13
TAG_CONFIRMATORY_HELDOUT = 20

FROZEN_PARAMS = {"F": 12_432, "S": 12_432, "T": 12_432, "L": 12_432, "B": 12_400}
FROZEN_MACS = {
    1: 74_752,
    2: 145_408,
    3: 216_064,
    4: 286_720,
    5: 357_376,
    6: 428_032,
}
FROZEN_MACS_B = 12_212

CALIBRATION_STAGE_ENABLED = False
TEST_STAGE_ENABLED = False
ALLOW_TAG13 = False  # set True only inside the floor-check path after budget selection


class ForbiddenSeed(RuntimeError):
    pass


class ForbiddenStage(RuntimeError):
    pass


class ProtocolDrift(RuntimeError):
    pass


def rng_id(seed: int, tag: int) -> int:
    if not (1 <= int(tag) <= 99):
        raise ValueError(f"tag {tag} outside 1..99")
    return STREAM_BASE + int(seed) * 100 + int(tag)


def assert_seed_allowed(seed: int, tag: int) -> None:
    seed = int(seed)
    tag = int(tag)
    if seed in CAL_SEEDS:
        raise ForbiddenSeed(
            f"refusing calibration seed {seed} (tag={tag}): "
            "seeds 21101-21110 are sealed until a later explicit approval"
        )
    if seed in TEST_SEEDS:
        raise ForbiddenSeed(
            f"refusing test seed {seed} (tag={tag}): "
            "seeds 21201-21240 are sealed until the final freeze"
        )
    if seed not in PILOT_SEEDS:
        raise ForbiddenSeed(f"refusing undeclared seed {seed}")
    if tag == TAG_CONFIRMATORY_HELDOUT:
        raise ForbiddenSeed("refusing tag=20: confirmatory held-out queries are sealed")
    if tag == 8:
        raise ForbiddenSeed("refusing tag=8: held-back validity queries are confirmatory-only")
    if tag == 15:
        raise ForbiddenSeed("refusing tag=15: shortcut fallback is confirmatory-only")
    if tag == 21:
        raise ForbiddenSeed("refusing tag=21: bootstrap stream is confirmatory-only")
    if tag == 22:
        raise ForbiddenSeed("refusing tag=22: hardware interleaving is confirmatory-only")
    if tag == TAG_L_RESERVED:
        raise ForbiddenSeed("refusing tag=4: L construction is deterministic; tag 4 is reserved and not drawn")
    if tag == TAG_PILOT_HELDOUT:
        if not ALLOW_TAG13:
            raise ForbiddenSeed(
                "refusing tag=13: pilot held-out queries are generated only after "
                "a budget is selected by the training-depth bars"
            )
        return
    if tag not in PILOT_TAGS_ALWAYS:
        raise ForbiddenSeed(f"refusing unused/reserved/undeclared tag {tag}")


def make_rng(seed: int, tag: int) -> np.random.Generator:
    assert_seed_allowed(seed, tag)
    return np.random.default_rng(rng_id(seed, tag))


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
    blob = git_blob_sha1(path)
    if blob != PROTOCOL_BLOB:
        raise ProtocolDrift(f"PROTOCOL.md blob {blob} != frozen {PROTOCOL_BLOB}")


def delivered_bits_per_item(error_rate: float, k: int = K_ANS) -> float:
    e = float(error_rate)
    if e >= 1.0 - 1.0 / k:
        return 0.0
    if e <= 0.0:
        return math.log2(k)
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
        "E_primary_J": e,
    }


def count_macs_rnn(depth: int) -> int:
    # Dense recurrent product 65,536 + U u 5,120 per step, plus readout 4,096.
    return int(depth) * (N_UNITS * N_UNITS + N_UNITS * RNN_INPUT_DIM) + N_ENT * N_UNITS


def count_macs_B() -> int:
    return B_INPUT_DIM * B_HIDDEN + B_HIDDEN * B_HIDDEN + B_HIDDEN * N_ENT


# ---------------------------------------------------------------------------
# World, queries, candidates
# ---------------------------------------------------------------------------

def draw_world(seed: int) -> np.ndarray:
    """Four uniformly random permutations; world[r, e] = image of e under r."""
    rng = make_rng(seed, 12)
    world = np.stack([rng.permutation(N_ENT) for _ in range(N_REL)], axis=0).astype(np.int16)
    for r in range(N_REL):
        if len(set(int(x) for x in world[r])) != N_ENT:
            raise RuntimeError("relation is not a permutation")
    return world


def enumerate_queries(depth: int) -> list[tuple[int, tuple[int, ...]]]:
    """Sorted list of distinct (start, relation sequence) queries at `depth`."""
    out = []
    for start in range(N_ENT):
        for rels in product(range(N_REL), repeat=depth):
            out.append((int(start), tuple(int(r) for r in rels)))
    expected = N_ENT * (N_REL ** depth)
    if len(out) != expected:
        raise RuntimeError(f"query enumeration size {len(out)} != {expected}")
    return out


def follow(world: np.ndarray, start: int, rels: tuple[int, ...] | list[int]) -> int:
    ent = int(start)
    for r in rels:
        ent = int(world[int(r), ent])
    return ent


def query_key(start: int, rels: tuple[int, ...]) -> tuple:
    return (len(rels), int(start), tuple(int(r) for r in rels))


def preferential_entities(
    world: np.ndarray, start: int, rels: tuple[int, ...], correct: int
) -> list[int]:
    """Preferential distractors from the query's own truncated and extended sequence."""
    depth = len(rels)
    truncated = int(start) if depth == 1 else follow(world, start, rels[:-1])
    ordered: list[int] = []
    if truncated != correct and truncated not in ordered:
        ordered.append(truncated)
    for r in range(N_REL):
        ext = int(world[r, correct])
        if ext != correct and ext not in ordered:
            ordered.append(ext)
    if len(ordered) > 5:
        raise RuntimeError("preferential set exceeded 5 entities")
    return ordered


def draw_candidates(
    rng: np.random.Generator,
    world: np.ndarray,
    start: int,
    rels: tuple[int, ...],
) -> tuple[np.ndarray, int, int]:
    correct = follow(world, start, rels)
    pref = preferential_entities(world, start, rels, correct)
    need = 7 - len(pref)
    if need < 2:
        raise RuntimeError("fewer than 2 uniformly filled distractor slots")
    pool = [e for e in range(N_ENT) if e != correct and e not in pref]
    extra = [int(x) for x in rng.choice(pool, size=need, replace=False)]
    distractors = pref + extra
    if len(distractors) != 7 or len(set(distractors)) != 7:
        raise RuntimeError("distractor set is not 7 unique entities")
    if correct in distractors:
        raise RuntimeError("correct entity leaked into distractors")
    slot = int(rng.integers(0, K_ANS))
    candidates = np.empty(K_ANS, dtype=np.int16)
    di = 0
    for s in range(K_ANS):
        if s == slot:
            candidates[s] = correct
        else:
            candidates[s] = distractors[di]
            di += 1
    if int(candidates[slot]) != correct:
        raise RuntimeError("correct slot mismatch")
    if len(set(int(c) for c in candidates)) != K_ANS:
        raise RuntimeError("candidate set is not unique")
    return candidates, slot, correct


def encode_rnn_sequence(start: int, rels: tuple[int, ...]) -> np.ndarray:
    depth = len(rels)
    u = np.zeros((depth, RNN_INPUT_DIM), dtype=np.float32)
    u[0, int(start)] = 1.0
    u[0, N_ENT + int(rels[0])] = 1.0
    for t in range(1, depth):
        u[t, N_ENT + int(rels[t])] = 1.0
    return u


def encode_B(start: int, rels: tuple[int, ...]) -> np.ndarray:
    x = np.zeros(B_INPUT_DIM, dtype=np.float32)
    x[int(start)] = 1.0
    if len(rels) > N_REL_SLOTS:
        raise RuntimeError("B encoding supports at most 6 relation slots")
    for t, r in enumerate(rels):
        x[N_ENT + t * N_REL + int(r)] = 1.0
    return x


def pack_split(world: np.ndarray, queries: list[tuple[int, tuple[int, ...]]], cand, slot, correct) -> dict:
    n = len(queries)
    depths = np.array([len(rels) for _, rels in queries], dtype=np.int16)
    starts = np.array([s for s, _ in queries], dtype=np.int16)
    max_d = int(depths.max()) if n else 0
    u = np.zeros((n, max_d, RNN_INPUT_DIM), dtype=np.float32)
    xb = np.zeros((n, B_INPUT_DIM), dtype=np.float32)
    rels_pad = np.full((n, max_d), -1, dtype=np.int16)
    keys = []
    for i, (start, rels) in enumerate(queries):
        seq = encode_rnn_sequence(start, rels)
        u[i, : seq.shape[0]] = seq
        xb[i] = encode_B(start, rels)
        rels_pad[i, : len(rels)] = np.asarray(rels, dtype=np.int16)
        keys.append(query_key(start, rels))
    return {
        "n": n,
        "starts": starts,
        "rels": rels_pad,
        "depth": depths,
        "u": u,
        "xB": xb,
        "cand": np.asarray(cand, dtype=np.int64),
        "slot": np.asarray(slot, dtype=np.int64),
        "correct": np.asarray(correct, dtype=np.int16),
        "keys": keys,
        "world": world,
    }


def select_heldback_depth3(seed: int) -> tuple[list[tuple[int, tuple[int, ...]]], list[tuple[int, tuple[int, ...]]]]:
    sorted_d3 = enumerate_queries(3)
    rng = make_rng(seed, 14)
    chosen = rng.choice(N_DEPTH3, size=N_VAL, replace=False)
    held_idx = set(int(i) for i in chosen)
    held = [sorted_d3[i] for i in sorted(held_idx)]
    remain = [sorted_d3[i] for i in range(N_DEPTH3) if i not in held_idx]
    if len(held) != N_VAL or len(remain) != N_TRAIN_D3:
        raise RuntimeError("held-back depth-3 split has the wrong size")
    return held, remain


def training_queries(remain_d3: list[tuple[int, tuple[int, ...]]]) -> list[tuple[int, tuple[int, ...]]]:
    qs = enumerate_queries(1) + enumerate_queries(2) + list(remain_d3)
    qs = sorted(qs, key=lambda q: query_key(q[0], q[1]))
    if len(qs) != N_TRAIN:
        raise RuntimeError(f"training set size {len(qs)} != {N_TRAIN}")
    return qs


def generate_train_val(seed: int) -> dict:
    if seed not in PILOT_SEEDS:
        raise ForbiddenSeed(f"train/val generation refused for seed {seed}")
    world = draw_world(seed)
    held, remain_d3 = select_heldback_depth3(seed)
    train_q = training_queries(remain_d3)
    val_q = sorted(held, key=lambda q: query_key(q[0], q[1]))

    rng6 = make_rng(seed, 6)
    tr_cand, tr_slot, tr_correct = [], [], []
    for start, rels in train_q:
        cand, slot, correct = draw_candidates(rng6, world, start, rels)
        tr_cand.append(cand)
        tr_slot.append(slot)
        tr_correct.append(correct)

    rng7 = make_rng(seed, 7)
    va_cand, va_slot, va_correct = [], [], []
    for start, rels in val_q:
        cand, slot, correct = draw_candidates(rng7, world, start, rels)
        va_cand.append(cand)
        va_slot.append(slot)
        va_correct.append(correct)

    train = pack_split(world, train_q, tr_cand, tr_slot, tr_correct)
    val = pack_split(world, val_q, va_cand, va_slot, va_correct)
    train_keys = set(train["keys"])
    val_keys = set(val["keys"])
    if train_keys & val_keys:
        raise RuntimeError("training and held-back validation queries overlap")
    if len(train_keys) != N_TRAIN or len(val_keys) != N_VAL:
        raise RuntimeError("duplicate queries inside a split")
    return {
        "seed": seed,
        "world": world,
        "train": train,
        "val": val,
        "rng_ids": {
            "world": rng_id(seed, 12),
            "heldback_select": rng_id(seed, 14),
            "train_candidates_and_order": rng_id(seed, 6),
            "val_candidates": rng_id(seed, 7),
        },
        "tag6_after_candidates": rng6,
    }


def generate_pilot_heldout(seed: int, world: np.ndarray) -> dict:
    """Tag 13. Caller must have set ALLOW_TAG13 after budget selection."""
    if seed not in PILOT_SEEDS:
        raise ForbiddenSeed(f"pilot held-out generation refused for seed {seed}")
    rng = make_rng(seed, 13)
    queries: list[tuple[int, tuple[int, ...]]] = []
    cand_rows, slots, corrects = [], [], []
    per_depth = {}
    for depth in (4, 5, 6):
        sorted_q = enumerate_queries(depth)
        n_draw = PILOT_HELDOUT_COUNTS[depth]
        drawn_idx = rng.choice(len(sorted_q), size=n_draw, replace=False)
        drawn = [sorted_q[int(i)] for i in drawn_idx]
        if len(set(drawn)) != n_draw:
            raise RuntimeError("duplicate held-out queries")
        depth_c, depth_s, depth_y = [], [], []
        for start, rels in drawn:
            cand, slot, correct = draw_candidates(rng, world, start, rels)
            depth_c.append(cand)
            depth_s.append(slot)
            depth_y.append(correct)
        queries.extend(drawn)
        cand_rows.extend(depth_c)
        slots.extend(depth_s)
        corrects.extend(depth_y)
        per_depth[depth] = n_draw
    packed = pack_split(world, queries, cand_rows, slots, corrects)
    packed["per_depth"] = per_depth
    packed["rng_id"] = rng_id(seed, 13)
    return packed


def precompute_batch_indices(seed: int, n_train: int, n_steps: int) -> np.ndarray:
    """Replay tag 6 through candidate draws, then emit n_steps batches of 128 indices."""
    data_world = draw_world(seed)
    held, remain_d3 = select_heldback_depth3(seed)
    train_q = training_queries(remain_d3)
    if len(train_q) != n_train:
        raise RuntimeError("training size mismatch while building batches")
    rng = make_rng(seed, 6)
    for start, rels in train_q:
        draw_candidates(rng, data_world, start, rels)
    batches = np.empty((n_steps, BATCH), dtype=np.int32)
    order = rng.permutation(n_train).astype(np.int32)
    pos = 0
    for step in range(n_steps):
        if pos + BATCH <= n_train:
            batches[step] = order[pos : pos + BATCH]
            pos += BATCH
        else:
            tail = n_train - pos
            need = BATCH - tail
            chunk = np.empty(BATCH, dtype=np.int32)
            if tail:
                chunk[:tail] = order[pos:]
            order = rng.permutation(n_train).astype(np.int32)
            chunk[tail:] = order[:need]
            batches[step] = chunk
            pos = need
    return batches


def cache_paths(seed: int) -> dict:
    os.makedirs(CACHE, exist_ok=True)
    return {
        "data": os.path.join(CACHE, f"seed{seed}_trainval.npz"),
        "batches": os.path.join(CACHE, f"seed{seed}_batches.npy"),
    }


def save_train_val_cache(seed: int, payload: dict) -> None:
    paths = cache_paths(seed)
    np.savez_compressed(
        paths["data"],
        world=payload["world"],
        train_u=payload["train"]["u"],
        train_xB=payload["train"]["xB"],
        train_cand=payload["train"]["cand"],
        train_slot=payload["train"]["slot"],
        train_depth=payload["train"]["depth"],
        train_correct=payload["train"]["correct"],
        train_starts=payload["train"]["starts"],
        train_rels=payload["train"]["rels"],
        val_u=payload["val"]["u"],
        val_xB=payload["val"]["xB"],
        val_cand=payload["val"]["cand"],
        val_slot=payload["val"]["slot"],
        val_depth=payload["val"]["depth"],
        val_correct=payload["val"]["correct"],
        val_starts=payload["val"]["starts"],
        val_rels=payload["val"]["rels"],
    )


def load_train_val_cache(seed: int) -> dict:
    paths = cache_paths(seed)
    z = np.load(paths["data"])
    return {k: z[k] for k in z.files}


def ensure_seed_cache(seed: int, max_steps: int = max(PILOT_BUDGETS)) -> None:
    if seed not in PILOT_SEEDS:
        raise ForbiddenSeed(f"cache refused for seed {seed}")
    paths = cache_paths(seed)
    if not os.path.exists(paths["data"]):
        payload = generate_train_val(seed)
        save_train_val_cache(seed, payload)
    if (not os.path.exists(paths["batches"])) or np.load(paths["batches"], mmap_mode="r").shape[0] < max_steps:
        batches = precompute_batch_indices(seed, N_TRAIN, max_steps)
        np.save(paths["batches"], batches)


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
    success = 0
    attempts = 0
    max_attempts = S_SWAPS * 100
    while success < S_SWAPS:
        attempts += 1
        if attempts > max_attempts:
            raise RuntimeError("S rewiring exceeded attempt cap")
        i = int(rng.integers(0, n_edges))
        j = int(rng.integers(0, n_edges))
        if i == j:
            continue
        a, b = edges[i]
        c, d = edges[j]
        if a == c or b == d:
            continue
        if mask[d, a] or mask[b, c]:
            continue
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
    u = rng.normal(0.0, 1.0 / RNN_INPUT_DIM, size=(N_UNITS, RNN_INPUT_DIM)).astype(np.float32)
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
    w1 = rng.normal(0.0, 1.0 / B_INPUT_DIM, size=(h, B_INPUT_DIM)).astype(np.float32)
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


def _f_has_organised_flow(mask: np.ndarray) -> bool:
    for dst in range(N_UNITS):
        md = dst // MOD_SIZE
        for src in range(N_UNITS):
            if not mask[dst, src]:
                continue
            ms = src // MOD_SIZE
            if ms == md or ms + 1 == md:
                continue
            return False
    return True


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

def _require_torch():
    import torch

    torch.set_num_threads(1)
    return torch


def rnn_forward_padded(torch, params, u_pad, depths, arm: str):
    """u_pad: (B, Tmax, 20); readout from each item's own step k."""
    U = params["U"]
    W = params["W"]
    b = params["b"]
    Wr = params["Wr"]
    br = params["br"]
    batch, tmax, _ = u_pad.shape
    h = torch.zeros(batch, N_UNITS, dtype=u_pad.dtype, device=u_pad.device)
    h1 = None
    states = []
    for t in range(tmax):
        u_t = u_pad[:, t, :]
        Uu = u_t @ U.T
        if arm == "T":
            if t == 0:
                pre = h @ W.T + Uu + b
                h = (1.0 - ALPHA) * h + ALPHA * torch.tanh(pre)
                h1 = h
            else:
                # Recurrence frozen to x_1; W x_1 recomputed every step t >= 1.
                pre = h1 @ W.T + Uu + b
                h = (1.0 - ALPHA) * h + ALPHA * torch.tanh(pre)
        else:
            pre = h @ W.T + Uu + b
            h = (1.0 - ALPHA) * h + ALPHA * torch.tanh(pre)
        states.append(h)
    stacked = torch.stack(states, dim=0)  # (Tmax, B, N)
    gather_t = (depths - 1).to(dtype=torch.int64)
    idx = gather_t.view(1, batch, 1).expand(1, batch, N_UNITS)
    h_k = stacked.gather(0, idx).squeeze(0)
    return h_k @ Wr.T + br


def mlp_forward(torch, params, x):
    z = torch.relu(x @ params["W1"].T + params["b1"])
    z = torch.relu(z @ params["W2"].T + params["b2"])
    return z @ params["W3"].T + params["b3"]


def gather_candidate_logits(torch, logits16, cand):
    return torch.gather(logits16, 1, cand)


def tensors_finite(torch, xs) -> bool:
    for x in xs:
        if x is None:
            continue
        if not torch.isfinite(x).all():
            return False
    return True


def pad_u_batch(u_items: np.ndarray, depths: np.ndarray) -> np.ndarray:
    """u_items is already padded to the split max depth; slice to batch max depth.

    Steps after an item's own depth stay zero (padding token).
    """
    tmax = int(np.max(depths))
    return np.asarray(u_items[:, :tmax, :], dtype=np.float32)


def init_arm_params(seed: int, arm: str) -> tuple[dict, dict]:
    if arm == "B":
        raw = init_B_params(seed)
        return raw, {}
    masks = masks_for_seed(seed)
    raw = init_rnn_params(seed, arm, masks[arm])
    return raw, masks


def torch_params_from_raw(torch, arm: str, raw: dict):
    if arm == "B":
        params = {k: torch.nn.Parameter(torch.from_numpy(v.copy())) for k, v in raw.items()}
        return params, None, list(params.values())
    params = {
        "U": torch.nn.Parameter(torch.from_numpy(raw["U"].copy())),
        "W": torch.nn.Parameter(torch.from_numpy(raw["W"].copy())),
        "b": torch.nn.Parameter(torch.from_numpy(raw["b"].copy())),
        "Wr": torch.nn.Parameter(torch.from_numpy(raw["Wr"].copy())),
        "br": torch.nn.Parameter(torch.from_numpy(raw["br"].copy())),
    }
    mask_t = torch.from_numpy(raw["mask"].astype(np.float32))
    return params, mask_t, list(params.values())


def ckpt_path(arm: str, seed: int, budget: int) -> str:
    os.makedirs(CKPT, exist_ok=True)
    return os.path.join(CKPT, f"{arm}_seed{seed}_budget{budget}.pt")


def train_one(arm: str, seed: int, budget: int, lr: float, wd: float) -> dict:
    torch = _require_torch()
    torch.manual_seed(0)
    ensure_seed_cache(seed, max_steps=max(PILOT_BUDGETS))
    blob = load_train_val_cache(seed)
    batches = np.load(cache_paths(seed)["batches"])
    if batches.shape[0] < budget:
        raise RuntimeError("precomputed batches shorter than budget")

    raw, _masks = init_arm_params(seed, arm)
    params, mask_t, tensors = torch_params_from_raw(torch, arm, raw)
    opt = torch.optim.Adam(
        tensors, lr=lr, betas=(ADAM_BETA1, ADAM_BETA2), eps=ADAM_EPS, weight_decay=wd
    )

    train_u = blob["train_u"]
    train_xB = blob["train_xB"]
    train_cand = blob["train_cand"]
    train_slot = blob["train_slot"]
    train_depth = blob["train_depth"]

    t0 = time.time()
    last_loss = None
    diverged = False
    diverge_reason = None
    diverge_step = None

    for step in range(budget):
        idx = batches[step]
        depths_np = train_depth[idx]
        cand_b = torch.from_numpy(np.asarray(train_cand[idx], dtype=np.int64))
        slot_b = torch.from_numpy(np.asarray(train_slot[idx], dtype=np.int64))
        if arm == "B":
            xb = torch.from_numpy(np.asarray(train_xB[idx], dtype=np.float32))
            logits = mlp_forward(torch, params, xb)
        else:
            params["W"].data.mul_(mask_t)
            u_pad = torch.from_numpy(pad_u_batch(train_u[idx], depths_np))
            depths_t = torch.from_numpy(np.asarray(depths_np, dtype=np.int64))
            logits = rnn_forward_padded(torch, params, u_pad, depths_t, arm)
        if not tensors_finite(torch, [logits]):
            diverged = True
            diverge_reason = "nonfinite_logits"
            diverge_step = step
            break
        cand_logits = gather_candidate_logits(torch, logits, cand_b)
        loss = torch.nn.functional.cross_entropy(cand_logits, slot_b)
        if not torch.isfinite(loss):
            diverged = True
            diverge_reason = "nonfinite_loss"
            diverge_step = step
            break
        opt.zero_grad(set_to_none=True)
        loss.backward()
        grads = [p.grad for p in tensors]
        if not tensors_finite(torch, grads):
            diverged = True
            diverge_reason = "nonfinite_gradient"
            diverge_step = step
            break
        opt.step()
        if arm != "B":
            params["W"].data.mul_(mask_t)
        if not tensors_finite(torch, tensors):
            diverged = True
            diverge_reason = "nonfinite_parameter"
            diverge_step = step
            break
        last_loss = float(loss.detach())

    result = {
        "ok": (not diverged),
        "diverged": bool(diverged),
        "reason": diverge_reason,
        "diverge_step": diverge_step,
        "last_loss": last_loss,
        "seconds": time.time() - t0,
        "n_params": count_params(arm, raw),
        "init_rng_id": rng_id(seed, INIT_TAG[arm]),
        "train_rng_id": rng_id(seed, 6),
        "val_rng_id": rng_id(seed, 7),
        "world_rng_id": rng_id(seed, 12),
        "heldback_rng_id": rng_id(seed, 14),
        "mask_rng_id": (
            rng_id(seed, 2)
            if arm in ("F", "T")
            else rng_id(seed, 3)
            if arm == "S"
            else None
        ),
        "budget": int(budget),
        "lr": float(lr),
        "wd": float(wd),
        "arm": arm,
        "seed": int(seed),
    }

    if diverged:
        result.update(_zero_eval_block())
        return result

    # Persist weights for a later floor check at the selected budget.
    path = ckpt_path(arm, seed, budget)
    torch.save({k: v.detach().cpu() for k, v in params.items()}, path)
    result["ckpt"] = path

    val_metrics = evaluate_split(torch, arm, params, mask_t, blob, "val")
    train_metrics = evaluate_split(torch, arm, params, mask_t, blob, "train")
    if val_metrics["nonfinite"] or train_metrics["nonfinite"]:
        result["ok"] = False
        result["diverged"] = True
        result["reason"] = "nonfinite_eval_logits"
        result.update(_zero_eval_block())
        return result
    result.update(_flatten_eval("val", val_metrics))
    result.update(_flatten_eval("trainfit", train_metrics))
    return result


def _zero_eval_block() -> dict:
    out = {
        "val_acc": 0.0,
        "val_correct": 0,
        "val_n": N_VAL,
        "trainfit_acc": 0.0,
        "trainfit_correct": 0,
        "trainfit_n": N_TRAIN,
    }
    for d in TRAIN_DEPTHS:
        n = {1: N_TRAIN_D1, 2: N_TRAIN_D2, 3: N_TRAIN_D3}[d]
        out[f"trainfit_d{d}_acc"] = 0.0
        out[f"trainfit_d{d}_correct"] = 0
        out[f"trainfit_d{d}_n"] = n
    return out


def _flatten_eval(prefix: str, metrics: dict) -> dict:
    out = {
        f"{prefix}_acc": float(metrics["acc"]),
        f"{prefix}_correct": int(metrics["correct"]),
        f"{prefix}_n": int(metrics["n"]),
    }
    if "per_depth" in metrics:
        for d, row in metrics["per_depth"].items():
            out[f"{prefix}_d{d}_acc"] = float(row["acc"])
            out[f"{prefix}_d{d}_correct"] = int(row["correct"])
            out[f"{prefix}_d{d}_n"] = int(row["n"])
    return out


def evaluate_split(torch, arm: str, params, mask_t, blob: dict, split: str) -> dict:
    if split == "val":
        u = blob["val_u"]
        xB = blob["val_xB"]
        cand = blob["val_cand"]
        slot = blob["val_slot"]
        depth = blob["val_depth"]
    elif split == "train":
        u = blob["train_u"]
        xB = blob["train_xB"]
        cand = blob["train_cand"]
        slot = blob["train_slot"]
        depth = blob["train_depth"]
    else:
        raise ValueError(split)
    return evaluate_arrays(torch, arm, params, mask_t, u, xB, cand, slot, depth)


def evaluate_arrays(torch, arm, params, mask_t, u, xB, cand, slot, depth) -> dict:
    n = int(slot.shape[0])
    correct = 0
    per_depth = {}
    nonfinite = False
    with torch.no_grad():
        if arm != "B" and mask_t is not None:
            params["W"].data.mul_(mask_t)
        for d in sorted(set(int(x) for x in depth.tolist())):
            sel = np.flatnonzero(depth == d)
            d_correct = 0
            for i in range(0, len(sel), 256):
                idx = sel[i : i + 256]
                cand_b = torch.from_numpy(np.asarray(cand[idx], dtype=np.int64))
                slot_b = torch.from_numpy(np.asarray(slot[idx], dtype=np.int64))
                if arm == "B":
                    xb = torch.from_numpy(np.asarray(xB[idx], dtype=np.float32))
                    logits = mlp_forward(torch, params, xb)
                else:
                    depths_np = depth[idx]
                    u_pad = torch.from_numpy(pad_u_batch(u[idx], depths_np))
                    depths_t = torch.from_numpy(np.asarray(depths_np, dtype=np.int64))
                    logits = rnn_forward_padded(torch, params, u_pad, depths_t, arm)
                if not tensors_finite(torch, [logits]):
                    nonfinite = True
                    break
                pred = gather_candidate_logits(torch, logits, cand_b).argmax(dim=1)
                hit = int((pred == slot_b).sum().item())
                d_correct += hit
                correct += hit
            if nonfinite:
                break
            per_depth[d] = {
                "correct": d_correct,
                "n": int(len(sel)),
                "acc": d_correct / max(1, len(sel)),
            }
    if nonfinite:
        return {"nonfinite": True, "acc": 0.0, "correct": 0, "n": n, "per_depth": {}}
    return {
        "nonfinite": False,
        "acc": correct / n,
        "correct": correct,
        "n": n,
        "per_depth": per_depth,
    }


def load_ckpt_params(torch, arm: str, seed: int, budget: int):
    raw, _ = init_arm_params(seed, arm)
    params, mask_t, _ = torch_params_from_raw(torch, arm, raw)
    path = ckpt_path(arm, seed, budget)
    state = torch.load(path, map_location="cpu", weights_only=True)
    for k, v in params.items():
        v.data.copy_(state[k])
    if arm != "B":
        params["W"].data.mul_(mask_t)
    return params, mask_t, raw


def evaluate_heldout_one(arm: str, seed: int, budget: int) -> dict:
    torch = _require_torch()
    ensure_seed_cache(seed)
    blob = load_train_val_cache(seed)
    world = blob["world"]
    held = generate_pilot_heldout(seed, world)
    params, mask_t, raw = load_ckpt_params(torch, arm, seed, budget)
    metrics = evaluate_arrays(
        torch,
        arm,
        params,
        mask_t,
        held["u"],
        held["xB"],
        held["cand"],
        held["slot"],
        held["depth"],
    )
    out = {
        "arm": arm,
        "seed": int(seed),
        "budget": int(budget),
        "heldout_rng_id": rng_id(seed, 13),
        "n_params": count_params(arm, raw),
        "nonfinite": bool(metrics["nonfinite"]),
    }
    if metrics["nonfinite"]:
        out.update(
            {
                "heldout_acc": 0.0,
                "heldout_correct": 0,
                "heldout_n": N_PILOT_HELDOUT,
                "heldout_d4_acc": 0.0,
                "heldout_d4_correct": 0,
                "heldout_d4_n": 334,
                "heldout_d5_acc": 0.0,
                "heldout_d5_correct": 0,
                "heldout_d5_n": 333,
                "heldout_d6_acc": 0.0,
                "heldout_d6_correct": 0,
                "heldout_d6_n": 333,
            }
        )
        return out
    out["heldout_acc"] = float(metrics["acc"])
    out["heldout_correct"] = int(metrics["correct"])
    out["heldout_n"] = int(metrics["n"])
    for d in (4, 5, 6):
        row = metrics["per_depth"][d]
        out[f"heldout_d{d}_acc"] = float(row["acc"])
        out[f"heldout_d{d}_correct"] = int(row["correct"])
        out[f"heldout_d{d}_n"] = int(row["n"])
    return out


# ---------------------------------------------------------------------------
# Invariants (pilot seed 21001 only; calibration seed 21101 is sealed)
# ---------------------------------------------------------------------------

def run_invariants(seed: int = INVARIANT_SEED) -> dict:
    if seed != INVARIANT_SEED:
        raise RuntimeError("pilot structural self-check is defined on seed 21001 only")
    assert_protocol_unchanged()
    report = {"seed": seed, "checks": {}, "pass": True, "tag13_generated": False}

    def record(name, ok, detail=None):
        report["checks"][name] = {"ok": bool(ok), "detail": detail}
        if not ok:
            report["pass"] = False

    ids = []
    for s in PILOT_SEEDS:
        for tag in sorted(PILOT_TAGS_ALWAYS):
            ids.append(rng_id(s, tag))
    record("rng_ids_unique", len(ids) == len(set(ids)), {"n": len(ids)})
    record(
        "rng_envelope_pilot",
        min(ids) >= 4_410_101 and max(ids) <= 4_434_099,
        {"min": min(ids), "max": max(ids)},
    )

    refused = []
    for s in CAL_SEEDS[:1] + TEST_SEEDS[:1] + [21101, 21201]:
        try:
            make_rng(s, 6)
            refused.append(False)
        except ForbiddenSeed:
            refused.append(True)
    for tag in (4, 8, 13, 15, 16, 20, 21, 22, 99):
        try:
            make_rng(21001, tag)
            refused.append(False)
        except ForbiddenSeed:
            refused.append(True)
    record("forbidden_seeds_and_tags_refused", all(refused), {"n": len(refused)})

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
        off = params[arm]["W"][masks[arm] == 0]
        record(f"{arm}_offmask_zero", bool(np.all(off == 0.0)), None)
    params["B"] = init_B_params(seed)
    counts["B"] = count_params("B", params["B"])
    f_count = counts["F"]
    for arm in ARMS:
        rel = (counts[arm] - f_count) / f_count
        record(f"params_{arm}_within_1pct", abs(rel) <= 0.01, {"count": counts[arm], "rel": rel})
        record(f"params_{arm}_equals_frozen", counts[arm] == FROZEN_PARAMS[arm], counts[arm])

    for depth, frozen in FROZEN_MACS.items():
        n_mac = count_macs_rnn(depth)
        record(f"rnn_macs_depth_{depth}", n_mac == frozen, n_mac)
        for arm in RECURRENT_ARMS:
            rel = (n_mac - frozen) / frozen
            record(f"ops_{arm}_depth_{depth}_within_5pct", abs(rel) <= 0.05, rel)
    record("ops_B", count_macs_B() == FROZEN_MACS_B, count_macs_B())

    world = draw_world(seed)
    record("world_permutations", all(len(set(int(x) for x in world[r])) == N_ENT for r in range(N_REL)), None)

    payload = generate_train_val(seed)
    train, val = payload["train"], payload["val"]
    record("train_n", train["n"] == N_TRAIN, train["n"])
    record("val_n", val["n"] == N_VAL, val["n"])
    record("train_depths", set(int(d) for d in train["depth"]) <= {1, 2, 3}, None)
    record("val_depth_3_only", set(int(d) for d in val["depth"]) == {3}, None)
    dcount = {d: int(np.sum(train["depth"] == d)) for d in (1, 2, 3)}
    record("train_depth_counts", dcount == {1: 64, 2: 256, 3: 819}, dcount)
    record("no_train_val_overlap", len(set(train["keys"]) & set(val["keys"])) == 0, None)
    record("no_duplicate_train", len(set(train["keys"])) == N_TRAIN, None)
    record("no_duplicate_val", len(set(val["keys"])) == N_VAL, None)
    record("rnn_input_step_dim", train["u"].shape[-1] == RNN_INPUT_DIM, None)
    record("B_input_dim", train["xB"].shape[-1] == B_INPUT_DIM, None)

    # Sequential encoding: step 1 has start+rel; later steps have zero start block.
    u0 = train["u"][0]
    d0 = int(train["depth"][0])
    record("step1_start_onehot", abs(float(u0[0, :N_ENT].sum()) - 1.0) < 1e-6, None)
    if d0 >= 2:
        record("later_steps_zero_start_block", bool(np.all(u0[1:d0, :N_ENT] == 0.0)), None)

    unique_ok = True
    for split in (train, val):
        for i in range(split["n"]):
            row = split["cand"][i]
            if len(set(int(v) for v in row)) != K_ANS:
                unique_ok = False
                break
            if int(row[int(split["slot"][i])]) != int(split["correct"][i]):
                unique_ok = False
                break
        if not unique_ok:
            break
    record("unique_answers_among_K", unique_ok, None)

    # Preferential set size: at most 5, so at least 2 uniform fills.
    pref_ok = True
    max_pref = 0
    for start, rels in [(int(train["starts"][i]), tuple(int(r) for r in train["rels"][i] if r >= 0)) for i in range(train["n"])]:
        correct = follow(world, start, rels)
        pref = preferential_entities(world, start, rels, correct)
        max_pref = max(max_pref, len(pref))
        if len(pref) > 5:
            pref_ok = False
            break
    record("preferential_at_most_5", pref_ok, {"max_pref": max_pref})

    torch = _require_torch()
    raw = params["T"]
    tparams = {k: torch.from_numpy(raw[k]) for k in ("U", "W", "b", "Wr", "br")}
    u = torch.zeros(1, 3, RNN_INPUT_DIM)
    u[0, 0, 0] = 1.0
    u[0, 0, N_ENT + 0] = 1.0
    u[0, 1, N_ENT + 1] = 1.0
    u[0, 2, N_ENT + 2] = 1.0
    depths = torch.tensor([3], dtype=torch.int64)
    with torch.no_grad():
        logits_T = rnn_forward_padded(torch, tparams, u, depths, "T")
        fparams = {k: torch.from_numpy(params["F"][k]) for k in ("U", "W", "b", "Wr", "br")}
        logits_F = rnn_forward_padded(torch, fparams, u, depths, "F")
        # Depth-1: T and F must match for the same weights, because freeze starts after x_1.
        u1 = u[:, :1, :]
        d1 = torch.tensor([1], dtype=torch.int64)
        logits_T1 = rnn_forward_padded(torch, tparams, u1, d1, "T")
        logits_F_same = rnn_forward_padded(torch, tparams, u1, d1, "F")
    record("T_forward_finite", bool(torch.isfinite(logits_T).all()), None)
    record("F_forward_finite", bool(torch.isfinite(logits_F).all()), None)
    record("T_equals_F_at_depth_1_same_weights", bool(torch.allclose(logits_T1, logits_F_same)), None)

    # Per-item readout: a depth-1 item padded with later zeros must match unpadded depth-1.
    u_pad = torch.zeros(1, 3, RNN_INPUT_DIM)
    u_pad[:, :1, :] = u1
    with torch.no_grad():
        logits_pad = rnn_forward_padded(torch, fparams, u_pad, d1, "F")
        logits_unpad = rnn_forward_padded(torch, fparams, u1, d1, "F")
    record("padded_readout_matches_own_step", bool(torch.allclose(logits_pad, logits_unpad)), None)

    b_chance = delivered_bits_per_item(0.875)
    record("bits_zero_at_chance", b_chance == 0.0, b_chance)

    # Tag 13 must still be refused during invariants.
    try:
        make_rng(seed, 13)
        record("tag13_refused_before_budget", False, None)
    except ForbiddenSeed:
        record("tag13_refused_before_budget", True, None)

    report["param_counts"] = counts
    report["ops"] = {str(k): count_macs_rnn(k) for k in FROZEN_MACS}
    report["ops_B"] = count_macs_B()
    report["rng_ids_checked"] = sorted(set(ids))
    return report


# ---------------------------------------------------------------------------
# Pilot
# ---------------------------------------------------------------------------

SCORE_FIELDS = [
    "arm",
    "seed",
    "budget",
    "lr",
    "wd",
    "ok",
    "diverged",
    "reason",
    "diverge_step",
    "val_acc",
    "val_correct",
    "val_n",
    "trainfit_acc",
    "trainfit_correct",
    "trainfit_n",
    "trainfit_d1_acc",
    "trainfit_d1_correct",
    "trainfit_d1_n",
    "trainfit_d2_acc",
    "trainfit_d2_correct",
    "trainfit_d2_n",
    "trainfit_d3_acc",
    "trainfit_d3_correct",
    "trainfit_d3_n",
    "last_loss",
    "seconds",
    "n_params",
    "init_rng_id",
    "train_rng_id",
    "val_rng_id",
    "world_rng_id",
    "heldback_rng_id",
    "mask_rng_id",
]


def scores_csv_path() -> str:
    os.makedirs(RES, exist_ok=True)
    return os.path.join(RES, "pilot_scores.csv")


def load_done_keys() -> set[tuple]:
    path = scores_csv_path()
    done = set()
    if not os.path.exists(path):
        return done
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            done.add((row["arm"], int(row["seed"]), int(row["budget"])))
    return done


def append_score(row: dict) -> None:
    path = scores_csv_path()
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SCORE_FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in SCORE_FIELDS})


def _train_worker(job: dict) -> dict:
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    return train_one(job["arm"], job["seed"], job["budget"], job["lr"], job["wd"])


def _heldout_worker(job: dict) -> dict:
    global ALLOW_TAG13
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    ALLOW_TAG13 = True
    return evaluate_heldout_one(job["arm"], job["seed"], job["budget"])


def load_score_rows() -> list[dict]:
    path = scores_csv_path()
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def pooled_val(rows: list[dict], budget: int) -> dict:
    out = {}
    for arm in ARMS:
        sel = [r for r in rows if r["arm"] == arm and int(r["budget"]) == int(budget)]
        if len(sel) != len(PILOT_SEEDS):
            raise RuntimeError(f"expected 5 pilot seeds for {arm} budget {budget}, got {len(sel)}")
        correct = sum(int(r["val_correct"]) for r in sel)
        n = sum(int(r["val_n"]) for r in sel)
        out[arm] = {"correct": correct, "n": n, "acc": correct / n}
    return out


def bars_for_budget(pooled: dict) -> dict:
    rec = {arm: pooled[arm]["acc"] for arm in RECURRENT_ARMS}
    bar1 = any(rec[arm] >= BAR_ANY for arm in RECURRENT_ARMS)
    bar2 = all(rec[arm] >= BAR_EACH for arm in RECURRENT_ARMS)
    return {
        "bar_0_50_at_least_one_FSTL": bool(bar1),
        "bar_0_175_each_FSTL": bool(bar2),
        "both_bars_met": bool(bar1 and bar2),
        "B_reported_only": pooled["B"]["acc"],
        "accuracies": {arm: pooled[arm]["acc"] for arm in ARMS},
    }


def select_budget(rows: list[dict]) -> dict:
    per_budget = {}
    selected = None
    for budget in PILOT_BUDGETS:
        pooled = pooled_val(rows, budget)
        bars = bars_for_budget(pooled)
        per_budget[str(budget)] = {"pooled_val": pooled, "bars": bars}
        if selected is None and bars["both_bars_met"]:
            selected = int(budget)
    return {"per_budget": per_budget, "selected_budget": selected}


def run_pilot(workers: int = 4) -> dict:
    assert_protocol_unchanged()
    os.makedirs(RES, exist_ok=True)
    inv = run_invariants(INVARIANT_SEED)
    inv_path = os.path.join(RES, "seed21001_invariants.json")
    with open(inv_path, "w") as f:
        json.dump(inv, f, indent=2)
    if not inv["pass"]:
        raise RuntimeError(f"seed-21001 invariants failed: {inv_path}")

    for seed in PILOT_SEEDS:
        print(f"preparing pilot train/val data seed={seed} (no tag 13)", flush=True)
        ensure_seed_cache(seed, max_steps=max(PILOT_BUDGETS))

    done = load_done_keys()
    jobs = []
    for budget in PILOT_BUDGETS:
        for arm in ARMS:
            for seed in PILOT_SEEDS:
                key = (arm, seed, int(budget))
                if key in done:
                    continue
                jobs.append(
                    {
                        "arm": arm,
                        "seed": seed,
                        "budget": int(budget),
                        "lr": float(PILOT_LR),
                        "wd": float(PILOT_WD),
                    }
                )
    print(f"pilot jobs remaining: {len(jobs)} (already done {len(done)})", flush=True)
    t0 = time.time()
    n_done = 0
    if workers <= 1:
        for job in jobs:
            result = _train_worker(job)
            append_score(result)
            n_done += 1
            print(
                f"[{n_done}/{len(jobs)}] {result['arm']} seed={result['seed']} "
                f"budget={result['budget']} val={result.get('val_acc')} "
                f"ok={result.get('ok')} {result.get('seconds', 0):.1f}s",
                flush=True,
            )
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(_train_worker, job): job for job in jobs}
            for fut in as_completed(futs):
                result = fut.result()
                append_score(result)
                n_done += 1
                print(
                    f"[{n_done}/{len(jobs)}] {result['arm']} seed={result['seed']} "
                    f"budget={result['budget']} val={result.get('val_acc')} "
                    f"ok={result.get('ok')} {result.get('seconds', 0):.1f}s "
                    f"elapsed={time.time()-t0:.0f}s",
                    flush=True,
                )
    train_seconds = time.time() - t0
    print(f"pilot training finished in {train_seconds:.1f}s", flush=True)

    rows = load_score_rows()
    selection = select_budget(rows)
    selected = selection["selected_budget"]
    floor = {
        "ran": False,
        "reason": "no budget met the training-depth bars; held-out pilot queries were not generated",
        "outcome": None,
        "per_arm": None,
    }
    heldout_rows = []
    if selected is not None:
        print(f"budget {selected} selected; generating tag-13 held-out floor check", flush=True)
        global ALLOW_TAG13
        ALLOW_TAG13 = True
        jobs_h = [{"arm": arm, "seed": seed, "budget": int(selected)} for arm in ARMS for seed in PILOT_SEEDS]
        t1 = time.time()
        if workers <= 1:
            for job in jobs_h:
                heldout_rows.append(_heldout_worker(job))
        else:
            with ProcessPoolExecutor(max_workers=workers) as ex:
                futs = {ex.submit(_heldout_worker, job): job for job in jobs_h}
                for fut in as_completed(futs):
                    heldout_rows.append(fut.result())
        print(f"floor-check evaluation finished in {time.time()-t1:.1f}s", flush=True)
        per_arm = {}
        for arm in ARMS:
            sel = [r for r in heldout_rows if r["arm"] == arm]
            correct = sum(int(r["heldout_correct"]) for r in sel)
            n = sum(int(r["heldout_n"]) for r in sel)
            per_arm[arm] = {"correct": correct, "n": n, "acc": correct / n}
        # Pass/fail only: fail iff every one of F, S and T is < 0.20.
        floor_fail = all(per_arm[arm]["acc"] < FLOOR for arm in FLOOR_ARMS)
        floor = {
            "ran": True,
            "budget": int(selected),
            "n_queries": 5 * N_PILOT_HELDOUT,
            "per_arm": per_arm,
            "outcome": "FAIL" if floor_fail else "PASS",
            "rule": "FAIL iff every one of F, S and T is < 0.20 pooled over pilot seeds and depths 4-6",
        }
        hpath = os.path.join(RES, "pilot_heldout_floor.csv")
        fields = [
            "arm",
            "seed",
            "budget",
            "heldout_acc",
            "heldout_correct",
            "heldout_n",
            "heldout_d4_acc",
            "heldout_d4_correct",
            "heldout_d4_n",
            "heldout_d5_acc",
            "heldout_d5_correct",
            "heldout_d5_n",
            "heldout_d6_acc",
            "heldout_d6_correct",
            "heldout_d6_n",
            "nonfinite",
            "heldout_rng_id",
            "n_params",
        ]
        with open(hpath, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for r in sorted(heldout_rows, key=lambda x: (x["arm"], x["seed"])):
                w.writerow({k: r.get(k, "") for k in fields})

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
        {"arm": r["arm"], "seed": int(r["seed"]), "budget": int(r["budget"]), "reason": r["reason"]}
        for r in rows
        if str(r["diverged"]).lower() in ("true", "1")
    ]
    summary = {
        "stage": "learnability_pilot",
        "protocol_commit": PROTOCOL_COMMIT,
        "protocol_blob": PROTOCOL_BLOB,
        "pilot_seeds": PILOT_SEEDS,
        "calibration_seeds_touched": False,
        "test_seeds_touched": False,
        "tag20_touched": False,
        "lr": PILOT_LR,
        "wd": PILOT_WD,
        "budgets": list(PILOT_BUDGETS),
        "selection": selection,
        "selected_budget": selected,
        "floor_check": floor,
        "pilot_outcome": overall,
        "stop_reason": stop_reason,
        "nonfinite_runs": nonfinite,
        "wall_clock_training_s": train_seconds,
        "n_train_runs": len(rows),
    }
    with open(os.path.join(RES, "pilot.json"), "w") as f:
        json.dump(summary, f, indent=2)
    return summary


def run_calibration_stage(*_a, **_k):
    raise ForbiddenStage(
        "PF-J29 calibration is hard-disabled in this pilot-only stage. "
        "Seeds 21101-21110 must not be generated or evaluated."
    )


def run_test_stage(*_a, **_k):
    raise ForbiddenStage(
        "PF-J29 confirmatory test is hard-disabled. "
        "Seeds 21201-21240 and tag 20 must not be generated or evaluated."
    )


def main(argv=None):
    p = argparse.ArgumentParser(description="PF-J29 learnability-pilot implementation")
    p.add_argument(
        "--stage",
        choices=("invariants", "pilot", "calibrate", "test"),
        default="pilot",
    )
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args(argv)
    if args.stage == "calibrate":
        run_calibration_stage()
    if args.stage == "test":
        run_test_stage()
    if args.stage == "invariants":
        inv = run_invariants()
        os.makedirs(RES, exist_ok=True)
        path = os.path.join(RES, "seed21001_invariants.json")
        with open(path, "w") as f:
            json.dump(inv, f, indent=2)
        print(json.dumps({"pass": inv["pass"], "path": path}, indent=2))
        if not inv["pass"]:
            sys.exit(1)
        return
    summary = run_pilot(workers=max(1, args.workers))
    print(json.dumps({k: summary[k] for k in ("pilot_outcome", "selected_budget", "stop_reason")}, indent=2))
    if summary["pilot_outcome"] != "PASS":
        # Failure is a valid protocol outcome; exit 0 after recording it.
        return


if __name__ == "__main__":
    main()
