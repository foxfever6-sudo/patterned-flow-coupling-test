"""PF-J32: Redesign after PF-J31 pilot floor failure — directed local ring-flow vs locality-matched controls.

Implements PROTOCOL.md revision 1 (SHA-256
2f85a6d2968a7b7f786d92598243022076384fbd74c02909e80c12999fff19b8,
blob 9e2dd02b1a4d6d2a4ff5d94e510f6ba09314cb4a, commit
69e08bd87167ced320748572929dbf4ef821d652).

Task, world, training and readout conventions marked "carried over" in the
protocol are copied from pf-j30-compositional-fixed-world/src/pf_j30.py at
commit 807089b9d96d8098274941a64d6f57015a7dc98b. Mask-wiring conventions
for S and F_mod, and standalone-analysis isolation, are copied from
pf-j31-locality-vs-flow/src/pf_j31.py at commit
6260184386017925bf27b35c3cbba02361de1a2c, with STREAM_BASE 2610000.

This module implements the five recurrent arms, matching checks, the
seed/tag firewall, firewalled diagnostics D1-D6, the Section 3
learnability pilot, and the Section 6 calibration/freeze stage.
Calibration seeds 24101-24110 are allowed only inside --stage calibrate.
Confirmatory test seeds 24201-24250 stay hard-refused. Tags 8, 15, 20, 21
and 22 stay hard-refused. Tag 13 is generated only after at least one
listed budget passes Step 1, only on pilot seeds 24001-24005. --stage test
raises. --stage static-masks is restricted to seed 24001.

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
CACHE = os.environ.get("PF_J32_CACHE", "/tmp/pf_j32_cache")
CKPT = os.environ.get("PF_J32_CKPT", "/tmp/pf_j32_ckpts")

PROTOCOL_COMMIT = "69e08bd87167ced320748572929dbf4ef821d652"
PROTOCOL_BLOB = "9e2dd02b1a4d6d2a4ff5d94e510f6ba09314cb4a"
PROTOCOL_SHA256 = "2f85a6d2968a7b7f786d92598243022076384fbd74c02909e80c12999fff19b8"
# N4: carried-over task/world/training/readout source.
PF_J30_SOURCE_COMMIT = "807089b9d96d8098274941a64d6f57015a7dc98b"
PF_J30_SOURCE_PATH = "pf-j30-compositional-fixed-world/src/pf_j30.py"
PF_J31_SOURCE_COMMIT = "6260184386017925bf27b35c3cbba02361de1a2c"
PF_J31_SOURCE_PATH = "pf-j31-locality-vs-flow/src/pf_j31.py"

STREAM_BASE = 2_610_000
PILOT_SEEDS = [24001, 24002, 24003, 24004, 24005]
CAL_SEEDS = [24101, 24102, 24103, 24104, 24105, 24106, 24107, 24108, 24109, 24110]
TEST_SEEDS = list(range(24201, 24251))
INVARIANT_SEED = 24001  # protocol: pre-pilot / pilot structural self-check (seed 24001 only)

N_ENT = 32
N_REL = 4
K_ANS = 8
N_UNITS = 256
N_STAGES = 32
STAGE_SIZE = 8
N_MOD = 8
MOD_SIZE = 32
ALPHA = 0.5
RNN_INPUT_DIM = 36
N_NNZ_W = 3072
K_DEGREE = 12
S_SWAPS = 30_720
FMOD_WITHIN = 272
FMOD_FORWARD = 128

N_SEQ_D3 = 64
N_HOLD_SEQ = 16
N_DEPTH3 = 2048
N_VAL = 512
N_TRAIN = 2176
N_TRAIN_D1 = 128
N_TRAIN_D2 = 512
N_TRAIN_D3 = 1536
TRAIN_DEPTHS = (1, 2, 3)
PILOT_HELDOUT_COUNTS = {4: 334, 5: 333, 6: 333}
TEST_HELDOUT_COUNTS = {4: 1000, 5: 1000, 6: 1000}
N_PILOT_HELDOUT = 1000
MAX_DEPTH = 6
STATIC_MASK_SEED = 24001  # protocol: pre-pilot static checks on seed 24001 only

BATCH = 128
PILOT_BUDGETS = (25_000, 50_000)
PILOT_LR = 3e-3
PILOT_WD = 1e-4
ADAM_BETA1 = 0.9
ADAM_BETA2 = 0.999
ADAM_EPS = 1e-8

BAR_ANY = 0.70
BAR_EACH = 0.35
FLOOR = 0.20
RIDGE_LAMBDA = 1e-2

C_MAC = 4.6e-12
C_READ = 5.0e-12
C_WRITE = 5.0e-12

ARMS = ("F_dir", "L_sym", "L_ring", "S", "F_mod")
PRIMARY_ARMS = ("F_dir", "L_sym", "L_ring", "S")
INIT_TAG = {"F_dir": 1, "S": 9, "L_sym": 10, "L_ring": 11, "F_mod": 5}

# Tags permitted during the learnability pilot. Tag 13 is gated separately.
PILOT_TAGS_ALWAYS = {1, 2, 3, 5, 6, 7, 9, 10, 11, 12, 14, 16, 17}
TAG_MASK_RESERVED = 4
TAG_VAL_PILOT_CAL = 7
TAG_VAL_TEST = 8
TAG_PILOT_HELDOUT = 13
TAG_SHORTCUT = 15
TAG_CONFIRMATORY_HELDOUT = 20
TAG_BOOTSTRAP = 21
TAG_HARDWARE = 22
TAG_D5 = 16
TAG_D6 = 17

FROZEN_PARAMS = {arm: 20_768 for arm in ARMS}
FROZEN_MACS = {
    1: 82_944,
    2: 157_696,
    3: 232_448,
    4: 307_200,
    5: 381_952,
    6: 456_704,
}

# Calibration is enabled only inside --stage calibrate / worker processes.
# Test stays hard-disabled in this calibration-stage code.
CALIBRATION_STAGE_ENABLED = os.environ.get("PF_J32_CALIBRATE") == "1"
TEST_STAGE_ENABLED = False
ALLOW_TAG13 = False  # set True only after at least one listed budget passes Step 1
CAL_INVARIANT_SEED = 24101
LR_GRID = (3e-4, 1e-3, 3e-3, 1e-2, 2e-2, 3e-2)
WD_GRID = (0.0, 1e-4, 1e-3)
TRIALS_PER_ARM = len(LR_GRID) * len(WD_GRID)
EDGE_LR = (3e-4, 3e-2)
EDGE_WD = (0.0, 1e-3)
PROTOCOL_PLANNING_SD = 0.024690
PROTOCOL_N = 50

INTRA_OFFSETS = (1, 2, 6, 7)
LSYM_INTER_OFFSETS = (0, 1, 4, 7)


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


def calibration_stage_active() -> bool:
    return bool(CALIBRATION_STAGE_ENABLED or os.environ.get("PF_J32_CALIBRATE") == "1")


def train_val_seeds() -> list[int]:
    seeds = list(PILOT_SEEDS)
    if calibration_stage_active():
        seeds.extend(CAL_SEEDS)
    return seeds


def val_candidate_tag(seed: int) -> int:
    """Tag 7 on pilot/calibration seeds. Tag 8 is confirmatory-only and refused here."""
    if int(seed) in TEST_SEEDS:
        raise ForbiddenSeed(f"refusing test seed {seed}: tag 8 is confirmatory-only")
    return TAG_VAL_PILOT_CAL


def _refuse_confirmatory_and_reserved_tags(seed: int, tag: int) -> None:
    if tag == TAG_CONFIRMATORY_HELDOUT:
        raise ForbiddenSeed("refusing tag=20: confirmatory held-out queries are sealed")
    if tag == TAG_VAL_TEST:
        raise ForbiddenSeed("refusing tag=8: held-back validity queries are confirmatory-only")
    if tag == TAG_SHORTCUT:
        raise ForbiddenSeed("refusing tag=15: shortcut fallback is confirmatory-only")
    if tag == TAG_BOOTSTRAP:
        raise ForbiddenSeed("refusing tag=21: bootstrap stream is confirmatory-only")
    if tag == TAG_HARDWARE:
        raise ForbiddenSeed("refusing tag=22: hardware interleaving is confirmatory-only")
    if tag == TAG_MASK_RESERVED:
        raise ForbiddenSeed(
            "refusing tag=4: F_dir/L_sym/L_ring masks are deterministic; tag 4 is reserved and not drawn"
        )


def assert_seed_allowed(seed: int, tag: int) -> None:
    seed = int(seed)
    tag = int(tag)
    if seed in TEST_SEEDS:
        raise ForbiddenSeed(
            f"refusing test seed {seed} (tag={tag}): "
            "seeds 24201-24250 are sealed until a later approved confirmatory stage"
        )
    if seed in CAL_SEEDS:
        if not calibration_stage_active():
            raise ForbiddenSeed(
                f"refusing calibration seed {seed} (tag={tag}): "
                "seeds 24101-24110 are allowed only during the calibrate stage"
            )
        if tag == TAG_PILOT_HELDOUT:
            raise ForbiddenSeed(
                "refusing tag=13: pilot held-out queries are never generated on calibration seeds"
            )
        _refuse_confirmatory_and_reserved_tags(seed, tag)
        if tag not in PILOT_TAGS_ALWAYS:
            raise ForbiddenSeed(f"refusing unused/reserved/undeclared tag {tag}")
        return
    if seed not in PILOT_SEEDS:
        raise ForbiddenSeed(f"refusing undeclared seed {seed}")
    _refuse_confirmatory_and_reserved_tags(seed, tag)
    if tag == TAG_PILOT_HELDOUT:
        if not ALLOW_TAG13:
            raise ForbiddenSeed(
                "refusing tag=13: pilot held-out queries are generated only after "
                "at least one listed budget passes Step 1"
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
    digest = sha256_file(path)
    blob = git_blob_sha1(path)
    if digest != PROTOCOL_SHA256:
        raise ProtocolDrift(f"PROTOCOL.md sha256 {digest} != frozen {PROTOCOL_SHA256}")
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
    # Dense recurrent product 65,536 + U u 9,216 per step, plus readout 8,192.
    return int(depth) * (N_UNITS * N_UNITS + N_UNITS * RNN_INPUT_DIM) + N_ENT * N_UNITS


# ---------------------------------------------------------------------------
# World, queries, candidates
# Carried over from pf_j30.py @ 807089b9d96d8098274941a64d6f57015a7dc98b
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


def enumerate_d3_sequences() -> list[tuple[int, int, int]]:
    return [tuple(int(r) for r in rels) for rels in product(range(N_REL), repeat=3)]


def follow(world: np.ndarray, start: int, rels: tuple[int, ...] | list[int]) -> int:
    ent = int(start)
    for r in rels:
        ent = int(world[int(r), ent])
    return ent


def intermediates(world: np.ndarray, start: int, rels: tuple[int, ...]) -> list[int]:
    ents = []
    ent = int(start)
    for r in rels:
        ent = int(world[int(r), ent])
        ents.append(ent)
    return ents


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


def pack_split(
    world: np.ndarray,
    queries: list[tuple[int, tuple[int, ...]]],
    cand,
    slot,
    correct,
) -> dict:
    n = len(queries)
    depths = np.array([len(rels) for _, rels in queries], dtype=np.int16)
    starts = np.array([s for s, _ in queries], dtype=np.int16)
    max_d = int(depths.max()) if n else 0
    u = np.zeros((n, max_d, RNN_INPUT_DIM), dtype=np.float32)
    rels_pad = np.full((n, max_d), -1, dtype=np.int16)
    inter = np.full((n, max_d), -1, dtype=np.int16)
    keys = []
    for i, (start, rels) in enumerate(queries):
        seq = encode_rnn_sequence(start, rels)
        u[i, : seq.shape[0]] = seq
        rels_pad[i, : len(rels)] = np.asarray(rels, dtype=np.int16)
        ents = intermediates(world, start, rels)
        inter[i, : len(ents)] = np.asarray(ents, dtype=np.int16)
        keys.append(query_key(start, rels))
    packed_correct = np.asarray(correct, dtype=np.int16)
    if n and not np.array_equal(packed_correct, inter[np.arange(n), depths - 1]):
        raise RuntimeError("final intermediate entity does not match correct answer")
    return {
        "n": n,
        "starts": starts,
        "rels": rels_pad,
        "depth": depths,
        "u": u,
        "cand": np.asarray(cand, dtype=np.int64),
        "slot": np.asarray(slot, dtype=np.int64),
        "correct": packed_correct,
        "inter": inter,
        "keys": keys,
        "world": world,
    }


def select_heldback_depth3(
    seed: int,
) -> tuple[list[tuple[int, tuple[int, ...]]], list[tuple[int, tuple[int, ...]]], list[tuple[int, int, int]]]:
    """Tag 14: hold back 16 of 64 lexicographic length-3 sequences for all 32 starts."""
    sequences = enumerate_d3_sequences()
    if len(sequences) != N_SEQ_D3:
        raise RuntimeError("depth-3 sequence enumeration size mismatch")
    rng = make_rng(seed, 14)
    chosen = rng.choice(N_SEQ_D3, size=N_HOLD_SEQ, replace=False)
    held_seq_idx = set(int(i) for i in chosen)
    held_seqs = [sequences[i] for i in sorted(held_seq_idx)]
    held_set = set(held_seqs)
    held = []
    remain = []
    for start, rels in enumerate_queries(3):
        if rels in held_set:
            held.append((start, rels))
        else:
            remain.append((start, rels))
    held = sorted(held, key=lambda q: (q[0], q[1]))
    remain = sorted(remain, key=lambda q: (q[0], q[1]))
    if len(held) != N_VAL or len(remain) != N_TRAIN_D3:
        raise RuntimeError("held-back depth-3 split has the wrong size")
    if len(held_seqs) != N_HOLD_SEQ:
        raise RuntimeError("held-back sequence count mismatch")
    return held, remain, held_seqs


def training_queries(remain_d3: list[tuple[int, tuple[int, ...]]]) -> list[tuple[int, tuple[int, ...]]]:
    qs = enumerate_queries(1) + enumerate_queries(2) + list(remain_d3)
    qs = sorted(qs, key=lambda q: query_key(q[0], q[1]))
    if len(qs) != N_TRAIN:
        raise RuntimeError(f"training set size {len(qs)} != {N_TRAIN}")
    return qs


def generate_train_val(seed: int) -> dict:
    if seed not in train_val_seeds():
        raise ForbiddenSeed(f"train/val generation refused for seed {seed}")
    world = draw_world(seed)
    held, remain_d3, held_seqs = select_heldback_depth3(seed)
    train_q = training_queries(remain_d3)
    val_q = sorted(held, key=lambda q: (q[0], q[1]))

    rng6 = make_rng(seed, 6)
    tr_cand, tr_slot, tr_correct = [], [], []
    for start, rels in train_q:
        cand, slot, correct = draw_candidates(rng6, world, start, rels)
        tr_cand.append(cand)
        tr_slot.append(slot)
        tr_correct.append(correct)

    val_tag = val_candidate_tag(seed)
    rng_val = make_rng(seed, val_tag)
    va_cand, va_slot, va_correct = [], [], []
    for start, rels in val_q:
        cand, slot, correct = draw_candidates(rng_val, world, start, rels)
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
    held_seq_set = set(tuple(s) for s in held_seqs)
    for i in range(train["n"]):
        if int(train["depth"][i]) == 3:
            rels = tuple(int(r) for r in train["rels"][i] if r >= 0)
            if rels in held_seq_set:
                raise RuntimeError("held-back sequence leaked into training")
    return {
        "seed": seed,
        "world": world,
        "train": train,
        "val": val,
        "held_seqs": held_seqs,
        "rng_ids": {
            "world": rng_id(seed, 12),
            "heldback_select": rng_id(seed, 14),
            "train_candidates_and_order": rng_id(seed, 6),
            "val_candidates": rng_id(seed, val_candidate_tag(seed)),
        },
        "tag6_after_candidates": rng6,
    }


def generate_heldout_queries(
    seed: int,
    world: np.ndarray,
    tag: int,
    counts: dict,
) -> dict:
    """Shared held-out generator for tag 13 and tag 20 (audit note NB2).

    Draw order, matching PF-J30 @ 807089b and PF-J31 @ 6260184:
    depths 4, 5, 6 in that order; without replacement from the sorted
    query list at each depth; all queries drawn before candidate sets
    within each depth.
    """
    rng = make_rng(seed, tag)
    queries: list[tuple[int, tuple[int, ...]]] = []
    cand_rows, slots, corrects = [], [], []
    per_depth = {}
    for depth in (4, 5, 6):
        sorted_q = enumerate_queries(depth)
        n_draw = int(counts[depth])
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
    packed["rng_id"] = rng_id(seed, tag)
    packed["queries"] = queries
    packed["tag"] = int(tag)
    return packed


def generate_pilot_heldout(seed: int, world: np.ndarray) -> dict:
    """Tag 13. Caller must have set ALLOW_TAG13 after a Step 1 pass."""
    if seed not in PILOT_SEEDS:
        raise ForbiddenSeed(f"pilot held-out generation refused for seed {seed}")
    return generate_heldout_queries(seed, world, TAG_PILOT_HELDOUT, PILOT_HELDOUT_COUNTS)


def generate_confirmatory_heldout(seed: int, world: np.ndarray) -> dict:
    """Tag 20. Same generator as tag 13. Hard-refused in this pre-pilot code."""
    if not TEST_STAGE_ENABLED:
        raise ForbiddenStage("confirmatory held-out generation requires --stage test")
    if seed not in TEST_SEEDS:
        raise ForbiddenSeed(f"confirmatory held-out generation refused for seed {seed}")
    return generate_heldout_queries(
        seed, world, TAG_CONFIRMATORY_HELDOUT, TEST_HELDOUT_COUNTS
    )


def precompute_batch_indices(seed: int, n_train: int, n_steps: int) -> np.ndarray:
    """Replay tag 6 through candidate draws, then emit n_steps batches of 128 indices."""
    data_world = draw_world(seed)
    held, remain_d3, _held_seqs = select_heldback_depth3(seed)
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
        "heldout": os.path.join(CACHE, f"seed{seed}_heldout.npz"),
    }


def save_train_val_cache(seed: int, payload: dict) -> None:
    paths = cache_paths(seed)
    np.savez_compressed(
        paths["data"],
        world=payload["world"],
        held_seqs=np.asarray(payload["held_seqs"], dtype=np.int16),
        train_u=payload["train"]["u"],
        train_cand=payload["train"]["cand"],
        train_slot=payload["train"]["slot"],
        train_depth=payload["train"]["depth"],
        train_correct=payload["train"]["correct"],
        train_starts=payload["train"]["starts"],
        train_rels=payload["train"]["rels"],
        train_inter=payload["train"]["inter"],
        val_u=payload["val"]["u"],
        val_cand=payload["val"]["cand"],
        val_slot=payload["val"]["slot"],
        val_depth=payload["val"]["depth"],
        val_correct=payload["val"]["correct"],
        val_starts=payload["val"]["starts"],
        val_rels=payload["val"]["rels"],
        val_inter=payload["val"]["inter"],
    )


def load_train_val_cache(seed: int) -> dict:
    paths = cache_paths(seed)
    z = np.load(paths["data"])
    return {k: z[k] for k in z.files}


def save_heldout_cache(seed: int, packed: dict) -> None:
    paths = cache_paths(seed)
    np.savez_compressed(
        paths["heldout"],
        u=packed["u"],
        cand=packed["cand"],
        slot=packed["slot"],
        depth=packed["depth"],
        correct=packed["correct"],
        starts=packed["starts"],
        rels=packed["rels"],
        inter=packed["inter"],
    )


def load_heldout_cache(seed: int) -> dict:
    paths = cache_paths(seed)
    z = np.load(paths["heldout"])
    blob = {k: z[k] for k in z.files}
    blob["n"] = int(blob["slot"].shape[0])
    return blob


def atomic_np_save(path: str, arr: np.ndarray) -> None:
    """Write a .npy file via a same-directory temp file, then os.replace."""
    directory = os.path.dirname(path) or "."
    tmp = os.path.join(directory, f".{os.path.basename(path)}.{os.getpid()}.tmp")
    try:
        with open(tmp, "wb") as f:
            np.save(f, arr)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def ensure_seed_cache(seed: int, max_steps: int = max(PILOT_BUDGETS)) -> None:
    if seed not in train_val_seeds():
        raise ForbiddenSeed(f"cache refused for seed {seed}")
    paths = cache_paths(seed)
    if not os.path.exists(paths["data"]):
        payload = generate_train_val(seed)
        save_train_val_cache(seed, payload)
    if (not os.path.exists(paths["batches"])) or np.load(paths["batches"], mmap_mode="r").shape[0] < max_steps:
        batches = precompute_batch_indices(seed, N_TRAIN, max_steps)
        atomic_np_save(paths["batches"], batches)


def ensure_heldout_cache(seed: int) -> dict:
    if not ALLOW_TAG13:
        raise ForbiddenSeed("held-out cache refused: tag 13 is gated on a Step 1 pass at a listed budget")
    paths = cache_paths(seed)
    if not os.path.exists(paths["heldout"]):
        blob = load_train_val_cache(seed)
        packed = generate_pilot_heldout(seed, blob["world"])
        train_keys = set()
        for i in range(int(blob["train_depth"].shape[0])):
            d = int(blob["train_depth"][i])
            train_keys.add((d, int(blob["train_starts"][i]), tuple(int(r) for r in blob["train_rels"][i, :d])))
        val_keys = set()
        for i in range(int(blob["val_depth"].shape[0])):
            d = int(blob["val_depth"][i])
            val_keys.add((d, int(blob["val_starts"][i]), tuple(int(r) for r in blob["val_rels"][i, :d])))
        held_keys = set(packed["keys"])
        if train_keys & held_keys or val_keys & held_keys:
            raise RuntimeError("held-out queries overlap train or val_d3_sys")
        if len(held_keys) != N_PILOT_HELDOUT:
            raise RuntimeError("held-out split has duplicates or wrong size")
        save_heldout_cache(seed, packed)
    return load_heldout_cache(seed)


# ---------------------------------------------------------------------------
# Masks and parameters
# ---------------------------------------------------------------------------

def _unit_index(stage: int, pos: int) -> int:
    return int(stage) * STAGE_SIZE + int(pos)


def build_F_dir_mask() -> np.ndarray:
    """Deterministic directed local ring-flow. mask[dst, src] = 1."""
    mask = np.zeros((N_UNITS, N_UNITS), dtype=np.uint8)
    for i in range(N_UNITS):
        s = i // STAGE_SIZE
        p = i % STAGE_SIZE
        for j in INTRA_OFFSETS:
            src = _unit_index(s, (p + j) % STAGE_SIZE)
            mask[i, src] = 1
        prev = (s - 1) % N_STAGES
        for q in range(STAGE_SIZE):
            mask[i, _unit_index(prev, q)] = 1
    if int(mask.sum()) != N_NNZ_W:
        raise RuntimeError(f"F_dir mask nnz {int(mask.sum())} != {N_NNZ_W}")
    return mask


def build_L_sym_mask() -> np.ndarray:
    """Deterministic stage- and distance-matched symmetric local ring."""
    mask = np.zeros((N_UNITS, N_UNITS), dtype=np.uint8)
    for i in range(N_UNITS):
        s = i // STAGE_SIZE
        p = i % STAGE_SIZE
        for j in INTRA_OFFSETS:
            src = _unit_index(s, (p + j) % STAGE_SIZE)
            mask[i, src] = 1
        prev = (s - 1) % N_STAGES
        nxt = (s + 1) % N_STAGES
        for j in LSYM_INTER_OFFSETS:
            mask[i, _unit_index(prev, (p + j) % STAGE_SIZE)] = 1
            mask[i, _unit_index(nxt, (p + j) % STAGE_SIZE)] = 1
    if int(mask.sum()) != N_NNZ_W:
        raise RuntimeError(f"L_sym mask nnz {int(mask.sum())} != {N_NNZ_W}")
    return mask


def build_L_ring_mask() -> np.ndarray:
    """Deterministic uniform symmetric ring lattice, d in {1..6}."""
    mask = np.zeros((N_UNITS, N_UNITS), dtype=np.uint8)
    for i in range(N_UNITS):
        for dist in range(1, 7):
            mask[i, (i + dist) % N_UNITS] = 1
            mask[i, (i - dist) % N_UNITS] = 1
    if int(mask.sum()) != N_NNZ_W:
        raise RuntimeError(f"L_ring mask nnz {int(mask.sum())} != {N_NNZ_W}")
    return mask


def build_F_mod_mask(seed: int) -> np.ndarray:
    """8-module acyclic organised flow. Conventions copied from pf_j30.py @ 807089b.

    Module m occupies units [m*32, (m+1)*32). Within-module draws happen first
    for m = 0..7, then forward draws for adjacent pairs m -> m+1 for m = 0..6.
    Pair index `chosen` maps as row = chosen // 32, col = chosen % 32, matching
    PF-J30. Within-module count is 272 (PF-J31/PF-J32); forward count remains 128.
    Self-loops remain legal, as in PF-J30.
    """
    rng = make_rng(seed, 2)
    mask = np.zeros((N_UNITS, N_UNITS), dtype=np.uint8)
    for m in range(N_MOD):
        rows = np.arange(m * MOD_SIZE, (m + 1) * MOD_SIZE)
        cols = rows
        chosen = rng.choice(MOD_SIZE * MOD_SIZE, size=FMOD_WITHIN, replace=False)
        rr = rows[chosen // MOD_SIZE]
        cc = cols[chosen % MOD_SIZE]
        mask[rr, cc] = 1
    for m in range(N_MOD - 1):
        dst = np.arange((m + 1) * MOD_SIZE, (m + 2) * MOD_SIZE)
        src = np.arange(m * MOD_SIZE, (m + 1) * MOD_SIZE)
        chosen = rng.choice(MOD_SIZE * MOD_SIZE, size=FMOD_FORWARD, replace=False)
        rr = dst[chosen // MOD_SIZE]
        cc = src[chosen % MOD_SIZE]
        mask[rr, cc] = 1
    if int(mask.sum()) != N_NNZ_W:
        raise RuntimeError(f"F_mod mask nnz {int(mask.sum())} != {N_NNZ_W}")
    return mask


def _edge_list(mask: np.ndarray) -> list[tuple[int, int]]:
    """Row-major nonzero listing from np.nonzero: each edge stored as (src, dst).

    Copied from pf_j30.py @ 807089b. numpy.nonzero returns (row, col) = (dst, src)
    in C-order, so the list is ordered by increasing destination, then source.
    """
    dst, src = np.nonzero(mask)
    return [(int(s), int(d)) for d, s in zip(dst, src)]


def build_S_mask(seed: int, f_dir_mask: np.ndarray) -> np.ndarray:
    """Degree-preserving directed rewiring of F_dir.

    Swap definition, edge-list order and attempt cap copied from pf_j30.py @
    807089b. PF-J31/PF-J32 add self-loop rejection: a proposed swap is rejected when
    either new edge is a self-loop (a == d or c == b).
    """
    rng = make_rng(seed, 3)
    mask = f_dir_mask.copy()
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
        # Identity swap: same source or same destination.
        if a == c or b == d:
            continue
        # Duplicate-edge swap.
        if mask[d, a] or mask[b, c]:
            continue
        # PF-J31/PF-J32: self-loops disallowed.
        if a == d or c == b:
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
    if int(np.trace(mask)) != 0:
        raise RuntimeError("S rewiring produced a self-loop")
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
        cols = np.flatnonzero(mask[i])
        # Protocol zero-fan-in rule: if in_degree(i) == 0, row i of W remains
        # all zeros, 0 RNG draws are consumed for that row, and no exception
        # is raised. Primary arms have in_degree 12 by construction; this
        # branch exists for F_mod.
        if fan_in == 0:
            continue
        w[i, cols] = rng.normal(0.0, 1.0 / fan_in, size=fan_in).astype(np.float32)
    b = np.zeros(N_UNITS, dtype=np.float32)
    wr = rng.normal(0.0, 1.0 / N_UNITS, size=(N_ENT, N_UNITS)).astype(np.float32)
    br = np.zeros(N_ENT, dtype=np.float32)
    return {"U": u, "W": w, "b": b, "Wr": wr, "br": br, "mask": mask.astype(np.uint8)}


def count_params(arm: str, params: dict) -> int:
    nnz = int(params["mask"].sum())
    return int(params["U"].size + nnz + params["b"].size + params["Wr"].size + params["br"].size)


def masks_for_seed(seed: int) -> dict:
    f_dir = build_F_dir_mask()
    return {
        "F_dir": f_dir,
        "L_sym": build_L_sym_mask(),
        "L_ring": build_L_ring_mask(),
        "S": build_S_mask(seed, f_dir),
        "F_mod": build_F_mod_mask(seed),
    }


def _fmod_has_organised_flow(mask: np.ndarray) -> bool:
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


def _no_self_loops(mask: np.ndarray) -> bool:
    return int(np.trace(mask)) == 0


def _uniform_degree(mask: np.ndarray, k: int = K_DEGREE) -> bool:
    in_deg, out_deg = degrees(mask)
    return bool(np.all(in_deg == k) and np.all(out_deg == k))


def _stage_distance_counts(mask: np.ndarray) -> dict:
    intra = 0
    forward = 0
    backward = 0
    other = 0
    for dst in range(N_UNITS):
        sd = dst // STAGE_SIZE
        for src in range(N_UNITS):
            if not mask[dst, src]:
                continue
            ss = src // STAGE_SIZE
            if ss == sd:
                intra += 1
            elif ss == (sd - 1) % N_STAGES:
                forward += 1
            elif ss == (sd + 1) % N_STAGES:
                backward += 1
            else:
                other += 1
    return {"intra": intra, "forward": forward, "backward": backward, "other": other}


# ---------------------------------------------------------------------------
# Models
# Carried over from pf_j30.py @ 807089b9d96d8098274941a64d6f57015a7dc98b
# ---------------------------------------------------------------------------

def _require_torch():
    import torch

    torch.set_num_threads(1)
    return torch


def rnn_states(torch, params, u_pad):
    """u_pad: (B, Tmax, 36). Returns stacked hidden states (Tmax, B, N)."""
    U = params["U"]
    W = params["W"]
    b = params["b"]
    batch, tmax, _ = u_pad.shape
    h = torch.zeros(batch, N_UNITS, dtype=u_pad.dtype, device=u_pad.device)
    states = []
    for t in range(tmax):
        u_t = u_pad[:, t, :]
        Uu = u_t @ U.T
        pre = h @ W.T + Uu + b
        h = (1.0 - ALPHA) * h + ALPHA * torch.tanh(pre)
        states.append(h)
    return torch.stack(states, dim=0)


def rnn_forward_padded(torch, params, u_pad, depths):
    """Readout from each item's own step k. Returns 32-way logits."""
    stacked = rnn_states(torch, params, u_pad)
    batch = u_pad.shape[0]
    gather_t = (depths - 1).to(dtype=torch.int64)
    idx = gather_t.view(1, batch, 1).expand(1, batch, N_UNITS)
    h_k = stacked.gather(0, idx).squeeze(0)
    return h_k @ params["Wr"].T + params["br"]


def rnn_train_loss(torch, params, u_pad, depths, inter):
    """Per-step full 32-way CE; L_train = mean over t=1..k; batch = unweighted mean."""
    stacked = rnn_states(torch, params, u_pad)
    tmax = stacked.shape[0]
    batch = stacked.shape[1]
    item_loss = torch.zeros(batch, dtype=stacked.dtype, device=stacked.device)
    logits_all = []
    for t in range(tmax):
        logits = stacked[t] @ params["Wr"].T + params["br"]
        logits_all.append(logits)
        active = depths > t
        if bool(active.any()):
            ce = torch.nn.functional.cross_entropy(
                logits[active], inter[active, t], reduction="none"
            )
            item_loss = item_loss.clone()
            item_loss[active] = item_loss[active] + ce
    item_loss = item_loss / depths.to(dtype=item_loss.dtype)
    loss = item_loss.mean()
    return loss, logits_all, stacked


def gather_candidate_logits(torch, logits32, cand):
    return torch.gather(logits32, 1, cand)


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
    masks = masks_for_seed(seed)
    raw = init_rnn_params(seed, arm, masks[arm])
    return raw, masks


def torch_params_from_raw(torch, raw: dict):
    params = {
        "U": torch.nn.Parameter(torch.from_numpy(raw["U"].copy())),
        "W": torch.nn.Parameter(torch.from_numpy(raw["W"].copy())),
        "b": torch.nn.Parameter(torch.from_numpy(raw["b"].copy())),
        "Wr": torch.nn.Parameter(torch.from_numpy(raw["Wr"].copy())),
        "br": torch.nn.Parameter(torch.from_numpy(raw["br"].copy())),
    }
    mask_t = torch.from_numpy(raw["mask"].astype(np.float32))
    return params, mask_t, list(params.values())


def atomic_torch_save(torch, obj, path: str) -> None:
    """Write a checkpoint via a same-directory temp file, then os.replace."""
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    tmp = os.path.join(directory, f".{os.path.basename(path)}.{os.getpid()}.tmp")
    try:
        torch.save(obj, tmp)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def ckpt_path(arm: str, seed: int, budget: int) -> str:
    os.makedirs(CKPT, exist_ok=True)
    return os.path.join(CKPT, f"{arm}_seed{seed}_budget{budget}.pt")


def train_one(
    arm: str,
    seed: int,
    budget: int,
    lr: float,
    wd: float,
    ckpt_file: str | None = None,
) -> dict:
    torch = _require_torch()
    torch.manual_seed(0)
    ensure_seed_cache(seed, max_steps=max(PILOT_BUDGETS))
    blob = load_train_val_cache(seed)
    batches = np.load(cache_paths(seed)["batches"])
    if batches.shape[0] < budget:
        raise RuntimeError("precomputed batches shorter than budget")

    raw, _masks = init_arm_params(seed, arm)
    params, mask_t, tensors = torch_params_from_raw(torch, raw)
    opt = torch.optim.Adam(
        tensors, lr=lr, betas=(ADAM_BETA1, ADAM_BETA2), eps=ADAM_EPS, weight_decay=wd
    )

    train_u = blob["train_u"]
    train_depth = blob["train_depth"]
    train_inter = blob["train_inter"]

    t0 = time.time()
    last_loss = None
    diverged = False
    diverge_reason = None
    diverge_step = None

    for step in range(budget):
        idx = batches[step]
        depths_np = train_depth[idx]
        params["W"].data.mul_(mask_t)
        u_pad = torch.from_numpy(pad_u_batch(train_u[idx], depths_np))
        depths_t = torch.from_numpy(np.asarray(depths_np, dtype=np.int64))
        tmax = int(u_pad.shape[1])
        inter_t = torch.from_numpy(np.asarray(train_inter[idx, :tmax], dtype=np.int64))
        loss, logits_all, _stacked = rnn_train_loss(
            torch, params, u_pad, depths_t, inter_t
        )
        if not tensors_finite(torch, logits_all):
            diverged = True
            diverge_reason = "nonfinite_logits"
            diverge_step = step
            break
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
        params["W"].data.mul_(mask_t)
        if not tensors_finite(torch, tensors):
            diverged = True
            diverge_reason = "nonfinite_parameter"
            diverge_step = step
            break
        last_loss = float(loss.detach())

    mask_rng = None
    if arm == "F_mod":
        mask_rng = rng_id(seed, 2)
    elif arm == "S":
        mask_rng = rng_id(seed, 3)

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
        "val_rng_id": rng_id(seed, val_candidate_tag(seed)),
        "world_rng_id": rng_id(seed, 12),
        "heldback_rng_id": rng_id(seed, 14),
        "mask_rng_id": mask_rng,
        "budget": int(budget),
        "lr": float(lr),
        "wd": float(wd),
        "arm": arm,
        "seed": int(seed),
    }

    if diverged:
        result.update(_zero_eval_block())
        return result

    path = ckpt_file if ckpt_file is not None else ckpt_path(arm, seed, budget)
    atomic_torch_save(torch, {k: v.detach().cpu() for k, v in params.items()}, path)
    result["ckpt"] = path

    val_metrics = evaluate_split(torch, params, mask_t, blob, "val")
    train_metrics = evaluate_split(torch, params, mask_t, blob, "train")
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
        "val_bits": 0.0,
        "trainfit_acc": 0.0,
        "trainfit_correct": 0,
        "trainfit_n": N_TRAIN,
    }
    for d, n in ((1, N_TRAIN_D1), (2, N_TRAIN_D2), (3, N_TRAIN_D3)):
        out[f"trainfit_d{d}_acc"] = 0.0
        out[f"trainfit_d{d}_correct"] = 0
        out[f"trainfit_d{d}_n"] = n
    return out


def _flatten_eval(prefix: str, metrics: dict) -> dict:
    err = 1.0 - float(metrics["acc"])
    out = {
        f"{prefix}_acc": float(metrics["acc"]),
        f"{prefix}_correct": int(metrics["correct"]),
        f"{prefix}_n": int(metrics["n"]),
    }
    if prefix == "val":
        out["val_bits"] = float(metrics["n"]) * delivered_bits_per_item(err)
    if "per_depth" in metrics:
        for d, row in metrics["per_depth"].items():
            out[f"{prefix}_d{d}_acc"] = float(row["acc"])
            out[f"{prefix}_d{d}_correct"] = int(row["correct"])
            out[f"{prefix}_d{d}_n"] = int(row["n"])
    return out


def evaluate_split(torch, params, mask_t, blob: dict, split: str) -> dict:
    if split == "val":
        u = blob["val_u"]
        cand = blob["val_cand"]
        slot = blob["val_slot"]
        depth = blob["val_depth"]
    elif split == "train":
        u = blob["train_u"]
        cand = blob["train_cand"]
        slot = blob["train_slot"]
        depth = blob["train_depth"]
    else:
        raise ValueError(split)
    return evaluate_arrays(torch, params, mask_t, u, cand, slot, depth)


def evaluate_arrays(torch, params, mask_t, u, cand, slot, depth) -> dict:
    n = int(slot.shape[0])
    correct = 0
    per_depth = {}
    nonfinite = False
    with torch.no_grad():
        if mask_t is not None:
            params["W"].data.mul_(mask_t)
        for d in sorted(set(int(x) for x in depth.tolist())):
            sel = np.flatnonzero(depth == d)
            d_correct = 0
            for i in range(0, len(sel), 256):
                idx = sel[i : i + 256]
                cand_b = torch.from_numpy(np.asarray(cand[idx], dtype=np.int64))
                slot_b = torch.from_numpy(np.asarray(slot[idx], dtype=np.int64))
                depths_np = depth[idx]
                u_pad = torch.from_numpy(pad_u_batch(u[idx], depths_np))
                depths_t = torch.from_numpy(np.asarray(depths_np, dtype=np.int64))
                logits = rnn_forward_padded(torch, params, u_pad, depths_t)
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


def load_ckpt_params(torch, arm: str, seed: int, budget: int, ckpt_file: str | None = None):
    raw, _ = init_arm_params(seed, arm)
    params, mask_t, _ = torch_params_from_raw(torch, raw)
    path = ckpt_file if ckpt_file is not None else ckpt_path(arm, seed, budget)
    state = torch.load(path, map_location="cpu", weights_only=True)
    for k, v in params.items():
        v.data.copy_(state[k])
    params["W"].data.mul_(mask_t)
    return params, mask_t, raw


def extract_hidden_and_logits(torch, params, mask_t, u, depth):
    """Return hidden states (n, k, 256) padded, 32-way final logits, and per-step logits."""
    n = int(depth.shape[0])
    max_d = int(depth.max()) if n else 0
    hidden = np.zeros((n, max_d, N_UNITS), dtype=np.float32)
    step_logits = np.zeros((n, max_d, N_ENT), dtype=np.float32)
    final_logits = np.zeros((n, N_ENT), dtype=np.float32)
    nonfinite = False
    with torch.no_grad():
        if mask_t is not None:
            params["W"].data.mul_(mask_t)
        for d in sorted(set(int(x) for x in depth.tolist())):
            sel = np.flatnonzero(depth == d)
            for i in range(0, len(sel), 256):
                idx = sel[i : i + 256]
                depths_np = depth[idx]
                u_pad = torch.from_numpy(pad_u_batch(u[idx], depths_np))
                stacked = rnn_states(torch, params, u_pad)
                logits_k = stacked[d - 1] @ params["Wr"].T + params["br"]
                if not tensors_finite(torch, [stacked, logits_k]):
                    nonfinite = True
                    break
                h_np = stacked.cpu().numpy()  # (d, b, N)
                for t in range(d):
                    hidden[idx, t] = h_np[t]
                    step_logits[idx, t] = (
                        stacked[t] @ params["Wr"].T + params["br"]
                    ).cpu().numpy()
                final_logits[idx] = logits_k.cpu().numpy()
            if nonfinite:
                break
    return {
        "hidden": hidden,
        "step_logits": step_logits,
        "final_logits": final_logits,
        "nonfinite": nonfinite,
    }


def argmax_lowest(scores: np.ndarray) -> np.ndarray:
    """Argmax with ties broken by lowest index (numpy argmax already does this)."""
    return np.argmax(scores, axis=-1)


def fit_ridge_probe(hidden_rows: np.ndarray, targets: np.ndarray) -> np.ndarray:
    """W = (X^T X + λI)^{-1} X^T Y; intercept unpenalised. Returns (257, 32)."""
    x = np.asarray(hidden_rows, dtype=np.float64)
    y_idx = np.asarray(targets, dtype=np.int64)
    n = x.shape[0]
    X = np.concatenate([x, np.ones((n, 1), dtype=np.float64)], axis=1)
    Y = np.zeros((n, N_ENT), dtype=np.float64)
    Y[np.arange(n), y_idx] = 1.0
    xtx = X.T @ X
    reg = RIDGE_LAMBDA * np.eye(N_UNITS + 1, dtype=np.float64)
    reg[-1, -1] = 0.0
    W = np.linalg.solve(xtx + reg, X.T @ Y)
    return W


def apply_ridge_probe(W: np.ndarray, hidden_rows: np.ndarray) -> np.ndarray:
    x = np.asarray(hidden_rows, dtype=np.float64)
    n = x.shape[0]
    X = np.concatenate([x, np.ones((n, 1), dtype=np.float64)], axis=1)
    scores = X @ W
    return argmax_lowest(scores)


def collect_train_probe_rows(hidden: np.ndarray, depth: np.ndarray, inter: np.ndarray):
    xs = []
    ys = []
    n = int(depth.shape[0])
    for i in range(n):
        k = int(depth[i])
        for t in range(k):
            xs.append(hidden[i, t])
            ys.append(int(inter[i, t]))
    return np.stack(xs, axis=0), np.asarray(ys, dtype=np.int64)


def probe_intermediate_accuracy(pred_steps, inter, depth, steps=None) -> dict:
    """Full 32-way accuracy at intermediate steps t=1..k-1."""
    n = int(depth.shape[0])
    per_t = {}
    correct = 0
    total = 0
    max_d = int(depth.max()) if n else 0
    for t in range(max_d):
        c = 0
        m = 0
        for i in range(n):
            k = int(depth[i])
            if t >= k - 1:
                continue
            if steps is not None and (t + 1) not in steps:
                continue
            m += 1
            if int(pred_steps[i, t]) == int(inter[i, t]):
                c += 1
        if m:
            per_t[str(t + 1)] = {"correct": c, "n": m, "acc": c / m}
            correct += c
            total += m
    return {
        "correct": correct,
        "n": total,
        "acc": (correct / total) if total else None,
        "per_step": per_t,
    }


def onehop_logit_table(torch, params, mask_t) -> np.ndarray:
    """32-way logits for every depth-1 query (start, relation). Shape (32, 4, 32)."""
    table = np.zeros((N_ENT, N_REL, N_ENT), dtype=np.float32)
    us = []
    for e in range(N_ENT):
        for r in range(N_REL):
            us.append(encode_rnn_sequence(e, (r,))[0])
    u = np.stack(us, axis=0)[:, None, :]
    depth = np.ones(N_ENT * N_REL, dtype=np.int16)
    extracted = extract_hidden_and_logits(torch, params, mask_t, u, depth)
    if extracted["nonfinite"]:
        raise RuntimeError("nonfinite one-hop logits")
    logits = extracted["final_logits"]
    k = 0
    for e in range(N_ENT):
        for r in range(N_REL):
            table[e, r] = logits[k]
            k += 1
    return table


def d3_self_consistency(final_logits, starts, rels, depth, world, table) -> dict:
    n = int(depth.shape[0])
    pred_k = argmax_lowest(final_logits)
    match = 0
    n_err = 0
    agree = 0
    for i in range(n):
        k = int(depth[i])
        e_hat = int(starts[i])
        for t in range(k):
            r = int(rels[i, t])
            e_hat = int(argmax_lowest(table[e_hat, r]))
        true = follow(world, int(starts[i]), tuple(int(rels[i, t]) for t in range(k)))
        if int(pred_k[i]) == e_hat:
            match += 1
        if e_hat != true:
            n_err += 1
            if int(pred_k[i]) == e_hat:
                agree += 1
    return {
        "SC_match": match / n,
        "SC_match_correct": match,
        "n": n,
        "n_err": n_err,
        "SC_err_agree": (agree / n_err) if n_err else None,
        "SC_err_agree_correct": agree,
    }


def _query_list_from_blob(starts, rels, depth) -> list[tuple[int, tuple[int, ...]]]:
    out = []
    n = int(depth.shape[0])
    for i in range(n):
        d = int(depth[i])
        out.append((int(starts[i]), tuple(int(r) for r in rels[i, :d])))
    return out


def d5_eval_split(rng, world, train_map, queries, cand, correct) -> dict:
    n = len(queries)
    hits = 0
    for i, (start, rels) in enumerate(queries):
        key = query_key(start, rels)
        if key in train_map:
            pred_ent = train_map[key]
        else:
            slot = int(rng.integers(0, K_ANS))
            pred_ent = int(cand[i, slot])
        if pred_ent == int(correct[i]):
            hits += 1
    return {"correct": hits, "n": n, "acc": hits / n}


def _majority_map(train_starts, train_rels, train_depth, train_correct, key_fn) -> dict:
    counts: dict = {}
    n = int(train_depth.shape[0])
    for i in range(n):
        d = int(train_depth[i])
        start = int(train_starts[i])
        rels = tuple(int(r) for r in train_rels[i, :d])
        key = key_fn(start, rels)
        ans = int(train_correct[i])
        bucket = counts.setdefault(key, np.zeros(N_ENT, dtype=np.int32))
        bucket[ans] += 1
    pref = {}
    for key, bucket in counts.items():
        pref[key] = int(np.argmax(bucket))
    return pref


def d6_predict_one(rng, preferred, cand_row) -> int:
    cand_list = [int(c) for c in cand_row]
    if preferred is not None and preferred in cand_list:
        return int(preferred)
    slot = int(rng.integers(0, K_ANS))
    return cand_list[slot]


def d6_eval_queries(rng, pref_map, key_fn, queries, cand, correct) -> dict:
    hits = 0
    n = len(queries)
    for i, (start, rels) in enumerate(queries):
        key = key_fn(start, rels)
        preferred = pref_map.get(key, None)
        pred = d6_predict_one(rng, preferred, cand[i])
        if pred == int(correct[i]):
            hits += 1
    return {"correct": hits, "n": n, "acc": hits / n}


def key_start(start, rels):
    return int(start)


def key_last_rel(start, rels):
    return int(rels[-1])


def key_start_last(start, rels):
    return (int(start), int(rels[-1]))


def compute_d5_d6_for_seed(seed: int, include_heldout: bool, heldout_blob: dict | None = None) -> dict:
    blob = load_train_val_cache(seed)
    world = blob["world"]
    train_q = _query_list_from_blob(blob["train_starts"], blob["train_rels"], blob["train_depth"])
    val_q = _query_list_from_blob(blob["val_starts"], blob["val_rels"], blob["val_depth"])
    train_map = {
        query_key(s, r): int(blob["train_correct"][i]) for i, (s, r) in enumerate(train_q)
    }
    rng16 = make_rng(seed, TAG_D5)
    d5_val = d5_eval_split(
        rng16, world, train_map, val_q, blob["val_cand"], blob["val_correct"]
    )
    d5_held = None
    held = None
    held_q = None
    if include_heldout:
        held = heldout_blob if heldout_blob is not None else ensure_heldout_cache(seed)
        held_q = _query_list_from_blob(held["starts"], held["rels"], held["depth"])
        d5_held = {"per_depth": {}, "pooled": None}
        hits = 0
        n = 0
        for d in (4, 5, 6):
            idx = np.flatnonzero(held["depth"] == d)
            qs = [held_q[int(i)] for i in idx]
            row = d5_eval_split(
                rng16, world, train_map, qs, held["cand"][idx], held["correct"][idx]
            )
            d5_held["per_depth"][str(d)] = row
            hits += row["correct"]
            n += row["n"]
        d5_held["pooled"] = {"correct": hits, "n": n, "acc": hits / n}

    maps = {
        "a_start": _majority_map(
            blob["train_starts"], blob["train_rels"], blob["train_depth"], blob["train_correct"], key_start
        ),
        "b_last_relation": _majority_map(
            blob["train_starts"], blob["train_rels"], blob["train_depth"], blob["train_correct"], key_last_rel
        ),
        "c_start_last_relation": _majority_map(
            blob["train_starts"],
            blob["train_rels"],
            blob["train_depth"],
            blob["train_correct"],
            key_start_last,
        ),
    }
    key_fns = {
        "a_start": key_start,
        "b_last_relation": key_last_rel,
        "c_start_last_relation": key_start_last,
    }
    rng17 = make_rng(seed, TAG_D6)
    d6 = {}
    for name in ("a_start", "b_last_relation", "c_start_last_relation"):
        row = {
            "val_d3_sys": d6_eval_queries(
                rng17, maps[name], key_fns[name], val_q, blob["val_cand"], blob["val_correct"]
            )
        }
        if include_heldout:
            per_depth = {}
            hits = 0
            n = 0
            for d in (4, 5, 6):
                idx = np.flatnonzero(held["depth"] == d)
                qs = [held_q[int(i)] for i in idx]
                hd = d6_eval_queries(
                    rng17, maps[name], key_fns[name], qs, held["cand"][idx], held["correct"][idx]
                )
                per_depth[str(d)] = hd
                hits += hd["correct"]
                n += hd["n"]
            row["heldout"] = {"per_depth": per_depth, "pooled": {"correct": hits, "n": n, "acc": hits / n}}
        d6[name] = row
    return {
        "seed": seed,
        "d5_rng_id": rng_id(seed, TAG_D5),
        "d6_rng_id": rng_id(seed, TAG_D6),
        "d5": {"val_d3_sys": d5_val, "heldout": d5_held, "train_acc": 1.0},
        "d6": d6,
        "include_heldout": bool(include_heldout),
    }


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


def diagnostics_one(
    arm: str,
    seed: int,
    budget: int,
    include_heldout: bool,
    ckpt_file: str | None = None,
    heldout_blob: dict | None = None,
) -> dict:
    torch = _require_torch()
    ensure_seed_cache(seed)
    blob = load_train_val_cache(seed)
    path = ckpt_file if ckpt_file is not None else ckpt_path(arm, seed, budget)
    out = {
        "arm": arm,
        "seed": int(seed),
        "budget": int(budget),
        "include_heldout": bool(include_heldout),
        "diverged": False,
    }
    if not os.path.exists(path):
        out["diverged"] = True
        out["reason"] = "missing_checkpoint_or_diverged_run"
        return out
    params, mask_t, raw = load_ckpt_params(torch, arm, seed, budget, ckpt_file=path)

    train_ex = extract_hidden_and_logits(
        torch, params, mask_t, blob["train_u"], blob["train_depth"]
    )
    val_ex = extract_hidden_and_logits(
        torch, params, mask_t, blob["val_u"], blob["val_depth"]
    )
    if train_ex["nonfinite"] or val_ex["nonfinite"]:
        out["diverged"] = True
        out["reason"] = "nonfinite_eval_logits"
        return out

    Xtr, ytr = collect_train_probe_rows(train_ex["hidden"], blob["train_depth"], blob["train_inter"])
    W = fit_ridge_probe(Xtr, ytr)
    n_val = int(blob["val_depth"].shape[0])
    ridge_pred = np.full((n_val, int(blob["val_depth"].max())), -1, dtype=np.int16)
    zero_pred = np.full((n_val, int(blob["val_depth"].max())), -1, dtype=np.int16)
    for i in range(n_val):
        k = int(blob["val_depth"][i])
        for t in range(k):
            ridge_pred[i, t] = int(apply_ridge_probe(W, val_ex["hidden"][i, t][None, :])[0])
            zero_pred[i, t] = int(argmax_lowest(val_ex["step_logits"][i, t]))
    d2 = {
        "applicable": True,
        "val_d3_sys_zero_shot": probe_intermediate_accuracy(
            zero_pred, blob["val_inter"], blob["val_depth"]
        ),
        "val_d3_sys_ridge": probe_intermediate_accuracy(
            ridge_pred, blob["val_inter"], blob["val_depth"]
        ),
        "n_train_probe_rows": int(Xtr.shape[0]),
    }
    if include_heldout:
        held = heldout_blob if heldout_blob is not None else ensure_heldout_cache(seed)
        held_ex = extract_hidden_and_logits(
            torch, params, mask_t, held["u"], held["depth"]
        )
        if held_ex["nonfinite"]:
            out["diverged"] = True
            out["reason"] = "nonfinite_eval_logits"
            return out
        n_h = int(held["depth"].shape[0])
        max_h = int(held["depth"].max())
        ridge_h = np.full((n_h, max_h), -1, dtype=np.int16)
        zero_h = np.full((n_h, max_h), -1, dtype=np.int16)
        for i in range(n_h):
            k = int(held["depth"][i])
            for t in range(k):
                ridge_h[i, t] = int(apply_ridge_probe(W, held_ex["hidden"][i, t][None, :])[0])
                zero_h[i, t] = int(argmax_lowest(held_ex["step_logits"][i, t]))
        d2["heldout_zero_shot"] = probe_intermediate_accuracy(zero_h, held["inter"], held["depth"])
        d2["heldout_ridge"] = probe_intermediate_accuracy(ridge_h, held["inter"], held["depth"])
        d2["heldout_zero_shot_per_depth"] = {}
        d2["heldout_ridge_per_depth"] = {}
        for d in (4, 5, 6):
            sel = held["depth"] == d
            d2["heldout_zero_shot_per_depth"][str(d)] = probe_intermediate_accuracy(
                zero_h[sel], held["inter"][sel], held["depth"][sel]
            )
            d2["heldout_ridge_per_depth"][str(d)] = probe_intermediate_accuracy(
                ridge_h[sel], held["inter"][sel], held["depth"][sel]
            )
    out["D2"] = d2

    table = onehop_logit_table(torch, params, mask_t)
    d3 = {
        "val_d3_sys": d3_self_consistency(
            val_ex["final_logits"],
            blob["val_starts"],
            blob["val_rels"],
            blob["val_depth"],
            blob["world"],
            table,
        )
    }
    if include_heldout:
        held = heldout_blob if heldout_blob is not None else ensure_heldout_cache(seed)
        held_ex = extract_hidden_and_logits(
            torch, params, mask_t, held["u"], held["depth"]
        )
        d3["heldout"] = d3_self_consistency(
            held_ex["final_logits"],
            held["starts"],
            held["rels"],
            held["depth"],
            blob["world"],
            table,
        )
        d3["heldout_per_depth"] = {}
        for d in (4, 5, 6):
            sel = held["depth"] == d
            d3["heldout_per_depth"][str(d)] = d3_self_consistency(
                held_ex["final_logits"][sel],
                held["starts"][sel],
                held["rels"][sel],
                held["depth"][sel],
                blob["world"],
                table,
            )
    out["D3"] = d3
    out["n_params"] = count_params(arm, raw)
    return out


def evaluate_heldout_one(arm: str, seed: int, budget: int) -> dict:
    torch = _require_torch()
    ensure_seed_cache(seed)
    held = ensure_heldout_cache(seed)
    path = ckpt_path(arm, seed, budget)
    out = {
        "arm": arm,
        "seed": int(seed),
        "budget": int(budget),
        "heldout_rng_id": rng_id(seed, 13),
        "nonfinite": False,
    }
    if not os.path.exists(path):
        out["nonfinite"] = True
        out.update(_zero_heldout_block())
        return out
    params, mask_t, raw = load_ckpt_params(torch, arm, seed, budget)
    metrics = evaluate_arrays(
        torch, params, mask_t, held["u"], held["cand"], held["slot"], held["depth"]
    )
    out["n_params"] = count_params(arm, raw)
    if metrics["nonfinite"]:
        out["nonfinite"] = True
        out.update(_zero_heldout_block())
        return out
    out["heldout_acc"] = float(metrics["acc"])
    out["heldout_correct"] = int(metrics["correct"])
    out["heldout_n"] = int(metrics["n"])
    err = 1.0 - float(metrics["acc"])
    out["heldout_bits"] = float(metrics["n"]) * delivered_bits_per_item(err)
    n_mac = 0
    for d in (4, 5, 6):
        row = metrics["per_depth"][d]
        out[f"heldout_d{d}_acc"] = float(row["acc"])
        out[f"heldout_d{d}_correct"] = int(row["correct"])
        out[f"heldout_d{d}_n"] = int(row["n"])
        n_mac += int(row["n"]) * count_macs_rnn(d)
    energy = modelled_energy(n_mac)
    out["heldout_n_mac"] = energy["n_mac"]
    out["heldout_E_J"] = energy["E_primary_J"]
    return out


def _zero_heldout_block() -> dict:
    return {
        "heldout_acc": 0.0,
        "heldout_correct": 0,
        "heldout_n": N_PILOT_HELDOUT,
        "heldout_bits": 0.0,
        "heldout_d4_acc": 0.0,
        "heldout_d4_correct": 0,
        "heldout_d4_n": 334,
        "heldout_d5_acc": 0.0,
        "heldout_d5_correct": 0,
        "heldout_d5_n": 333,
        "heldout_d6_acc": 0.0,
        "heldout_d6_correct": 0,
        "heldout_d6_n": 333,
        "heldout_n_mac": 0,
        "heldout_E_J": 0.0,
    }


# ---------------------------------------------------------------------------
# Invariants (pilot seed 24001 only; calibration seed 24101 is sealed)
# ---------------------------------------------------------------------------

def run_invariants(seed: int = INVARIANT_SEED) -> dict:
    if seed != INVARIANT_SEED:
        raise RuntimeError("pilot structural self-check is defined on seed 24001 only")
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
        min(ids) >= 5_010_101 and max(ids) <= 5_035_099,
        {"min": min(ids), "max": max(ids)},
    )
    record("rng_formula_seed24001_tag1", rng_id(24001, 1) == 2_610_000 + 24001 * 100 + 1, rng_id(24001, 1))
    record("stream_base", STREAM_BASE == 2_610_000, STREAM_BASE)
    record("pilot_seeds", PILOT_SEEDS == [24001, 24002, 24003, 24004, 24005], PILOT_SEEDS)

    refused = []
    for s in CAL_SEEDS[:1] + TEST_SEEDS[:1] + [24101, 24201]:
        try:
            assert_seed_allowed(s, 6)
            refused.append(False)
        except ForbiddenSeed:
            refused.append(True)
    for tag in (4, 8, 13, 15, 18, 19, 20, 21, 22, 23, 99):
        try:
            assert_seed_allowed(24001, tag)
            refused.append(False)
        except ForbiddenSeed:
            refused.append(True)
    record("forbidden_seeds_and_tags_refused", all(refused), {"n": len(refused)})

    masks = masks_for_seed(seed)
    for arm in PRIMARY_ARMS:
        record(f"{arm}_nnz", int(masks[arm].sum()) == N_NNZ_W, int(masks[arm].sum()))
        record(f"{arm}_uniform_k12", _uniform_degree(masks[arm]), None)
        record(f"{arm}_no_self_loops", _no_self_loops(masks[arm]), int(np.trace(masks[arm])))
    record("F_mod_nnz", int(masks["F_mod"].sum()) == N_NNZ_W, int(masks["F_mod"].sum()))
    record("L_sym_symmetric", np.array_equal(masks["L_sym"], masks["L_sym"].T), None)
    record("L_ring_symmetric", np.array_equal(masks["L_ring"], masks["L_ring"].T), None)
    record("F_dir_not_symmetric", not np.array_equal(masks["F_dir"], masks["F_dir"].T), None)
    fdir_dist = _stage_distance_counts(masks["F_dir"])
    lsym_dist = _stage_distance_counts(masks["L_sym"])
    record(
        "F_dir_stage_counts",
        fdir_dist == {"intra": 1024, "forward": 2048, "backward": 0, "other": 0},
        fdir_dist,
    )
    record(
        "L_sym_stage_counts",
        lsym_dist == {"intra": 1024, "forward": 1024, "backward": 1024, "other": 0},
        lsym_dist,
    )
    s_in, s_out = degrees(masks["S"])
    f_in, f_out = degrees(masks["F_dir"])
    record("S_in_degree_preserved", np.array_equal(f_in, s_in), None)
    record("S_out_degree_preserved", np.array_equal(f_out, s_out), None)
    record("S_mask_differs_from_F_dir", not np.array_equal(masks["S"], masks["F_dir"]), None)
    record("F_mod_organised_flow_mask", _fmod_has_organised_flow(masks["F_mod"]), None)

    params = {}
    counts = {}
    zero_fanin_units = {}
    for arm in ARMS:
        params[arm] = init_rnn_params(seed, arm, masks[arm])
        counts[arm] = count_params(arm, params[arm])
        off = params[arm]["W"][masks[arm] == 0]
        record(f"{arm}_offmask_zero", bool(np.all(off == 0.0)), None)
        in_deg, _ = degrees(masks[arm])
        z = [int(i) for i in np.flatnonzero(in_deg == 0)]
        zero_fanin_units[arm] = z
        for i in z:
            record(f"{arm}_zero_fanin_row_{i}_zero", bool(np.all(params[arm]["W"][i] == 0.0)), None)
    f_count = counts["F_dir"]
    for arm in ARMS:
        rel = (counts[arm] - f_count) / f_count
        record(f"params_{arm}_within_1pct", abs(rel) <= 0.01, {"count": counts[arm], "rel": rel})
        record(f"params_{arm}_equals_frozen", counts[arm] == FROZEN_PARAMS[arm], counts[arm])

    # Explicit synthetic zero-fan-in mask: init must not raise.
    synth = masks["F_mod"].copy()
    synth[0, :] = 0
    try:
        synth_params = init_rnn_params(seed, "F_mod", synth)
        record("zero_fanin_init_does_not_raise", True, None)
        record("zero_fanin_row_remains_zero", bool(np.all(synth_params["W"][0] == 0.0)), None)
    except Exception as exc:  # pragma: no cover - must not happen
        record("zero_fanin_init_does_not_raise", False, str(exc))

    for depth, frozen in FROZEN_MACS.items():
        n_mac = count_macs_rnn(depth)
        record(f"rnn_macs_depth_{depth}", n_mac == frozen, n_mac)
        for arm in ARMS:
            rel = (n_mac - frozen) / frozen
            record(f"ops_{arm}_depth_{depth}_within_5pct", abs(rel) <= 0.05, rel)

    world = draw_world(seed)
    record(
        "world_permutations",
        all(len(set(int(x) for x in world[r])) == N_ENT for r in range(N_REL)),
        None,
    )

    payload = generate_train_val(seed)
    train, val = payload["train"], payload["val"]
    record("train_n", train["n"] == N_TRAIN, train["n"])
    record("val_n", val["n"] == N_VAL, val["n"])
    record("train_depths", set(int(d) for d in train["depth"]) <= {1, 2, 3}, None)
    record("val_depth_3_only", set(int(d) for d in val["depth"]) == {3}, None)
    dcount = {d: int(np.sum(train["depth"] == d)) for d in (1, 2, 3)}
    record("train_depth_counts", dcount == {1: 128, 2: 512, 3: 1536}, dcount)
    record("held_seq_count", len(payload["held_seqs"]) == N_HOLD_SEQ, len(payload["held_seqs"]))
    record("no_train_val_overlap", len(set(train["keys"]) & set(val["keys"])) == 0, None)
    record("no_duplicate_train", len(set(train["keys"])) == N_TRAIN, None)
    record("no_duplicate_val", len(set(val["keys"])) == N_VAL, None)
    record("rnn_input_step_dim", train["u"].shape[-1] == RNN_INPUT_DIM, None)
    record("all_depth1_trained", int(np.sum(train["depth"] == 1)) == 128, None)
    record("all_depth2_trained", int(np.sum(train["depth"] == 2)) == 512, None)

    held_set = set(tuple(s) for s in payload["held_seqs"])
    val_seqs = set(tuple(int(r) for r in val["rels"][i]) for i in range(val["n"]))
    record("val_sequences_are_held", val_seqs == held_set, None)
    starts_per_seq_ok = True
    for seq in held_set:
        starts = [int(val["starts"][i]) for i in range(val["n"]) if tuple(int(r) for r in val["rels"][i]) == seq]
        if sorted(starts) != list(range(N_ENT)):
            starts_per_seq_ok = False
            break
    record("held_seq_all_starts", starts_per_seq_ok, None)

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

    pref_ok = True
    max_pref = 0
    for start, rels in [
        (int(train["starts"][i]), tuple(int(r) for r in train["rels"][i] if r >= 0))
        for i in range(train["n"])
    ]:
        correct = follow(world, start, rels)
        pref = preferential_entities(world, start, rels, correct)
        max_pref = max(max_pref, len(pref))
        if len(pref) > 5:
            pref_ok = False
            break
    record("preferential_at_most_5", pref_ok, {"max_pref": max_pref})

    torch = _require_torch()
    raw = params["F_dir"]
    fparams = {k: torch.from_numpy(raw[k]) for k in ("U", "W", "b", "Wr", "br")}
    u = torch.zeros(1, 3, RNN_INPUT_DIM)
    u[0, 0, 0] = 1.0
    u[0, 0, N_ENT + 0] = 1.0
    u[0, 1, N_ENT + 1] = 1.0
    u[0, 2, N_ENT + 2] = 1.0
    depths = torch.tensor([3], dtype=torch.int64)
    with torch.no_grad():
        logits_F = rnn_forward_padded(torch, fparams, u, depths)
        u1 = u[:, :1, :]
        d1 = torch.tensor([1], dtype=torch.int64)
        logits_F1 = rnn_forward_padded(torch, fparams, u1, d1)
    record("F_dir_forward_finite", bool(torch.isfinite(logits_F).all()), None)
    record("F_dir_depth1_finite", bool(torch.isfinite(logits_F1).all()), None)

    u_pad = torch.zeros(1, 3, RNN_INPUT_DIM)
    u_pad[:, :1, :] = u1
    with torch.no_grad():
        logits_pad = rnn_forward_padded(torch, fparams, u_pad, d1)
        logits_unpad = rnn_forward_padded(torch, fparams, u1, d1)
    record("padded_readout_matches_own_step", bool(torch.allclose(logits_pad, logits_unpad)), None)

    inter = torch.tensor([[1, 2, 3]], dtype=torch.int64)
    tparams_req = {k: torch.nn.Parameter(v.clone()) for k, v in fparams.items()}
    loss, logits_all, stacked = rnn_train_loss(torch, tparams_req, u, depths, inter)
    record("per_step_loss_finite", bool(torch.isfinite(loss)), float(loss.detach()))
    record("per_step_states_depth3", stacked.shape[0] == 3, list(stacked.shape))

    b_chance = delivered_bits_per_item(0.875)
    record("bits_zero_at_chance", b_chance == 0.0, b_chance)

    try:
        assert_seed_allowed(seed, 13)
        record("tag13_refused_before_budget", False, None)
    except ForbiddenSeed:
        record("tag13_refused_before_budget", True, None)

    # Pilot gate arithmetic on synthetic pooled numbers; no training.
    fake_pass = {arm: {"acc": 0.70 if arm == "F_dir" else 0.35} for arm in ARMS}
    fake_pass["F_mod"] = {"acc": 0.01}
    bars = bars_for_budget(fake_pass)
    record("pilot_step1_synthetic_pass", bars["all_bars_met"] is True, bars)
    fake_fail_each = {arm: {"acc": 0.70 if arm == "F_dir" else 0.20} for arm in ARMS}
    bars_fail = bars_for_budget(fake_fail_each)
    record("pilot_step1_synthetic_fail_each", bars_fail["all_bars_met"] is False, bars_fail)

    report["param_counts"] = counts
    report["ops"] = {str(k): count_macs_rnn(k) for k in FROZEN_MACS}
    report["rng_ids_checked"] = sorted(set(ids))
    report["held_seqs"] = [list(s) for s in payload["held_seqs"]]
    report["zero_fanin_units"] = zero_fanin_units
    report["pf_j30_source_commit"] = PF_J30_SOURCE_COMMIT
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
    "val_bits",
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


def _diag_worker(job: dict) -> dict:
    global ALLOW_TAG13
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    if job.get("include_heldout"):
        ALLOW_TAG13 = True
    return diagnostics_one(job["arm"], job["seed"], job["budget"], job["include_heldout"])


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
    """Step 1 only. Joint Step 1+Step 2 selection is applied after floor checks."""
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


def _jsonable(obj):
    if isinstance(obj, dict):
        return {str(k): _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, (np.floating,)):
        obj = float(obj)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, float) and not math.isfinite(obj):
        if math.isnan(obj):
            return "nan"
        return "inf" if obj > 0.0 else "-inf"
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    return obj


STATUS_QUALIFICATION = (
    "Exploratory: AI-only audits, no human auditor. "
    "Not a conformant pre-registered confirmatory study at this stage."
)

# Protocol-permitted pre-pilot checks are logged in README.md. Stage
# execution_deviations start empty and accumulate only actual deviations.
PRE_PILOT_DEVIATIONS: list[str] = []

HELDOUT_CSV_FIELDS = [
    "arm",
    "seed",
    "budget",
    "heldout_acc",
    "heldout_correct",
    "heldout_n",
    "heldout_bits",
    "heldout_d4_acc",
    "heldout_d4_correct",
    "heldout_d4_n",
    "heldout_d5_acc",
    "heldout_d5_correct",
    "heldout_d5_n",
    "heldout_d6_acc",
    "heldout_d6_correct",
    "heldout_d6_n",
    "heldout_n_mac",
    "heldout_E_J",
    "nonfinite",
    "heldout_rng_id",
    "n_params",
]


def _run_train_jobs(jobs: list[dict], workers: int) -> float:
    print(f"pilot jobs remaining: {len(jobs)}", flush=True)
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
                f"d1={result.get('trainfit_d1_acc')} ok={result.get('ok')} "
                f"{result.get('seconds', 0):.1f}s",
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
                    f"d1={result.get('trainfit_d1_acc')} ok={result.get('ok')} "
                    f"{result.get('seconds', 0):.1f}s elapsed={time.time()-t0:.0f}s",
                    flush=True,
                )
    return time.time() - t0


def _jobs_for_budget(budget: int, done: set[tuple]) -> list[dict]:
    jobs = []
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
    return jobs


def _evaluate_heldout_budget(budget: int, workers: int) -> list[dict]:
    """Evaluate tag-13 held-out queries at one budget that passed Step 1."""
    global ALLOW_TAG13
    ALLOW_TAG13 = True
    for seed in PILOT_SEEDS:
        ensure_heldout_cache(seed)
    jobs_h = [
        {"arm": arm, "seed": seed, "budget": int(budget)}
        for arm in ARMS
        for seed in PILOT_SEEDS
    ]
    heldout_rows = []
    if workers <= 1:
        for job in jobs_h:
            heldout_rows.append(_heldout_worker(job))
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(_heldout_worker, job): job for job in jobs_h}
            for fut in as_completed(futs):
                heldout_rows.append(fut.result())
    return heldout_rows


def _floor_from_heldout(heldout_rows: list[dict], budget: int) -> dict:
    rows_b = [r for r in heldout_rows if int(r["budget"]) == int(budget)]
    per_arm = {}
    for arm in ARMS:
        sel = [r for r in rows_b if r["arm"] == arm]
        correct = sum(int(r["heldout_correct"]) for r in sel)
        n = sum(int(r["heldout_n"]) for r in sel)
        per_arm[arm] = {"correct": correct, "n": n, "acc": correct / n}
    # Pass/fail on the 0.20 floor only; never compares arms.
    floor_fail = all(per_arm[arm]["acc"] < FLOOR for arm in PRIMARY_ARMS)
    return {
        "ran": True,
        "budget": int(budget),
        "n_queries": 5 * N_PILOT_HELDOUT,
        "per_arm": per_arm,
        "outcome": "FAIL" if floor_fail else "PASS",
        "rule": (
            "FAIL iff every one of F_dir, L_sym, L_ring and S is < 0.20 "
            "pooled over pilot seeds and depths 4-6"
        ),
    }


def _write_heldout_csv(heldout_rows: list[dict]) -> None:
    hpath = os.path.join(RES, "pilot_heldout_floor.csv")
    with open(hpath, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HELDOUT_CSV_FIELDS)
        w.writeheader()
        for r in sorted(heldout_rows, key=lambda x: (int(x["budget"]), x["arm"], int(x["seed"]))):
            w.writerow({k: r.get(k, "") for k in HELDOUT_CSV_FIELDS})


def write_pilot_cache_manifest() -> dict:
    """SHA-256 manifest of pilot checkpoints and score CSVs (protocol §9)."""
    files = []
    for name in (
        "pilot_scores.csv",
        "pilot_heldout_floor.csv",
        "pilot_diagnostics.json",
        "seed24001_invariants.json",
    ):
        path = os.path.join(RES, name)
        if os.path.exists(path):
            files.append({"path": f"results/{name}", "sha256": sha256_file(path)})
    if os.path.isdir(CKPT):
        for fn in sorted(os.listdir(CKPT)):
            if fn.endswith(".pt"):
                path = os.path.join(CKPT, fn)
                files.append({"path": path, "sha256": sha256_file(path)})
    manifest = {
        "stage": "pilot",
        "files": files,
        "status_qualification": STATUS_QUALIFICATION,
    }
    with open(os.path.join(RES, "pilot_cache_manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    return manifest


def run_pilot(workers: int = 4) -> dict:
    """Sequential joint Step 1 + Step 2 pilot. Never compares arms.

    Train 25,000 first. Train 50,000 from scratch (same init, same tag-6
    data-order prefix) only if 25,000 fails Step 1 or Step 2. Tag 13 is
    instantiated only after at least one listed budget passes Step 1, and
    never for a budget that failed Step 1.
    """
    assert_protocol_unchanged()
    os.makedirs(RES, exist_ok=True)
    t_stage0 = time.time()
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    inv = run_invariants(INVARIANT_SEED)
    inv_path = os.path.join(RES, "seed24001_invariants.json")
    with open(inv_path, "w") as f:
        json.dump(_jsonable(inv), f, indent=2)
    if not inv["pass"]:
        raise RuntimeError(f"seed-24001 invariants failed: {inv_path}")

    for seed in PILOT_SEEDS:
        print(f"preparing pilot train/val data seed={seed} (no tag 13)", flush=True)
        ensure_seed_cache(seed, max_steps=max(PILOT_BUDGETS))

    t0 = time.time()
    trained = []
    step1_by_budget = {}
    floors_by_budget = {}
    heldout_rows: list[dict] = []
    tag13_generated = False
    selected = None
    budgets_step2 = []

    budget_a, budget_b = PILOT_BUDGETS
    done = load_done_keys()
    jobs = _jobs_for_budget(budget_a, done)
    print(f"training budget {budget_a} from scratch", flush=True)
    _run_train_jobs(jobs, workers)
    trained.append(int(budget_a))

    rows = load_score_rows()
    selection = select_budget(rows)
    step1_a = selection["per_budget"][str(budget_a)]["bars"]["all_bars_met"]
    step1_by_budget[str(budget_a)] = bool(step1_a)

    need_budget_b = True
    if step1_a:
        print(
            f"budget {budget_a} passed Step 1; generating tag-13 held-out floor check",
            flush=True,
        )
        t1 = time.time()
        held_a = _evaluate_heldout_budget(budget_a, workers)
        floor_seconds_a = time.time() - t1
        tag13_generated = True
        heldout_rows.extend(held_a)
        floors_by_budget[str(budget_a)] = _floor_from_heldout(heldout_rows, budget_a)
        budgets_step2.append(int(budget_a))
        if floors_by_budget[str(budget_a)]["outcome"] == "PASS":
            selected = int(budget_a)
            need_budget_b = False
            print(f"budget {budget_a} passed Step 1 and Step 2; 50,000 not trained", flush=True)
        else:
            print(f"budget {budget_a} failed Step 2; retraining {budget_b} from scratch", flush=True)
    else:
        floor_seconds_a = 0.0
        print(
            f"budget {budget_a} failed Step 1; tag 13 not generated; "
            f"retraining {budget_b} from scratch",
            flush=True,
        )

    floor_seconds_b = 0.0
    if need_budget_b:
        done = load_done_keys()
        jobs_b = _jobs_for_budget(budget_b, done)
        print(
            f"training budget {budget_b} from scratch "
            "(same init and same tag-6 data-order prefix)",
            flush=True,
        )
        _run_train_jobs(jobs_b, workers)
        trained.append(int(budget_b))
        rows = load_score_rows()
        selection = select_budget(rows)
        step1_b = selection["per_budget"][str(budget_b)]["bars"]["all_bars_met"]
        step1_by_budget[str(budget_b)] = bool(step1_b)
        if step1_b:
            print(
                f"budget {budget_b} passed Step 1; evaluating tag-13 held-out floor check",
                flush=True,
            )
            t1b = time.time()
            held_b = _evaluate_heldout_budget(budget_b, workers)
            floor_seconds_b = time.time() - t1b
            tag13_generated = True
            heldout_rows.extend(held_b)
            floors_by_budget[str(budget_b)] = _floor_from_heldout(heldout_rows, budget_b)
            budgets_step2.append(int(budget_b))
            if floors_by_budget[str(budget_b)]["outcome"] == "PASS":
                selected = int(budget_b)
        else:
            print(
                f"budget {budget_b} failed Step 1; tag 13 not instantiated for this budget",
                flush=True,
            )

    train_seconds = time.time() - t0
    floor_seconds = floor_seconds_a + floor_seconds_b
    print(f"pilot training/gating finished in {train_seconds:.1f}s", flush=True)

    if heldout_rows:
        _write_heldout_csv(heldout_rows)

    rows = load_score_rows()
    selection = select_budget(rows)
    selection["selected_budget"] = selected
    selection["step1_by_budget"] = step1_by_budget
    selection["floors_by_budget"] = floors_by_budget
    selection["budgets_trained"] = trained
    selection["budgets_evaluated_step2"] = budgets_step2

    floor = {
        "ran": bool(tag13_generated),
        "reason": (
            None
            if tag13_generated
            else "no budget met the Step 1 bars; held-out pilot queries were not generated"
        ),
        "outcome": (
            "PASS"
            if selected is not None
            else ("FAIL" if tag13_generated else None)
        ),
        "per_budget": floors_by_budget,
        "selected_budget": selected,
        "rule": (
            "FAIL iff every one of F_dir, L_sym, L_ring and S is < 0.20 "
            "pooled over pilot seeds and depths 4-6"
        ),
    }

    print("computing firewalled diagnostics D1-D6", flush=True)
    t2 = time.time()
    diag_rows = []
    diag_jobs = []
    step2_set = set(budgets_step2)
    for budget in trained:
        include_h = int(budget) in step2_set
        for arm in ARMS:
            for seed in PILOT_SEEDS:
                diag_jobs.append(
                    {
                        "arm": arm,
                        "seed": seed,
                        "budget": int(budget),
                        "include_heldout": include_h,
                    }
                )
    if workers <= 1:
        for job in diag_jobs:
            diag_rows.append(_diag_worker(job))
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(_diag_worker, job): job for job in diag_jobs}
            for fut in as_completed(futs):
                diag_rows.append(fut.result())
    d5d6 = []
    for seed in PILOT_SEEDS:
        d5d6.append(compute_d5_d6_for_seed(seed, include_heldout=tag13_generated))
    diag_seconds = time.time() - t2
    print(f"diagnostics finished in {diag_seconds:.1f}s", flush=True)
    with open(os.path.join(RES, "pilot_diagnostics.json"), "w") as f:
        json.dump(
            _jsonable({"per_run": diag_rows, "d5_d6_per_seed": d5d6}),
            f,
            indent=2,
        )

    if selected is not None:
        overall = "PASS"
        stop_reason = None
    elif not any(step1_by_budget.values()):
        overall = "FAIL"
        stop_reason = "no listed budget met the Step 1 bars; redesign required"
    else:
        overall = "FAIL"
        stop_reason = (
            "no listed budget passed both Step 1 and Step 2; redesign required"
        )

    nonfinite = [
        {"arm": r["arm"], "seed": int(r["seed"]), "budget": int(r["budget"]), "reason": r["reason"]}
        for r in rows
        if str(r["diverged"]).lower() in ("true", "1")
    ]
    ended = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    stage_seconds = time.time() - t_stage0
    write_pilot_cache_manifest()
    summary = {
        "stage": "learnability_pilot",
        "protocol_commit": PROTOCOL_COMMIT,
        "protocol_blob": PROTOCOL_BLOB,
        "protocol_sha256": PROTOCOL_SHA256,
        "pilot_seeds": PILOT_SEEDS,
        "calibration_seeds_touched": False,
        "test_seeds_touched": False,
        "tag20_touched": False,
        "tag13_generated": bool(tag13_generated),
        "lr": PILOT_LR,
        "wd": PILOT_WD,
        "budgets": list(PILOT_BUDGETS),
        "budgets_trained": trained,
        "budgets_evaluated_step2": budgets_step2,
        "selection": selection,
        "selected_budget": selected,
        "floor_check": floor,
        "pilot_outcome": overall,
        "stop_reason": stop_reason,
        "nonfinite_runs": nonfinite,
        "wall_clock_training_s": train_seconds,
        "wall_clock_floor_check_s": floor_seconds,
        "wall_clock_diagnostics_s": diag_seconds,
        "wall_clock_stage_s": stage_seconds,
        "n_train_runs": len(rows),
        "execution_deviations": list(PRE_PILOT_DEVIATIONS),
        "status_qualification": STATUS_QUALIFICATION,
    }
    with open(os.path.join(RES, "pilot.json"), "w") as f:
        json.dump(_jsonable(summary), f, indent=2)
    with open(os.path.join(RES, "pilot_summary.json"), "w") as f:
        json.dump(_jsonable(summary), f, indent=2)

    run_info = {
        "protocol_commit": PROTOCOL_COMMIT,
        "protocol_blob": PROTOCOL_BLOB,
        "protocol_sha256": PROTOCOL_SHA256,
        "pf_j30_source_commit": PF_J30_SOURCE_COMMIT,
        "pf_j31_source_commit": PF_J31_SOURCE_COMMIT,
        "stage": "learnability_pilot",
        "pilot_outcome": overall,
        "selected_budget": selected,
        "stop_reason": stop_reason,
        "floor_check_ran": bool(tag13_generated),
        "floor_check_outcome": floor.get("outcome"),
        "tag13_generated": bool(tag13_generated),
        "tag20_touched": False,
        "calibration_seeds_touched": False,
        "test_seeds_touched": False,
        "pilot_seeds": PILOT_SEEDS,
        "calibration_seeds_status": "reserved/unused",
        "test_seeds_status": "reserved/unused",
        "lr": PILOT_LR,
        "wd": PILOT_WD,
        "budgets": list(PILOT_BUDGETS),
        "budgets_trained": trained,
        "budgets_evaluated_step2": budgets_step2,
        "n_train_runs": len(rows),
        "n_nonfinite_runs": len(nonfinite),
        "execution_deviations": list(PRE_PILOT_DEVIATIONS),
        "started_utc": started,
        "ended_utc": ended,
        "wall_clock_training_s": train_seconds,
        "wall_clock_floor_check_s": floor_seconds,
        "wall_clock_diagnostics_s": diag_seconds,
        "wall_clock_stage_s": stage_seconds,
        "workers": int(workers),
        "STREAM_BASE": STREAM_BASE,
        "status_qualification": STATUS_QUALIFICATION,
        "library_versions": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "torch": _require_torch().__version__,
        },
        "code_sha256": {
            "src/pf_j32.py": sha256_file(os.path.join(BASE, "src", "pf_j32.py")),
            "src/analyze.py": sha256_file(os.path.join(BASE, "src", "analyze.py")),
            "PROTOCOL.md": sha256_file(os.path.join(BASE, "PROTOCOL.md")),
        },
    }
    with open(os.path.join(RES, "pilot_run_info.json"), "w") as f:
        json.dump(_jsonable(run_info), f, indent=2)
    return summary


def run_static_mask_checks(seeds: list[int] | None = None) -> dict:
    """Build masks for seed 24001 only. No worlds, no queries, no training, no tag 13."""
    assert_protocol_unchanged()
    seeds = [STATIC_MASK_SEED] if seeds is None else list(seeds)
    if seeds != [STATIC_MASK_SEED]:
        raise ForbiddenSeed(
            "static-masks is restricted to pilot seed 24001 only; "
            f"refusing seeds {seeds}"
        )
    report = {
        "seeds": seeds,
        "checks": {},
        "pass": True,
        "tag13_generated": False,
        "worlds_generated": False,
        "queries_generated": False,
        "training_ran": False,
    }

    def record(name, ok, detail=None):
        report["checks"][name] = {"ok": bool(ok), "detail": detail}
        if not ok:
            report["pass"] = False

    record("rng_formula", rng_id(24001, 1) == 2610000 + 24001 * 100 + 1, rng_id(24001, 1))
    record("pilot_seed_list", PILOT_SEEDS == [24001, 24002, 24003, 24004, 24005], PILOT_SEEDS)
    record("cal_seeds_declared", CAL_SEEDS == list(range(24101, 24111)), CAL_SEEDS)
    record("test_seeds_declared", TEST_SEEDS == list(range(24201, 24251)), TEST_SEEDS)
    record("params_formula", 9216 + 3072 + 256 + 8192 + 32 == 20768, 20768)
    record("stream_base", STREAM_BASE == 2_610_000, STREAM_BASE)
    record("static_mask_seed_24001_only", seeds == [24001], seeds)

    f_dir = build_F_dir_mask()
    l_sym = build_L_sym_mask()
    l_ring = build_L_ring_mask()
    for name, mask in (("F_dir", f_dir), ("L_sym", l_sym), ("L_ring", l_ring)):
        record(f"{name}_nnz", int(mask.sum()) == N_NNZ_W, int(mask.sum()))
        record(f"{name}_k_in_out_12", _uniform_degree(mask), None)
        record(f"{name}_no_self_loops", _no_self_loops(mask), None)
    record("L_sym_symmetric", np.array_equal(l_sym, l_sym.T), None)
    record("L_ring_symmetric", np.array_equal(l_ring, l_ring.T), None)
    record("F_dir_not_symmetric", not np.array_equal(f_dir, f_dir.T), None)
    record(
        "F_dir_counts",
        _stage_distance_counts(f_dir) == {"intra": 1024, "forward": 2048, "backward": 0, "other": 0},
        _stage_distance_counts(f_dir),
    )
    record(
        "L_sym_counts",
        _stage_distance_counts(l_sym) == {"intra": 1024, "forward": 1024, "backward": 1024, "other": 0},
        _stage_distance_counts(l_sym),
    )

    per_seed = {}
    seed = STATIC_MASK_SEED
    masks = masks_for_seed(seed)
    row = {}
    for arm in PRIMARY_ARMS:
        row[f"{arm}_nnz"] = int(masks[arm].sum())
        row[f"{arm}_k12"] = _uniform_degree(masks[arm])
        row[f"{arm}_no_self"] = _no_self_loops(masks[arm])
        record(f"seed{seed}_{arm}_nnz", row[f"{arm}_nnz"] == N_NNZ_W, row[f"{arm}_nnz"])
        record(f"seed{seed}_{arm}_k12", row[f"{arm}_k12"], None)
        record(f"seed{seed}_{arm}_no_self", row[f"{arm}_no_self"], None)
    record(f"seed{seed}_F_mod_nnz", int(masks["F_mod"].sum()) == N_NNZ_W, int(masks["F_mod"].sum()))
    record(
        f"seed{seed}_S_from_F_dir_degrees",
        np.array_equal(degrees(masks["S"])[0], degrees(f_dir)[0])
        and np.array_equal(degrees(masks["S"])[1], degrees(f_dir)[1]),
        None,
    )
    record(f"seed{seed}_F_mod_organised_flow", _fmod_has_organised_flow(masks["F_mod"]), None)
    for arm in ARMS:
        n_params = 9216 + int(masks[arm].sum()) + 256 + 8192 + 32
        record(f"seed{seed}_{arm}_params", n_params == 20768, n_params)
    # Zero-fan-in init path: synthetic mask, must not raise. Uses tag 5.
    synth = masks["F_mod"].copy()
    synth[0, :] = 0
    try:
        p = init_rnn_params(seed, "F_mod", synth)
        record(f"seed{seed}_zero_fanin_no_raise", True, None)
        record(f"seed{seed}_zero_fanin_row_zero", bool(np.all(p["W"][0] == 0.0)), None)
    except Exception as exc:
        record(f"seed{seed}_zero_fanin_no_raise", False, str(exc))
    per_seed[str(seed)] = row
    report["per_seed"] = per_seed

    refused = []
    for s in (24101, 24110, 24201, 24250):
        try:
            # Instantiation is refused before any RNG stream is created.
            assert_seed_allowed(s, 6)
            refused.append(False)
        except ForbiddenSeed:
            refused.append(True)
    # 24002-24005 are declared pilot seeds, so assert_seed_allowed allows them
    # during the later authorised pilot. Pre-pilot static-masks still refuses
    # to instantiate them: run_static_mask_checks accepts only seed 24001.
    refused_pre_pilot_other_pilot_seeds = True
    try:
        run_static_mask_checks([24002])
        refused_pre_pilot_other_pilot_seeds = False
    except ForbiddenSeed:
        refused_pre_pilot_other_pilot_seeds = True
    for tag in (4, 8, 13, 15, 18, 19, 20, 21, 22, 23, 99):
        try:
            assert_seed_allowed(24001, tag)
            refused.append(False)
        except ForbiddenSeed:
            refused.append(True)
    record("firewall_refuses_cal_test_and_reserved_tags", all(refused), None)
    record("static_masks_refuses_other_pilot_seeds", refused_pre_pilot_other_pilot_seeds, None)

    fake_pass = {arm: {"acc": 0.70 if arm == "L_ring" else 0.35} for arm in ARMS}
    fake_pass["F_mod"] = {"acc": 0.0}
    record("step1_gate_logic_pass", bars_for_budget(fake_pass)["all_bars_met"] is True, bars_for_budget(fake_pass))
    fake_fail = {arm: {"acc": 0.70 if arm == "L_ring" else 0.34} for arm in ARMS}
    fake_fail["F_mod"] = {"acc": 0.99}
    record("step1_gate_logic_fail_each", bars_for_budget(fake_fail)["all_bars_met"] is False, bars_for_budget(fake_fail))
    # Step 2 fails iff all four primary arms < 0.20; F_mod does not gate.
    fake_floor = {"F_dir": 0.19, "L_sym": 0.19, "L_ring": 0.19, "S": 0.19, "F_mod": 0.99}
    record(
        "step2_fail_iff_all_primary_below_0_20",
        all(fake_floor[arm] < FLOOR for arm in PRIMARY_ARMS) is True,
        fake_floor,
    )
    fake_floor_pass = {"F_dir": 0.19, "L_sym": 0.20, "L_ring": 0.19, "S": 0.19, "F_mod": 0.0}
    record(
        "step2_pass_if_any_primary_at_least_0_20",
        all(fake_floor_pass[arm] < FLOOR for arm in PRIMARY_ARMS) is False,
        fake_floor_pass,
    )
    return report



def enable_calibration_stage() -> None:
    global CALIBRATION_STAGE_ENABLED
    CALIBRATION_STAGE_ENABLED = True
    os.environ["PF_J32_CALIBRATE"] = "1"


def frozen_pilot_budget() -> int:
    path = os.path.join(RES, "pilot_summary.json")
    if not os.path.exists(path):
        raise RuntimeError("pilot_summary.json missing; calibration requires a passed pilot")
    with open(path) as f:
        summary = json.load(f)
    budget = int(summary.get("selected_budget"))
    if budget != 25_000:
        raise RuntimeError(f"pilot-selected budget {budget} != 25000")
    if summary.get("pilot_outcome") != "PASS":
        raise RuntimeError("calibration refused: pilot outcome is not PASS")
    return budget


def grid_configs() -> list[tuple[float, float]]:
    return [(float(lr), float(wd)) for lr in LR_GRID for wd in WD_GRID]


def hp_key(lr: float, wd: float) -> tuple[str, str]:
    return (f"{float(lr):.8g}", f"{float(wd):.8g}")


def cal_ckpt_path(arm: str, seed: int, lr: float, wd: float) -> str:
    os.makedirs(CKPT, exist_ok=True)
    lr_tag = f"{float(lr):.8g}"
    wd_tag = f"{float(wd):.8g}"
    return os.path.join(CKPT, f"cal_{arm}_seed{seed}_lr{lr_tag}_wd{wd_tag}.pt")


def cal_scores_csv_path() -> str:
    os.makedirs(RES, exist_ok=True)
    return os.path.join(RES, "calibration_scores.csv")


CAL_SCORE_FIELDS = SCORE_FIELDS + ["trial_index"]


def load_cal_score_rows() -> list[dict]:
    path = cal_scores_csv_path()
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def load_cal_done_keys() -> set[tuple]:
    done = set()
    for row in load_cal_score_rows():
        done.add((row["arm"], int(row["seed"]), hp_key(row["lr"], row["wd"])))
    return done


def append_cal_score(row: dict) -> None:
    path = cal_scores_csv_path()
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAL_SCORE_FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in CAL_SCORE_FIELDS})
        f.flush()
        os.fsync(f.fileno())


def score_from_checkpoint(arm: str, seed: int, budget: int, lr: float, wd: float, ckpt_file: str) -> dict:
    """Resume path: evaluate a completed checkpoint without retraining."""
    torch = _require_torch()
    ensure_seed_cache(seed, max_steps=budget)
    blob = load_train_val_cache(seed)
    raw, _masks = init_arm_params(seed, arm)
    result = {
        "ok": True,
        "diverged": False,
        "reason": None,
        "diverge_step": None,
        "last_loss": None,
        "seconds": 0.0,
        "n_params": count_params(arm, raw),
        "init_rng_id": rng_id(seed, INIT_TAG[arm]),
        "train_rng_id": rng_id(seed, 6),
        "val_rng_id": rng_id(seed, val_candidate_tag(seed)),
        "world_rng_id": rng_id(seed, 12),
        "heldback_rng_id": rng_id(seed, 14),
        "mask_rng_id": rng_id(seed, 2) if arm == "F_mod" else (rng_id(seed, 3) if arm == "S" else None),
        "budget": int(budget),
        "lr": float(lr),
        "wd": float(wd),
        "arm": arm,
        "seed": int(seed),
        "ckpt": ckpt_file,
        "resumed_from_checkpoint": True,
    }
    params, mask_t, _raw = load_ckpt_params(torch, arm, seed, budget, ckpt_file=ckpt_file)
    val_metrics = evaluate_split(torch, params, mask_t, blob, "val")
    train_metrics = evaluate_split(torch, params, mask_t, blob, "train")
    if val_metrics["nonfinite"] or train_metrics["nonfinite"]:
        result["ok"] = False
        result["diverged"] = True
        result["reason"] = "nonfinite_eval_logits"
        result.update(_zero_eval_block())
        return result
    result.update(_flatten_eval("val", val_metrics))
    result.update(_flatten_eval("trainfit", train_metrics))
    return result


def _cal_train_worker(job: dict) -> dict:
    enable_calibration_stage()
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    ckpt = job["ckpt"]
    if os.path.exists(ckpt) and job.get("resume_eval_only"):
        result = score_from_checkpoint(
            job["arm"], job["seed"], job["budget"], job["lr"], job["wd"], ckpt
        )
    else:
        result = train_one(
            job["arm"], job["seed"], job["budget"], job["lr"], job["wd"], ckpt_file=ckpt
        )
    result["trial_index"] = job["trial_index"]
    return result


def _cal_diag_worker(job: dict) -> dict:
    enable_calibration_stage()
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    out = diagnostics_one(
        job["arm"],
        job["seed"],
        job["budget"],
        include_heldout=False,
        ckpt_file=job["ckpt"],
    )
    out["lr"] = job["lr"]
    out["wd"] = job["wd"]
    return out


def run_calibration_invariants(seed: int = CAL_INVARIANT_SEED) -> dict:
    if seed != CAL_INVARIANT_SEED:
        raise RuntimeError("calibration structural invariants are defined on seed 24101 only")
    if not calibration_stage_active():
        raise ForbiddenStage("calibration invariants require the calibrate stage")
    assert_protocol_unchanged()
    report = {
        "seed": seed,
        "checks": {},
        "pass": True,
        "tag13_generated": False,
        "tag20_generated": False,
        "heldout_depth_4_6_generated": False,
    }

    def record(name, ok, detail=None):
        report["checks"][name] = {"ok": bool(ok), "detail": detail}
        if not ok:
            report["pass"] = False

    ids = []
    for s in CAL_SEEDS:
        for tag in sorted(PILOT_TAGS_ALWAYS):
            ids.append(rng_id(s, tag))
    record("rng_ids_unique", len(ids) == len(set(ids)), {"n": len(ids)})
    record(
        "rng_envelope_calibration",
        min(ids) >= 5_010_101 and max(ids) <= 5_035_099,
        {"min": min(ids), "max": max(ids)},
    )
    record("rng_formula_seed24101_tag1", rng_id(24101, 1) == 2_610_000 + 24101 * 100 + 1, rng_id(24101, 1))
    record("cal_seeds", CAL_SEEDS == list(range(24101, 24111)), CAL_SEEDS)
    record("pilot_budget_25000", frozen_pilot_budget() == 25_000, frozen_pilot_budget())
    record("grid_18", TRIALS_PER_ARM == 18 and len(grid_configs()) == 18, TRIALS_PER_ARM)

    refused = []
    for s in TEST_SEEDS[:1] + [24201, 24250]:
        try:
            assert_seed_allowed(s, 6)
            refused.append(False)
        except ForbiddenSeed:
            refused.append(True)
    for tag in (4, 8, 13, 15, 18, 19, 20, 21, 22, 23, 99):
        try:
            assert_seed_allowed(seed, tag)
            refused.append(False)
        except ForbiddenSeed:
            refused.append(True)
    record("test_seeds_and_forbidden_tags_refused", all(refused), {"n": len(refused)})

    masks = masks_for_seed(seed)
    for arm in PRIMARY_ARMS:
        record(f"{arm}_nnz", int(masks[arm].sum()) == N_NNZ_W, int(masks[arm].sum()))
        record(f"{arm}_uniform_k12", _uniform_degree(masks[arm]), None)
        record(f"{arm}_no_self_loops", _no_self_loops(masks[arm]), int(np.trace(masks[arm])))
    record("F_mod_nnz", int(masks["F_mod"].sum()) == N_NNZ_W, int(masks["F_mod"].sum()))
    record("L_sym_symmetric", np.array_equal(masks["L_sym"], masks["L_sym"].T), None)
    record("L_ring_symmetric", np.array_equal(masks["L_ring"], masks["L_ring"].T), None)
    record("F_mod_organised_flow_mask", _fmod_has_organised_flow(masks["F_mod"]), None)
    s_in, s_out = degrees(masks["S"])
    f_in, f_out = degrees(masks["F_dir"])
    record("S_in_degree_preserved", np.array_equal(f_in, s_in), None)
    record("S_out_degree_preserved", np.array_equal(f_out, s_out), None)

    params = {}
    counts = {}
    for arm in ARMS:
        params[arm] = init_rnn_params(seed, arm, masks[arm])
        counts[arm] = count_params(arm, params[arm])
        off = params[arm]["W"][masks[arm] == 0]
        record(f"{arm}_offmask_zero", bool(np.all(off == 0.0)), None)
        in_deg, _ = degrees(masks[arm])
        for i in np.flatnonzero(in_deg == 0):
            record(f"{arm}_zero_fanin_row_{int(i)}_zero", bool(np.all(params[arm]["W"][int(i)] == 0.0)), None)
    f_count = counts["F_dir"]
    for arm in ARMS:
        rel = (counts[arm] - f_count) / f_count
        record(f"params_{arm}_within_1pct", abs(rel) <= 0.01, {"count": counts[arm], "rel": rel})
        record(f"params_{arm}_equals_frozen", counts[arm] == FROZEN_PARAMS[arm], counts[arm])

    synth = masks["F_mod"].copy()
    synth[0, :] = 0
    try:
        synth_params = init_rnn_params(seed, "F_mod", synth)
        record("zero_fanin_init_does_not_raise", True, None)
        record("zero_fanin_row_remains_zero", bool(np.all(synth_params["W"][0] == 0.0)), None)
    except Exception as exc:
        record("zero_fanin_init_does_not_raise", False, str(exc))

    for depth, frozen in FROZEN_MACS.items():
        n_mac = count_macs_rnn(depth)
        record(f"rnn_macs_depth_{depth}", n_mac == frozen, n_mac)

    world = draw_world(seed)
    record(
        "world_permutations",
        all(len(set(int(x) for x in world[r])) == N_ENT for r in range(N_REL)),
        None,
    )
    payload = generate_train_val(seed)
    train, val = payload["train"], payload["val"]
    record("train_n", train["n"] == N_TRAIN, train["n"])
    record("val_n", val["n"] == N_VAL, val["n"])
    record("train_depths", set(int(d) for d in train["depth"]) <= {1, 2, 3}, None)
    record("val_depth_3_only", set(int(d) for d in val["depth"]) == {3}, None)
    record("no_train_val_overlap", len(set(train["keys"]) & set(val["keys"])) == 0, None)
    record("no_duplicate_train", len(set(train["keys"])) == N_TRAIN, None)
    record("no_duplicate_val", len(set(val["keys"])) == N_VAL, None)
    record("val_candidates_use_tag7", val_candidate_tag(seed) == 7, val_candidate_tag(seed))

    report["param_counts"] = counts
    report["ops"] = {str(k): count_macs_rnn(k) for k in FROZEN_MACS}
    report["rng_ids_checked"] = sorted(set(ids))
    report["held_seqs"] = [list(s) for s in payload["held_seqs"]]
    return report


def sample_sd(xs) -> float:
    arr = np.asarray(xs, dtype=np.float64)
    if arr.size < 2:
        return float("nan")
    return float(arr.std(ddof=1))


def _is_edge(lr: float, wd: float) -> bool:
    return float(lr) in EDGE_LR or float(wd) in EDGE_WD


def _is_interior(lr: float, wd: float) -> bool:
    return (not _is_edge(lr, wd))


def select_calibration_hyperparameters(rows: list[dict]) -> dict:
    configs = grid_configs()
    selected = {}
    for arm in ARMS:
        scored = []
        for t_i, (lr, wd) in enumerate(configs):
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
                    "interior": _is_interior(lr, wd),
                }
            )
        scored_sorted = sorted(scored, key=lambda d: (-d["mean_val_acc"], d["lr"], d["wd"]))
        best = scored_sorted[0]
        interior = [d for d in scored_sorted if d["interior"]]
        runner = interior[0] if interior else None
        edge_flag = bool(best["edge"])
        selected[arm] = {
            "lr_star": best["lr"],
            "wd_star": best["wd"],
            "mean_val_acc": best["mean_val_acc"],
            "sd_val_acc": best["sd_val_acc"],
            "per_seed_val_acc": best["per_seed_val_acc"],
            "lr_edge": best["lr"] in EDGE_LR,
            "wd_edge": best["wd"] in EDGE_WD,
            "edge_selection": edge_flag,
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


def _selected_rows(rows: list[dict], selected: dict) -> dict:
    out = {}
    for arm in ARMS:
        lr = selected[arm]["lr_star"]
        wd = selected[arm]["wd_star"]
        arm_rows = []
        for seed in CAL_SEEDS:
            match = [
                r for r in rows
                if r["arm"] == arm
                and int(r["seed"]) == seed
                and hp_key(r["lr"], r["wd"]) == hp_key(lr, wd)
            ]
            if len(match) != 1:
                raise RuntimeError(f"selected row missing for {arm} seed={seed}")
            arm_rows.append(match[0])
        out[arm] = arm_rows
    return out


def pool_calibration_diagnostics(diag_rows: list[dict], selected_rows: dict, d5d6: list[dict]) -> dict:
    out = {"D1": {}, "D2": {}, "D3": {}, "D4": {}, "classification": {}}
    for arm in ARMS:
        rows = selected_rows[arm]
        train_d = {}
        for d, n_key, c_key in (
            (1, "trainfit_d1_n", "trainfit_d1_correct"),
            (2, "trainfit_d2_n", "trainfit_d2_correct"),
            (3, "trainfit_d3_n", "trainfit_d3_correct"),
        ):
            c = sum(int(r[c_key]) for r in rows)
            n = sum(int(r[n_key]) for r in rows)
            train_d[str(d)] = {"correct": c, "n": n, "acc": c / n}
        val_c = sum(int(r["val_correct"]) for r in rows)
        val_n = sum(int(r["val_n"]) for r in rows)
        val = {"correct": val_c, "n": val_n, "acc": val_c / val_n}
        out["D1"][arm] = {
            "train_d1": train_d["1"],
            "train_d2": train_d["2"],
            "train_d3": train_d["3"],
            "val_d3_sys": val,
            "G_d3": train_d["3"]["acc"] - val["acc"],
        }
        runs = [r for r in diag_rows if r["arm"] == arm and not r.get("diverged")]
        if runs:
            def _pool_probe(key, _runs=runs):
                correct = 0
                n = 0
                per_step = {}
                for r in _runs:
                    node = r["D2"][key]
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
            }
            match_c = n = n_err = agree = 0
            for r in runs:
                node = r["D3"]["val_d3_sys"]
                match_c += int(node["SC_match_correct"])
                n += int(node["n"])
                n_err += int(node["n_err"])
                agree += int(node["SC_err_agree_correct"])
            out["D3"][arm] = {
                "val_d3_sys": {
                    "SC_match": match_c / n,
                    "SC_match_correct": match_c,
                    "n": n,
                    "n_err": n_err,
                    "SC_err_agree": (agree / n_err) if n_err else None,
                    "SC_err_agree_correct": agree,
                }
            }
        else:
            out["D2"][arm] = {"applicable": True, "diverged_or_missing": True}
            out["D3"][arm] = {"diverged_or_missing": True}
        A = {1: train_d["1"]["acc"], 2: train_d["2"]["acc"], 3: val["acc"]}
        out["D4"][arm] = {
            "A": {str(k): v for k, v in A.items()},
            "p1": A[1],
            "log_slope": ols_log_slope(A),
        }
        out["classification"][arm] = {
            "note": "descriptive only; never alters calibration selection or any verdict",
            "val_d3_sys": val["acc"],
            "G_d3": out["D1"][arm]["G_d3"],
        }

    d5_pool = {"val_d3_sys": {"correct": 0, "n": 0}, "heldout": None}
    d6_pool = {
        name: {"val_d3_sys": {"correct": 0, "n": 0}, "heldout": None}
        for name in ("a_start", "b_last_relation", "c_start_last_relation")
    }
    for row in d5d6:
        d5_pool["val_d3_sys"]["correct"] += int(row["d5"]["val_d3_sys"]["correct"])
        d5_pool["val_d3_sys"]["n"] += int(row["d5"]["val_d3_sys"]["n"])
        for name in d6_pool:
            d6_pool[name]["val_d3_sys"]["correct"] += int(row["d6"][name]["val_d3_sys"]["correct"])
            d6_pool[name]["val_d3_sys"]["n"] += int(row["d6"][name]["val_d3_sys"]["n"])
    if d5_pool["val_d3_sys"]["n"]:
        d5_pool["val_d3_sys"]["acc"] = d5_pool["val_d3_sys"]["correct"] / d5_pool["val_d3_sys"]["n"]
    for name in d6_pool:
        if d6_pool[name]["val_d3_sys"]["n"]:
            d6_pool[name]["val_d3_sys"]["acc"] = (
                d6_pool[name]["val_d3_sys"]["correct"] / d6_pool[name]["val_d3_sys"]["n"]
            )
    out["D5"] = d5_pool
    out["D6"] = d6_pool
    return out


def calibration_between_seed_sds(selected: dict) -> dict:
    arm_sd = {}
    e_item = modelled_energy(count_macs_rnn(3))["E_primary_J"]
    e_run = e_item * N_VAL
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
            "seeds 24101-24110. Held-out depths 4-6 were not generated, so these "
            "SDs are not held-out test SDs. Protocol n=50 and all thresholds stay fixed."
        ),
    }


def write_calibration_cache_manifest() -> dict:
    files = []
    # Hash only immutable stage inputs. calibration.json and
    # calibration_run_info.json are rewritten by standalone analysis.
    for name in (
        "calibration_scores.csv",
        "calibration_diagnostics.json",
        "calibration_runner.json",
        "seed24101_invariants.json",
        "calibration_grid.csv",
        "calibration_selected_per_seed.csv",
    ):
        path = os.path.join(RES, name)
        if os.path.exists(path):
            files.append({"path": f"results/{name}", "sha256": sha256_file(path)})
    if os.path.isdir(CKPT):
        for fn in sorted(os.listdir(CKPT)):
            if fn.startswith("cal_") and fn.endswith(".pt"):
                path = os.path.join(CKPT, fn)
                files.append({"path": path, "sha256": sha256_file(path)})
    manifest = {
        "stage": "calibration",
        "files": files,
        "status_qualification": STATUS_QUALIFICATION,
    }
    with open(os.path.join(RES, "calibration_cache_manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    return manifest


def _write_calibration_csvs(selected: dict) -> None:
    grid_path = os.path.join(RES, "calibration_grid.csv")
    with open(grid_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["arm", "trial_index", "lr", "wd", "mean_val_d3_sys", "sd_val_d3_sys", "selected", "edge"])
        for arm in ARMS:
            for cell in selected[arm]["grid"]:
                is_sel = hp_key(cell["lr"], cell["wd"]) == hp_key(selected[arm]["lr_star"], selected[arm]["wd_star"])
                w.writerow([
                    arm, cell["trial_index"], cell["lr"], cell["wd"],
                    cell["mean_val_acc"], cell["sd_val_acc"], is_sel, cell["edge"],
                ])
    sel_csv = os.path.join(RES, "calibration_selected_per_seed.csv")
    with open(sel_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["arm", "seed", "lr_star", "wd_star", "val_d3_sys_acc"])
        for arm in ARMS:
            for s in CAL_SEEDS:
                w.writerow([
                    arm, s, selected[arm]["lr_star"], selected[arm]["wd_star"],
                    selected[arm]["per_seed_val_acc"][str(s)],
                ])


def build_calibration_record(
    rows: list[dict],
    selected: dict,
    diagnostics: dict | None,
    invariants: dict | None,
    deviations: list[str],
    wall_clock_s: float | None = None,
    start_utc: str | None = None,
    end_utc: str | None = None,
) -> dict:
    expected = len(ARMS) * TRIALS_PER_ARM * len(CAL_SEEDS)
    if len(rows) != expected:
        raise RuntimeError(f"expected {expected} calibration rows, found {len(rows)}")
    seeds_seen = sorted({int(r["seed"]) for r in rows})
    if seeds_seen != list(CAL_SEEDS):
        raise RuntimeError(f"calibration scores contain unexpected seeds: {seeds_seen}")
    if any(s in TEST_SEEDS for s in seeds_seen):
        raise RuntimeError("test seed found in calibration scores")
    budget = frozen_pilot_budget()
    budgets = {int(r["budget"]) for r in rows}
    if budgets != {budget}:
        raise RuntimeError(f"calibration budget is not exclusively {budget}: {budgets}")
    arm_sd = calibration_between_seed_sds(selected)
    sensitivity = n50_sensitivity_check(selected)
    edge_flags = {
        arm: {
            "edge_selection": selected[arm]["edge_selection"],
            "lr_edge": selected[arm]["lr_edge"],
            "wd_edge": selected[arm]["wd_edge"],
            "runner_up_interior": selected[arm]["runner_up_interior"],
        }
        for arm in ARMS
    }
    return {
        "protocol_commit": PROTOCOL_COMMIT,
        "protocol_blob": PROTOCOL_BLOB,
        "protocol_sha256": PROTOCOL_SHA256,
        "stage": "calibration",
        "analysis_plan_reference": (
            f"PROTOCOL.md Sections 6-8 at commit {PROTOCOL_COMMIT} (blob {PROTOCOL_BLOB})"
        ),
        "pilot_budget": budget,
        "test_stage_ran": False,
        "heldout_test_items_generated": False,
        "heldout_depth_4_6_generated_on_calibration_seeds": False,
        "tag13_instantiated": False,
        "tag15_instantiated": False,
        "tag20_instantiated": False,
        "tag21_instantiated": False,
        "tag22_instantiated": False,
        "cal_seeds": list(CAL_SEEDS),
        "pilot_seeds": list(PILOT_SEEDS),
        "test_seeds": list(TEST_SEEDS),
        "test_seeds_status": "reserved/unused",
        "calibration_seeds_touched": True,
        "test_seeds_touched": False,
        "cal_evals_total": len(rows),
        "cal_evals_distinct_per_arm": {arm: TRIALS_PER_ARM for arm in ARMS},
        "grid": {"lr": list(LR_GRID), "wd": list(WD_GRID), "n_trials_per_arm": TRIALS_PER_ARM},
        "selection_rule": (
            "mean val_d3_sys accuracy (512 queries/seed, K=8) averaged equally over "
            "calibration seeds 24101-24110; ties take lower lr, then lower wd; "
            "non-finite runs score 0 and are never rerun"
        ),
        "selected": {
            arm: {
                "lr_star": selected[arm]["lr_star"],
                "wd_star": selected[arm]["wd_star"],
                "mean_val_acc": selected[arm]["mean_val_acc"],
                "sd_val_acc": selected[arm]["sd_val_acc"],
                "lr_edge": selected[arm]["lr_edge"],
                "wd_edge": selected[arm]["wd_edge"],
                "edge_selection": selected[arm]["edge_selection"],
                "runner_up_interior": selected[arm]["runner_up_interior"],
                "per_seed_val_acc": selected[arm]["per_seed_val_acc"],
                "grid": selected[arm]["grid"],
            }
            for arm in ARMS
        },
        "edge_handling": edge_flags,
        "between_seed_sd": arm_sd,
        "n50_sensitivity": sensitivity,
        "diagnostics_D1_D6": diagnostics,
        "invariants_seed24101_pass": None if invariants is None else bool(invariants.get("pass")),
        "energy_constants": {
            "c_MAC_J": C_MAC,
            "c_read_J": C_READ,
            "c_write_J": C_WRITE,
            "E_seed_J": 0.0224587776,
            "E_total_n50_J": 1.1229388800,
            "memory_rule": "each counted MAC charged two 32-bit reads and one 32-bit write",
        },
        "nonfinite_runs": [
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
        ],
        "execution_deviations": list(deviations),
        "status_qualification": STATUS_QUALIFICATION,
        "wall_clock_calibration_s": wall_clock_s,
        "wall_clock_start_utc": start_utc,
        "wall_clock_end_utc": end_utc,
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


def write_freeze_json(record: dict) -> dict:
    freeze = {
        "stage": "calibration_freeze",
        "protocol_commit": PROTOCOL_COMMIT,
        "protocol_blob": PROTOCOL_BLOB,
        "protocol_sha256": PROTOCOL_SHA256,
        "analysis_plan_reference": record["analysis_plan_reference"],
        "code_git_blob": record["code_git_blob"],
        "code_sha256": record["code_sha256"],
        "pilot_budget": record["pilot_budget"],
        "selected_hyperparameters": {
            arm: {"lr": record["selected"][arm]["lr_star"], "wd": record["selected"][arm]["wd_star"]}
            for arm in ARMS
        },
        "edge_handling": record["edge_handling"],
        "between_seed_sd": record["between_seed_sd"],
        "n50_sensitivity": record["n50_sensitivity"],
        "energy_constants": record["energy_constants"],
        "pilot_seeds": list(PILOT_SEEDS),
        "cal_seeds": list(CAL_SEEDS),
        "test_seeds": list(TEST_SEEDS),
        "tag20_generated": False,
        "heldout_depth_4_6_generated_on_calibration_seeds": False,
        "test_seeds_touched": False,
        "execution_deviations": list(record.get("execution_deviations") or []),
        "status_qualification": STATUS_QUALIFICATION,
    }
    path = os.path.join(RES, "freeze.json")
    with open(path, "w") as f:
        json.dump(_jsonable(freeze), f, indent=2)
    return freeze


def run_freeze_stage() -> dict:
    """Write results/freeze.json from completed calibration. Generates no tag-20 query."""
    assert_protocol_unchanged()
    rows = load_cal_score_rows()
    selected = select_calibration_hyperparameters(rows)
    run_info = {}
    info_path = os.path.join(RES, "calibration_run_info.json")
    if os.path.exists(info_path):
        with open(info_path) as f:
            run_info = json.load(f)
    deviations = list(run_info.get("execution_deviations") or [])
    record = build_calibration_record(rows, selected, None, None, deviations)
    freeze = write_freeze_json(record)
    print(json.dumps({"freeze": "results/freeze.json", "pilot_budget": freeze["pilot_budget"], "tag20_generated": False}, indent=2))
    return freeze


def run_calibration_stage(workers: int = 4) -> dict:
    if TEST_STAGE_ENABLED:
        raise ForbiddenStage("test stage must remain disabled during calibration")
    enable_calibration_stage()
    assert_protocol_unchanged()
    os.makedirs(RES, exist_ok=True)
    budget = frozen_pilot_budget()
    start_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    t_all = time.time()
    deviations: list[str] = []

    print("running calibration structural invariants on seed 24101", flush=True)
    inv = run_calibration_invariants(CAL_INVARIANT_SEED)
    inv_path = os.path.join(RES, "seed24101_invariants.json")
    with open(inv_path, "w") as f:
        json.dump(_jsonable(inv), f, indent=2)
    if not inv["pass"]:
        raise RuntimeError(f"seed-24101 invariants failed: {inv_path}")

    for seed in CAL_SEEDS:
        print(f"preparing calibration train/val data seed={seed} (no tag 13, no tag 20)", flush=True)
        ensure_seed_cache(seed, max_steps=budget)

    done = load_cal_done_keys()
    jobs = []
    resume_eval = 0
    configs = grid_configs()
    for arm in ARMS:
        for t_i, (lr, wd) in enumerate(configs):
            for seed in CAL_SEEDS:
                key = (arm, seed, hp_key(lr, wd))
                if key in done:
                    continue
                ckpt = cal_ckpt_path(arm, seed, lr, wd)
                resume_only = os.path.exists(ckpt)
                if resume_only:
                    resume_eval += 1
                jobs.append(
                    {
                        "arm": arm,
                        "seed": seed,
                        "budget": int(budget),
                        "lr": float(lr),
                        "wd": float(wd),
                        "trial_index": t_i,
                        "ckpt": ckpt,
                        "resume_eval_only": resume_only,
                    }
                )
    target = len(ARMS) * TRIALS_PER_ARM * len(CAL_SEEDS)
    if done or resume_eval:
        deviations.append(
            "Calibration resume: skipped "
            f"{len(done)} completed score rows and evaluated {resume_eval} existing "
            "checkpoints without retraining or re-drawing cached worlds/queries/batches."
        )
    print(
        f"calibration jobs remaining: {len(jobs)} (already done {len(done)}; target {target})",
        flush=True,
    )
    t0 = time.time()
    n_done = 0
    if workers <= 1:
        for job in jobs:
            result = _cal_train_worker(job)
            append_cal_score(result)
            n_done += 1
            print(
                f"[{n_done}/{len(jobs)}] {result['arm']} seed={result['seed']} "
                f"lr={result['lr']} wd={result['wd']} val={result.get('val_acc')} "
                f"ok={result.get('ok')} {result.get('seconds', 0):.1f}s",
                flush=True,
            )
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(_cal_train_worker, job): job for job in jobs}
            for fut in as_completed(futs):
                result = fut.result()
                append_cal_score(result)
                n_done += 1
                print(
                    f"[{n_done}/{len(jobs)}] {result['arm']} seed={result['seed']} "
                    f"lr={result['lr']} wd={result['wd']} val={result.get('val_acc')} "
                    f"ok={result.get('ok')} {result.get('seconds', 0):.1f}s "
                    f"elapsed={time.time()-t0:.0f}s",
                    flush=True,
                )
    train_seconds = time.time() - t0
    print(f"calibration training finished in {train_seconds:.1f}s", flush=True)

    rows = load_cal_score_rows()
    if len(rows) != target:
        raise RuntimeError(
            f"partial calibration run cannot be used for selection: {len(rows)} of {target} rows present"
        )
    keys = [(r["arm"], int(r["seed"]), hp_key(r["lr"], r["wd"])) for r in rows]
    if len(keys) != len(set(keys)):
        raise RuntimeError("duplicate calibration score rows; refusing selection")

    selected = select_calibration_hyperparameters(rows)
    print("selected hyperparameters:", flush=True)
    for arm in ARMS:
        print(
            f"  {arm}: lr={selected[arm]['lr_star']} wd={selected[arm]['wd_star']} "
            f"mean_val={selected[arm]['mean_val_acc']:.6f} "
            f"edge={selected[arm]['edge_selection']}",
            flush=True,
        )

    print("computing firewalled diagnostics D1-D6 on val_d3_sys at selected hyperparameters", flush=True)
    t2 = time.time()
    diag_jobs = []
    for arm in ARMS:
        lr = selected[arm]["lr_star"]
        wd = selected[arm]["wd_star"]
        for seed in CAL_SEEDS:
            diag_jobs.append(
                {
                    "arm": arm,
                    "seed": seed,
                    "budget": int(budget),
                    "lr": lr,
                    "wd": wd,
                    "ckpt": cal_ckpt_path(arm, seed, lr, wd),
                }
            )
    diag_rows = []
    if workers <= 1:
        for job in diag_jobs:
            diag_rows.append(_cal_diag_worker(job))
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(_cal_diag_worker, job): job for job in diag_jobs}
            for fut in as_completed(futs):
                diag_rows.append(fut.result())
    d5d6 = [compute_d5_d6_for_seed(seed, include_heldout=False) for seed in CAL_SEEDS]
    selected_rows = _selected_rows(rows, selected)
    diagnostics = pool_calibration_diagnostics(diag_rows, selected_rows, d5d6)
    print(f"diagnostics finished in {time.time()-t2:.1f}s", flush=True)
    with open(os.path.join(RES, "calibration_diagnostics.json"), "w") as f:
        json.dump(_jsonable({"per_run": diag_rows, "d5_d6_per_seed": d5d6, "pooled": diagnostics}), f, indent=2)

    _write_calibration_csvs(selected)
    wall = time.time() - t_all
    end_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    record = build_calibration_record(rows, selected, diagnostics, inv, deviations, wall, start_utc, end_utc)
    record["wall_clock_training_s"] = train_seconds
    with open(os.path.join(RES, "calibration_runner.json"), "w") as f:
        json.dump(_jsonable(record), f, indent=2)
    with open(os.path.join(RES, "calibration.json"), "w") as f:
        json.dump(_jsonable(record), f, indent=2)
    run_info = {
        "stage": "calibration",
        "protocol_commit": PROTOCOL_COMMIT,
        "protocol_blob": PROTOCOL_BLOB,
        "pilot_budget": budget,
        "cal_seeds": list(CAL_SEEDS),
        "test_seeds_status": "reserved/unused",
        "test_seeds_touched": False,
        "tag13_instantiated": False,
        "tag15_instantiated": False,
        "tag20_instantiated": False,
        "tag21_instantiated": False,
        "tag22_instantiated": False,
        "n_train_runs": len(rows),
        "n_nonfinite_runs": len(record["nonfinite_runs"]),
        "execution_deviations": list(deviations),
        "started_utc": start_utc,
        "ended_utc": end_utc,
        "wall_clock_training_s": train_seconds,
        "wall_clock_stage_s": wall,
        "workers": int(workers),
        "STREAM_BASE": STREAM_BASE,
        "status_qualification": STATUS_QUALIFICATION,
        "code_sha256": record["code_sha256"],
        "code_git_blob": record["code_git_blob"],
    }
    with open(os.path.join(RES, "calibration_run_info.json"), "w") as f:
        json.dump(_jsonable(run_info), f, indent=2)
    write_calibration_cache_manifest()
    return record



def main(argv=None):
    parser = argparse.ArgumentParser(description="PF-J32 implementation")
    parser.add_argument(
        "--stage",
        choices=("invariants", "static-masks", "pilot", "calibrate", "freeze", "test"),
        required=True,
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="static-masks only: must be 24001 if provided",
    )
    args = parser.parse_args(argv)
    if args.stage == "test":
        raise ForbiddenStage(
            "confirmatory test is hard-disabled: this commit implements pilot and calibration only"
        )
    if args.stage == "static-masks":
        seeds = None if args.seed is None else [int(args.seed)]
        report = run_static_mask_checks(seeds)
        print(json.dumps(_jsonable(report), indent=2))
        if not report["pass"]:
            sys.exit(1)
        return
    if args.stage == "invariants":
        inv = run_invariants()
        os.makedirs(RES, exist_ok=True)
        path = os.path.join(RES, "seed24001_invariants.json")
        with open(path, "w") as f:
            json.dump(_jsonable(inv), f, indent=2)
        print(json.dumps({"pass": inv["pass"], "path": path}, indent=2))
        if not inv["pass"]:
            sys.exit(1)
        return
    if args.stage == "calibrate":
        record = run_calibration_stage(workers=max(1, args.workers))
        print(
            json.dumps(
                {
                    "stage": "calibration",
                    "pilot_budget": record["pilot_budget"],
                    "n_rows": record["cal_evals_total"],
                    "tag20_instantiated": False,
                },
                indent=2,
            )
        )
        return
    if args.stage == "freeze":
        run_freeze_stage()
        return
    summary = run_pilot(workers=max(1, args.workers))
    print(
        json.dumps(
            {k: summary[k] for k in ("pilot_outcome", "selected_budget", "stop_reason")},
            indent=2,
        )
    )
    return


if __name__ == "__main__":
    main()
