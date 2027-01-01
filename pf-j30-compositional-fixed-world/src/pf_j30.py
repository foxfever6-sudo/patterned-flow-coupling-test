"""PF-J30: Compositional fixed-world sequential reasoning.

Implements frozen PROTOCOL.md at commit 83da0f577a2693868ffa1abff735a5ad663bec44
(blob df1f9b225faccbf324f67b18c9c708bf12ab290c).

This module implements the world, sequential encoding, arms F/S/T/L/B, matching,
firewalled diagnostics D1-D6, the Section 3 learnability pilot, the Section 6
calibration grid, and the Section 7-8 confirmatory test. Calibration seeds
22101-22110 are allowed only inside the calibrate stage. Test seeds 22201-22240
and confirmatory tags 8, 15, 20, 21 and 22 are usable only inside an explicit
--stage test path, which asserts the frozen PROTOCOL.md blob and loads frozen
per-arm lr/wd from the committed calibration file. Pilot held-out queries
(tag 13) are generated only after Step 1 selects a budget, only at that budget,
and only on pilot seeds.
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
CACHE = os.environ.get("PF_J30_CACHE", "/tmp/pf_j30_cache")
CKPT = os.environ.get("PF_J30_CKPT", "/tmp/pf_j30_ckpts")

PROTOCOL_COMMIT = "83da0f577a2693868ffa1abff735a5ad663bec44"
PROTOCOL_BLOB = "df1f9b225faccbf324f67b18c9c708bf12ab290c"

STREAM_BASE = 2_410_000
PILOT_SEEDS = list(range(22001, 22006))
CAL_SEEDS = list(range(22101, 22111))  # allowed only while the calibrate stage is active
TEST_SEEDS = list(range(22201, 22241))  # allowed only while the test stage is active
INVARIANT_SEED = 22001  # pilot-only structural self-check
CAL_INVARIANT_SEED = 22101  # protocol calibration structural invariants
BOOTSTRAP_SEED = 22101  # tag 21 evaluated at seed 22101
HARDWARE_SEED = 22201  # tag 22 evaluated at seed 22201

N_ENT = 32
N_REL = 4
K_ANS = 8
N_UNITS = 256
N_MOD = 8
MOD_SIZE = 32
ALPHA = 0.5
RNN_INPUT_DIM = 36
B_INPUT_DIM = 56
N_REL_SLOTS = 6
N_NNZ_W = 2944
B_HIDDEN = 105
S_SWAPS = 29_440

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
N_PILOT_HELDOUT = 1000
TEST_HELDOUT_COUNTS = {4: 1000, 5: 1000, 6: 1000}
N_TEST_HELDOUT = 3000
MAX_DEPTH = 6

BATCH = 128
PILOT_BUDGETS = (10_000, 25_000, 50_000)
PILOT_LR = 1e-3
PILOT_WD = 1e-4
CAL_BUDGET = 25_000  # pilot-selected budget; calibration uses this budget only
LR_GRID = (1e-4, 3e-4, 1e-3, 3e-3, 1e-2)
WD_GRID = (0.0, 1e-4, 1e-3)
TRIALS_PER_ARM = len(LR_GRID) * len(WD_GRID)
ADAM_BETA1 = 0.9
ADAM_BETA2 = 0.999
ADAM_EPS = 1e-8

BAR_ANY = 0.50
BAR_EACH = 0.175
FLOOR = 0.20
RIDGE_LAMBDA = 1e-2

C_MAC = 4.6e-12
C_READ = 5.0e-12
C_WRITE = 5.0e-12

ARMS = ("F", "S", "T", "L", "B")
RECURRENT_ARMS = ("F", "S", "T", "L")
FLOOR_ARMS = ("F", "S", "T")
BAR_B_ARMS = ("F", "S", "L")
INIT_TAG = {"F": 1, "S": 9, "T": 10, "L": 11, "B": 5}

# Tags permitted during the learnability pilot. Tag 13 is gated separately.
PILOT_TAGS_ALWAYS = {1, 2, 3, 5, 6, 7, 9, 10, 11, 12, 14, 16, 17}
# Tags permitted on confirmatory test seeds during --stage test.
TEST_TAGS_ALWAYS = {1, 2, 3, 5, 6, 8, 9, 10, 11, 12, 14, 15, 16, 17, 20}
TAG_L_RESERVED = 4
TAG_VAL_PILOT_CAL = 7
TAG_VAL_TEST = 8
TAG_PILOT_HELDOUT = 13
TAG_SHORTCUT = 15
TAG_CONFIRMATORY_HELDOUT = 20
TAG_BOOTSTRAP = 21
TAG_HARDWARE = 22
TAG_D5 = 16
TAG_D6 = 17
BOOTSTRAP_RNG_ID = 4_620_121
HARDWARE_RNG_ID = 4_630_122
N_BOOTSTRAP = 10_000
HW_BATCH = 256
HW_REPEATS = 5

FROZEN_PARAMS = {"F": 20_640, "S": 20_640, "T": 20_640, "L": 20_640, "B": 20_507}
FROZEN_MACS = {
    1: 82_944,
    2: 157_696,
    3: 232_448,
    4: 307_200,
    5: 381_952,
    6: 456_704,
}
FROZEN_MACS_B = 20_265

CALIBRATION_STAGE_ENABLED = os.environ.get("PF_J30_CALIBRATE") == "1"
TEST_STAGE_ENABLED = False  # set True only inside the explicit --stage test path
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


def train_val_seeds() -> list[int]:
    seeds = list(PILOT_SEEDS)
    if CALIBRATION_STAGE_ENABLED:
        seeds.extend(CAL_SEEDS)
    if TEST_STAGE_ENABLED:
        seeds.extend(TEST_SEEDS)
    return seeds


def val_candidate_tag(seed: int) -> int:
    """Tag 7 on pilot/calibration seeds; tag 8 on confirmatory test seeds."""
    return TAG_VAL_TEST if int(seed) in TEST_SEEDS else TAG_VAL_PILOT_CAL


def assert_seed_allowed(seed: int, tag: int) -> None:
    seed = int(seed)
    tag = int(tag)
    if TEST_STAGE_ENABLED and CALIBRATION_STAGE_ENABLED:
        raise ForbiddenStage("test and calibration stages cannot both be active")
    if TEST_STAGE_ENABLED:
        # Protocol tag 21 is evaluated at seed 22101; every other calibration-seed
        # use remains refused during the test stage.
        if seed == BOOTSTRAP_SEED and tag == TAG_BOOTSTRAP:
            return
        if seed in CAL_SEEDS:
            raise ForbiddenSeed(
                f"refusing calibration seed {seed} (tag={tag}): "
                "seeds 22101-22110 remain refused in the test stage"
            )
        if seed in PILOT_SEEDS:
            raise ForbiddenSeed(
                f"refusing pilot seed {seed} (tag={tag}): "
                "pilot seeds are not used during the confirmatory test stage"
            )
        if seed not in TEST_SEEDS:
            raise ForbiddenSeed(f"refusing undeclared seed {seed}")
        if tag == TAG_L_RESERVED:
            raise ForbiddenSeed(
                "refusing tag=4: L construction is deterministic; tag 4 is reserved and not drawn"
            )
        if tag == TAG_PILOT_HELDOUT:
            raise ForbiddenSeed("refusing tag=13: pilot held-out queries are never generated on test seeds")
        if tag == TAG_VAL_PILOT_CAL:
            raise ForbiddenSeed("refusing tag=7: confirmatory val_d3_sys candidates use tag 8")
        if tag == TAG_BOOTSTRAP:
            raise ForbiddenSeed("refusing tag=21: bootstrap stream is evaluated at seed 22101 only")
        if tag == TAG_HARDWARE:
            if seed != HARDWARE_SEED:
                raise ForbiddenSeed("refusing tag=22: hardware interleaving is evaluated at seed 22201")
            return
        if tag not in TEST_TAGS_ALWAYS:
            raise ForbiddenSeed(f"refusing unused/reserved/undeclared tag {tag}")
        return
    if seed in TEST_SEEDS:
        raise ForbiddenSeed(
            f"refusing test seed {seed} (tag={tag}): "
            "seeds 22201-22240 are usable only inside --stage test"
        )
    if seed in CAL_SEEDS:
        if not CALIBRATION_STAGE_ENABLED:
            raise ForbiddenSeed(
                f"refusing calibration seed {seed} (tag={tag}): "
                "seeds 22101-22110 are allowed only during the calibrate stage"
            )
        if tag == TAG_CONFIRMATORY_HELDOUT:
            raise ForbiddenSeed("refusing tag=20: confirmatory held-out queries are sealed")
        if tag == TAG_PILOT_HELDOUT:
            raise ForbiddenSeed(
                "refusing tag=13: pilot held-out queries are never generated on calibration seeds"
            )
        if tag == 8:
            raise ForbiddenSeed("refusing tag=8: held-back validity queries are confirmatory-only")
        if tag == 15:
            raise ForbiddenSeed("refusing tag=15: shortcut fallback is confirmatory-only")
        if tag == 21:
            raise ForbiddenSeed("refusing tag=21: bootstrap stream is confirmatory-only")
        if tag == 22:
            raise ForbiddenSeed("refusing tag=22: hardware interleaving is confirmatory-only")
        if tag == TAG_L_RESERVED:
            raise ForbiddenSeed(
                "refusing tag=4: L construction is deterministic; tag 4 is reserved and not drawn"
            )
        if tag not in PILOT_TAGS_ALWAYS:
            raise ForbiddenSeed(f"refusing unused/reserved/undeclared tag {tag}")
        return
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
        raise ForbiddenSeed(
            "refusing tag=4: L construction is deterministic; tag 4 is reserved and not drawn"
        )
    if tag == TAG_PILOT_HELDOUT:
        if not ALLOW_TAG13:
            raise ForbiddenSeed(
                "refusing tag=13: pilot held-out queries are generated only after "
                "Step 1 selects a budget"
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
    # Dense recurrent product 65,536 + U u 9,216 per step, plus readout 8,192.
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


def encode_B(start: int, rels: tuple[int, ...]) -> np.ndarray:
    x = np.zeros(B_INPUT_DIM, dtype=np.float32)
    x[int(start)] = 1.0
    if len(rels) > N_REL_SLOTS:
        raise RuntimeError("B encoding supports at most 6 relation slots")
    for t, r in enumerate(rels):
        x[N_ENT + t * N_REL + int(r)] = 1.0
    return x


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
    xb = np.zeros((n, B_INPUT_DIM), dtype=np.float32)
    rels_pad = np.full((n, max_d), -1, dtype=np.int16)
    inter = np.full((n, max_d), -1, dtype=np.int16)
    keys = []
    for i, (start, rels) in enumerate(queries):
        seq = encode_rnn_sequence(start, rels)
        u[i, : seq.shape[0]] = seq
        xb[i] = encode_B(start, rels)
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
        "xB": xb,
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
    packed["queries"] = queries
    return packed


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
        "test_heldout": os.path.join(CACHE, f"seed{seed}_test_heldout.npz"),
    }


def save_train_val_cache(seed: int, payload: dict) -> None:
    paths = cache_paths(seed)
    np.savez_compressed(
        paths["data"],
        world=payload["world"],
        held_seqs=np.asarray(payload["held_seqs"], dtype=np.int16),
        train_u=payload["train"]["u"],
        train_xB=payload["train"]["xB"],
        train_cand=payload["train"]["cand"],
        train_slot=payload["train"]["slot"],
        train_depth=payload["train"]["depth"],
        train_correct=payload["train"]["correct"],
        train_starts=payload["train"]["starts"],
        train_rels=payload["train"]["rels"],
        train_inter=payload["train"]["inter"],
        val_u=payload["val"]["u"],
        val_xB=payload["val"]["xB"],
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
        xB=packed["xB"],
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
        raise ForbiddenSeed("held-out cache refused: tag 13 is gated on Step 1 budget selection")
    paths = cache_paths(seed)
    if not os.path.exists(paths["heldout"]):
        blob = load_train_val_cache(seed)
        packed = generate_pilot_heldout(seed, blob["world"])
        train_keys = set()
        # Reconstruct keys from cached arrays for overlap checks.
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
        cols = np.flatnonzero(mask[i])
        if fan_in <= 0:
            # PROTOCOL.md line 84: draw nonzero W entries with fan-in = in-degree.
            # A zero in-degree row has no entries to draw and consumes no RNG values.
            if len(cols) != 0:
                raise RuntimeError(f"{arm} unit {i} mask/in-degree mismatch")
            continue
        if len(cols) != fan_in:
            raise RuntimeError(f"{arm} unit {i} mask/in-degree mismatch")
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


def rnn_states(torch, params, u_pad, arm: str):
    """u_pad: (B, Tmax, 36). Returns stacked hidden states (Tmax, B, N)."""
    U = params["U"]
    W = params["W"]
    b = params["b"]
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
    return torch.stack(states, dim=0)


def rnn_forward_padded(torch, params, u_pad, depths, arm: str):
    """Readout from each item's own step k. Returns 32-way logits."""
    stacked = rnn_states(torch, params, u_pad, arm)
    batch = u_pad.shape[0]
    gather_t = (depths - 1).to(dtype=torch.int64)
    idx = gather_t.view(1, batch, 1).expand(1, batch, N_UNITS)
    h_k = stacked.gather(0, idx).squeeze(0)
    return h_k @ params["Wr"].T + params["br"]


def rnn_train_loss(torch, params, u_pad, depths, inter, arm: str):
    """Per-step full 32-way CE; L_train = mean over t=1..k; batch = unweighted mean."""
    stacked = rnn_states(torch, params, u_pad, arm)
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


def mlp_forward(torch, params, x):
    z = torch.relu(x @ params["W1"].T + params["b1"])
    z = torch.relu(z @ params["W2"].T + params["b2"])
    return z @ params["W3"].T + params["b3"]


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


def cal_ckpt_path(arm: str, seed: int, lr: float, wd: float) -> str:
    os.makedirs(CKPT, exist_ok=True)
    lr_tag = f"{float(lr):.0e}".replace("+", "")
    wd_tag = f"{float(wd):.0e}".replace("+", "")
    return os.path.join(CKPT, f"cal_{arm}_seed{seed}_lr{lr_tag}_wd{wd_tag}.pt")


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
    params, mask_t, tensors = torch_params_from_raw(torch, arm, raw)
    opt = torch.optim.Adam(
        tensors, lr=lr, betas=(ADAM_BETA1, ADAM_BETA2), eps=ADAM_EPS, weight_decay=wd
    )

    train_u = blob["train_u"]
    train_xB = blob["train_xB"]
    train_depth = blob["train_depth"]
    train_correct = blob["train_correct"]
    train_inter = blob["train_inter"]

    t0 = time.time()
    last_loss = None
    diverged = False
    diverge_reason = None
    diverge_step = None

    for step in range(budget):
        idx = batches[step]
        depths_np = train_depth[idx]
        if arm == "B":
            xb = torch.from_numpy(np.asarray(train_xB[idx], dtype=np.float32))
            y = torch.from_numpy(np.asarray(train_correct[idx], dtype=np.int64))
            logits = mlp_forward(torch, params, xb)
            if not tensors_finite(torch, [logits]):
                diverged = True
                diverge_reason = "nonfinite_logits"
                diverge_step = step
                break
            loss = torch.nn.functional.cross_entropy(logits, y)
        else:
            params["W"].data.mul_(mask_t)
            u_pad = torch.from_numpy(pad_u_batch(train_u[idx], depths_np))
            depths_t = torch.from_numpy(np.asarray(depths_np, dtype=np.int64))
            tmax = int(u_pad.shape[1])
            inter_t = torch.from_numpy(np.asarray(train_inter[idx, :tmax], dtype=np.int64))
            loss, logits_all, _stacked = rnn_train_loss(
                torch, params, u_pad, depths_t, inter_t, arm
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
        "val_rng_id": rng_id(seed, val_candidate_tag(seed)),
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

    path = ckpt_file if ckpt_file is not None else ckpt_path(arm, seed, budget)
    torch.save({k: v.detach().cpu() for k, v in params.items()}, path)
    if os.path.basename(path).startswith("test_"):
        write_test_ckpt_meta(path, arm, seed, lr, wd, budget)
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


def load_ckpt_params(torch, arm: str, seed: int, budget: int, ckpt_file: str | None = None):
    raw, _ = init_arm_params(seed, arm)
    params, mask_t, _ = torch_params_from_raw(torch, arm, raw)
    path = ckpt_file if ckpt_file is not None else ckpt_path(arm, seed, budget)
    state = torch.load(path, map_location="cpu", weights_only=True)
    for k, v in params.items():
        v.data.copy_(state[k])
    if arm != "B":
        params["W"].data.mul_(mask_t)
    return params, mask_t, raw


def extract_hidden_and_logits(torch, arm, params, mask_t, u, xB, depth):
    """Return hidden states (n, k, 256) padded, 32-way final logits, and per-step logits."""
    n = int(depth.shape[0])
    max_d = int(depth.max()) if n else 0
    hidden = np.zeros((n, max_d, N_UNITS), dtype=np.float32)
    step_logits = np.zeros((n, max_d, N_ENT), dtype=np.float32)
    final_logits = np.zeros((n, N_ENT), dtype=np.float32)
    nonfinite = False
    with torch.no_grad():
        if arm != "B" and mask_t is not None:
            params["W"].data.mul_(mask_t)
        for d in sorted(set(int(x) for x in depth.tolist())):
            sel = np.flatnonzero(depth == d)
            for i in range(0, len(sel), 256):
                idx = sel[i : i + 256]
                if arm == "B":
                    xb = torch.from_numpy(np.asarray(xB[idx], dtype=np.float32))
                    logits = mlp_forward(torch, params, xb)
                    if not tensors_finite(torch, [logits]):
                        nonfinite = True
                        break
                    final_logits[idx] = logits.cpu().numpy()
                    step_logits[idx, d - 1] = logits.cpu().numpy()
                else:
                    depths_np = depth[idx]
                    u_pad = torch.from_numpy(pad_u_batch(u[idx], depths_np))
                    stacked = rnn_states(torch, params, u_pad, arm)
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


def onehop_logit_table(torch, arm, params, mask_t) -> np.ndarray:
    """32-way logits for every depth-1 query (start, relation). Shape (32, 4, 32)."""
    table = np.zeros((N_ENT, N_REL, N_ENT), dtype=np.float32)
    starts = []
    rels = []
    us = []
    xbs = []
    for e in range(N_ENT):
        for r in range(N_REL):
            starts.append(e)
            rels.append(r)
            us.append(encode_rnn_sequence(e, (r,))[0])
            xbs.append(encode_B(e, (r,)))
    u = np.stack(us, axis=0)[:, None, :]
    xB = np.stack(xbs, axis=0)
    depth = np.ones(N_ENT * N_REL, dtype=np.int16)
    extracted = extract_hidden_and_logits(torch, arm, params, mask_t, u, xB, depth)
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
        # Ties go to the lowest entity index: first max in 0..31 order.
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
            # Held-out cache is stored in drawn order: d4 then d5 then d6.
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
        torch, arm, params, mask_t, blob["train_u"], blob["train_xB"], blob["train_depth"]
    )
    val_ex = extract_hidden_and_logits(
        torch, arm, params, mask_t, blob["val_u"], blob["val_xB"], blob["val_depth"]
    )
    if train_ex["nonfinite"] or val_ex["nonfinite"]:
        out["diverged"] = True
        out["reason"] = "nonfinite_eval_logits"
        return out

    # D2
    d2 = {"applicable": arm != "B"}
    if arm != "B":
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
        d2["val_d3_sys_zero_shot"] = probe_intermediate_accuracy(
            zero_pred, blob["val_inter"], blob["val_depth"]
        )
        d2["val_d3_sys_ridge"] = probe_intermediate_accuracy(
            ridge_pred, blob["val_inter"], blob["val_depth"]
        )
        d2["n_train_probe_rows"] = int(Xtr.shape[0])
        if include_heldout:
            held = heldout_blob if heldout_blob is not None else ensure_heldout_cache(seed)
            held_ex = extract_hidden_and_logits(
                torch, arm, params, mask_t, held["u"], held["xB"], held["depth"]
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

    # D3
    table = onehop_logit_table(torch, arm, params, mask_t)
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
            torch, arm, params, mask_t, held["u"], held["xB"], held["depth"]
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
        torch, arm, params, mask_t, held["u"], held["xB"], held["cand"], held["slot"], held["depth"]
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
        n_mac += int(row["n"]) * (count_macs_B() if arm == "B" else count_macs_rnn(d))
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
# Invariants (pilot seed 22001 only; calibration seed 22101 is sealed)
# ---------------------------------------------------------------------------

def run_invariants(seed: int = INVARIANT_SEED) -> dict:
    if seed != INVARIANT_SEED:
        raise RuntimeError("pilot structural self-check is defined on seed 22001 only")
    if TEST_STAGE_ENABLED or CALIBRATION_STAGE_ENABLED:
        raise ForbiddenStage("pilot structural self-check requires pilot/default firewall state")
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
        min(ids) >= 4_610_101 and max(ids) <= 4_634_099,
        {"min": min(ids), "max": max(ids)},
    )

    refused = []
    for s in CAL_SEEDS[:1] + TEST_SEEDS[:1] + [22101, 22201]:
        try:
            assert_seed_allowed(s, 6)
            refused.append(False)
        except ForbiddenSeed:
            refused.append(True)
    for tag in (4, 8, 13, 15, 18, 19, 20, 21, 22, 23, 99):
        try:
            assert_seed_allowed(22001, tag)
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
    record("B_input_dim", train["xB"].shape[-1] == B_INPUT_DIM, None)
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
        u1 = u[:, :1, :]
        d1 = torch.tensor([1], dtype=torch.int64)
        logits_T1 = rnn_forward_padded(torch, tparams, u1, d1, "T")
        logits_F_same = rnn_forward_padded(torch, tparams, u1, d1, "F")
    record("T_forward_finite", bool(torch.isfinite(logits_T).all()), None)
    record("F_forward_finite", bool(torch.isfinite(logits_F).all()), None)
    record("T_equals_F_at_depth_1_same_weights", bool(torch.allclose(logits_T1, logits_F_same)), None)

    u_pad = torch.zeros(1, 3, RNN_INPUT_DIM)
    u_pad[:, :1, :] = u1
    with torch.no_grad():
        logits_pad = rnn_forward_padded(torch, fparams, u_pad, d1, "F")
        logits_unpad = rnn_forward_padded(torch, fparams, u1, d1, "F")
    record("padded_readout_matches_own_step", bool(torch.allclose(logits_pad, logits_unpad)), None)

    # Per-step training loss is finite on a dummy depth-3 item.
    inter = torch.tensor([[1, 2, 3]], dtype=torch.int64)
    tparams_req = {k: torch.nn.Parameter(v.clone()) for k, v in tparams.items()}
    loss, logits_all, stacked = rnn_train_loss(torch, tparams_req, u, depths, inter, "T")
    record("per_step_loss_finite", bool(torch.isfinite(loss)), float(loss.detach()))
    record("per_step_states_depth3", stacked.shape[0] == 3, list(stacked.shape))

    b_chance = delivered_bits_per_item(0.875)
    record("bits_zero_at_chance", b_chance == 0.0, b_chance)

    try:
        assert_seed_allowed(seed, 13)
        record("tag13_refused_before_budget", False, None)
    except ForbiddenSeed:
        record("tag13_refused_before_budget", True, None)

    report["param_counts"] = counts
    report["ops"] = {str(k): count_macs_rnn(k) for k in FROZEN_MACS}
    report["ops_B"] = count_macs_B()
    report["rng_ids_checked"] = sorted(set(ids))
    report["held_seqs"] = [list(s) for s in payload["held_seqs"]]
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
            raise RuntimeError(f"expected 5 pilot seeds for {arm} budget {budget}, got {len(sel)}")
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


def bars_for_budget(pooled: dict, pooled_d1: dict) -> dict:
    rec = {arm: pooled[arm]["acc"] for arm in RECURRENT_ARMS}
    bar_a = any(rec[arm] >= BAR_ANY for arm in RECURRENT_ARMS)
    bar_b = all(pooled[arm]["acc"] >= BAR_EACH for arm in BAR_B_ARMS)
    bar_c = pooled_d1["T"]["acc"] >= BAR_EACH
    return {
        "bar_a_0_50_at_least_one_FSTL_val_d3_sys": bool(bar_a),
        "bar_b_0_175_each_FSL_val_d3_sys": bool(bar_b),
        "bar_c_0_175_T_train_d1": bool(bar_c),
        "all_bars_met": bool(bar_a and bar_b and bar_c),
        "B_reported_only": pooled["B"]["acc"],
        "T_val_d3_sys_reported": pooled["T"]["acc"],
        "accuracies_val_d3_sys": {arm: pooled[arm]["acc"] for arm in ARMS},
        "accuracies_train_d1": {arm: pooled_d1[arm]["acc"] for arm in ARMS},
    }


def select_budget(rows: list[dict]) -> dict:
    per_budget = {}
    selected = None
    for budget in PILOT_BUDGETS:
        pooled = pooled_val(rows, budget)
        pooled_d1 = pooled_train_d1(rows, budget)
        bars = bars_for_budget(pooled, pooled_d1)
        per_budget[str(budget)] = {
            "pooled_val_d3_sys": pooled,
            "pooled_train_d1": pooled_d1,
            "bars": bars,
        }
        if selected is None and bars["all_bars_met"]:
            selected = int(budget)
    return {"per_budget": per_budget, "selected_budget": selected}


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


def run_pilot(workers: int = 4) -> dict:
    assert_protocol_unchanged()
    os.makedirs(RES, exist_ok=True)
    inv = run_invariants(INVARIANT_SEED)
    inv_path = os.path.join(RES, "seed22001_invariants.json")
    with open(inv_path, "w") as f:
        json.dump(_jsonable(inv), f, indent=2)
    if not inv["pass"]:
        raise RuntimeError(f"seed-22001 invariants failed: {inv_path}")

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
    train_seconds = time.time() - t0
    print(f"pilot training finished in {train_seconds:.1f}s", flush=True)

    rows = load_score_rows()
    selection = select_budget(rows)
    selected = selection["selected_budget"]
    floor = {
        "ran": False,
        "reason": "no budget met the Step 1 bars; held-out pilot queries were not generated",
        "outcome": None,
        "per_arm": None,
    }
    heldout_rows = []
    if selected is not None:
        print(f"budget {selected} selected; generating tag-13 held-out floor check", flush=True)
        global ALLOW_TAG13
        ALLOW_TAG13 = True
        for seed in PILOT_SEEDS:
            ensure_heldout_cache(seed)
        jobs_h = [
            {"arm": arm, "seed": seed, "budget": int(selected)}
            for arm in ARMS
            for seed in PILOT_SEEDS
        ]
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
        with open(hpath, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for r in sorted(heldout_rows, key=lambda x: (x["arm"], x["seed"])):
                w.writerow({k: r.get(k, "") for k in fields})

    # Diagnostics D1-D6: every budget on val_d3_sys; depths 4-6 only at selected budget.
    print("computing firewalled diagnostics D1-D6", flush=True)
    t2 = time.time()
    diag_rows = []
    diag_jobs = []
    for budget in PILOT_BUDGETS:
        include_h = selected is not None and int(budget) == int(selected)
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
        d5d6.append(compute_d5_d6_for_seed(seed, include_heldout=selected is not None))
    print(f"diagnostics finished in {time.time()-t2:.1f}s", flush=True)
    with open(os.path.join(RES, "pilot_diagnostics.json"), "w") as f:
        json.dump(
            _jsonable({"per_run": diag_rows, "d5_d6_per_seed": d5d6}),
            f,
            indent=2,
        )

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
        "tag13_generated": bool(floor["ran"]),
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
        json.dump(_jsonable(summary), f, indent=2)
    return summary


def enable_calibration_stage() -> None:
    global CALIBRATION_STAGE_ENABLED
    CALIBRATION_STAGE_ENABLED = True
    os.environ["PF_J30_CALIBRATE"] = "1"


def grid_configs() -> list[tuple[float, float]]:
    return [(float(lr), float(wd)) for lr in LR_GRID for wd in WD_GRID]


def hp_key(lr: float, wd: float) -> tuple[str, str]:
    return (f"{float(lr):.8g}", f"{float(wd):.8g}")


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


def _cal_train_worker(job: dict) -> dict:
    enable_calibration_stage()
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    result = train_one(
        job["arm"],
        job["seed"],
        job["budget"],
        job["lr"],
        job["wd"],
        ckpt_file=job["ckpt"],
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
        raise RuntimeError("calibration structural invariants are defined on seed 22101")
    if not CALIBRATION_STAGE_ENABLED:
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
        min(ids) >= 4_610_101 and max(ids) <= 4_634_099,
        {"min": min(ids), "max": max(ids)},
    )

    refused = []
    for s in TEST_SEEDS[:1] + [22201, 22240]:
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
    record("B_input_dim", train["xB"].shape[-1] == B_INPUT_DIM, None)
    record("all_depth1_trained", int(np.sum(train["depth"] == 1)) == 128, None)
    record("all_depth2_trained", int(np.sum(train["depth"] == 2)) == 512, None)

    held_set = set(tuple(s) for s in payload["held_seqs"])
    val_seqs = set(tuple(int(r) for r in val["rels"][i]) for i in range(val["n"]))
    record("val_sequences_are_held", val_seqs == held_set, None)
    starts_per_seq_ok = True
    for seq in held_set:
        starts = [
            int(val["starts"][i])
            for i in range(val["n"])
            if tuple(int(r) for r in val["rels"][i]) == seq
        ]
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
        u1 = u[:, :1, :]
        d1 = torch.tensor([1], dtype=torch.int64)
        logits_T1 = rnn_forward_padded(torch, tparams, u1, d1, "T")
        logits_F_same = rnn_forward_padded(torch, tparams, u1, d1, "F")
    record("T_forward_finite", bool(torch.isfinite(logits_T).all()), None)
    record("F_forward_finite", bool(torch.isfinite(logits_F).all()), None)
    record("T_equals_F_at_depth_1_same_weights", bool(torch.allclose(logits_T1, logits_F_same)), None)

    u_pad = torch.zeros(1, 3, RNN_INPUT_DIM)
    u_pad[:, :1, :] = u1
    with torch.no_grad():
        logits_pad = rnn_forward_padded(torch, fparams, u_pad, d1, "F")
        logits_unpad = rnn_forward_padded(torch, fparams, u1, d1, "F")
    record("padded_readout_matches_own_step", bool(torch.allclose(logits_pad, logits_unpad)), None)

    inter = torch.tensor([[1, 2, 3]], dtype=torch.int64)
    tparams_req = {k: torch.nn.Parameter(v.clone()) for k, v in tparams.items()}
    loss, logits_all, stacked = rnn_train_loss(torch, tparams_req, u, depths, inter, "T")
    record("per_step_loss_finite", bool(torch.isfinite(loss)), float(loss.detach()))
    record("per_step_states_depth3", stacked.shape[0] == 3, list(stacked.shape))

    b_chance = delivered_bits_per_item(0.875)
    record("bits_zero_at_chance", b_chance == 0.0, b_chance)

    try:
        assert_seed_allowed(seed, 13)
        record("tag13_refused_on_calibration_seed", False, None)
    except ForbiddenSeed:
        record("tag13_refused_on_calibration_seed", True, None)
    try:
        assert_seed_allowed(seed, 20)
        record("tag20_refused_on_calibration_seed", False, None)
    except ForbiddenSeed:
        record("tag20_refused_on_calibration_seed", True, None)

    report["param_counts"] = counts
    report["ops"] = {str(k): count_macs_rnn(k) for k in FROZEN_MACS}
    report["ops_B"] = count_macs_B()
    report["rng_ids_checked"] = sorted(set(ids))
    report["held_seqs"] = [list(s) for s in payload["held_seqs"]]
    return report


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _norm_ppf(prob: float) -> float:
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
    z_a = _norm_ppf(1.0 - alpha)
    return 1.0 - _norm_cdf(z_a - d_z * math.sqrt(n))


def sample_sd(xs) -> float:
    arr = np.asarray(xs, dtype=np.float64)
    if arr.size < 2:
        return float("nan")
    return float(arr.std(ddof=1))


def select_calibration_hyperparameters(rows: list[dict]) -> dict:
    configs = grid_configs()
    selected = {}
    for arm in ARMS:
        scored = []
        for t_i, (lr, wd) in enumerate(configs):
            accs = []
            for seed in CAL_SEEDS:
                match = [
                    r
                    for r in rows
                    if r["arm"] == arm
                    and int(r["seed"]) == seed
                    and hp_key(r["lr"], r["wd"]) == hp_key(lr, wd)
                ]
                if len(match) != 1:
                    raise RuntimeError(
                        f"missing/duplicate score {arm} seed={seed} lr={lr} wd={wd}"
                    )
                acc = float(match[0]["val_acc"])
                diverged = str(match[0]["diverged"]).lower() in ("true", "1")
                if diverged or (not math.isfinite(acc)):
                    acc = 0.0
                accs.append(acc)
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
        scored_sorted = sorted(scored, key=lambda d: (-d["mean_val_acc"], d["lr"], d["wd"]))
        best = scored_sorted[0]
        selected[arm] = {
            "lr_star": best["lr"],
            "wd_star": best["wd"],
            "mean_val_acc": best["mean_val_acc"],
            "sd_val_acc": best["sd_val_acc"],
            "per_seed_val_acc": best["per_seed_val_acc"],
            "lr_edge": best["lr"] in (min(LR_GRID), max(LR_GRID)),
            "wd_edge": best["wd"] in (min(WD_GRID), max(WD_GRID)),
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
                r
                for r in rows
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
        def _pool_split(prefix, n_key, c_key):
            correct = sum(int(r[c_key]) for r in rows)
            n = sum(int(r[n_key]) for r in rows)
            return {"correct": correct, "n": n, "acc": correct / n}

        d1 = {
            "train_d1": _pool_split("trainfit_d1", "trainfit_d1_n", "trainfit_d1_correct"),
            "train_d2": _pool_split("trainfit_d2", "trainfit_d2_n", "trainfit_d2_correct"),
            "train_d3": _pool_split("trainfit_d3", "trainfit_d3_n", "trainfit_d3_correct"),
            "val_d3_sys": _pool_split("val", "val_n", "val_correct"),
        }
        d1["G_d3"] = d1["train_d3"]["acc"] - d1["val_d3_sys"]["acc"]
        d1["heldout_d4"] = None
        d1["heldout_d5"] = None
        d1["heldout_d6"] = None
        d1["note"] = "depths 4-6 were not generated on calibration seeds"
        out["D1"][arm] = d1

        runs = [
            r
            for r in diag_rows
            if r["arm"] == arm and not r.get("diverged")
        ]
        if arm != "B" and runs:
            def _pool_probe(key):
                correct = 0
                n = 0
                per_step = {}
                for r in runs:
                    node = r["D2"][key]
                    correct += int(node["correct"])
                    n += int(node["n"])
                    for t, row in node.get("per_step", {}).items():
                        slot = per_step.setdefault(str(t), {"correct": 0, "n": 0})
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

            out["D2"][arm] = {
                "val_d3_sys_zero_shot": _pool_probe("val_d3_sys_zero_shot"),
                "val_d3_sys_ridge": _pool_probe("val_d3_sys_ridge"),
            }
        else:
            out["D2"][arm] = {"applicable": False}

        if runs:
            match_c = 0
            n = 0
            n_err = 0
            agree = 0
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

        A = {
            1: d1["train_d1"]["acc"],
            2: d1["train_d2"]["acc"],
            3: d1["val_d3_sys"]["acc"],
        }
        p1 = A[1]
        curve = {}
        for k, acc in A.items():
            curve[str(k)] = {
                "A": acc,
                "p1_pow_k": p1 ** k,
                "A3_geom": (A[3] ** (k / 3.0)) if A[3] > 0 else 0.0,
            }
        out["D4"][arm] = {
            "A": {str(k): v for k, v in A.items()},
            "p1": p1,
            "curve": curve,
            "log_slope": ols_log_slope(A),
            "heldout_depths_4_6": "N/A; not generated on calibration seeds",
        }

        val = d1["val_d3_sys"]["acc"]
        g = d1["G_d3"]
        train_d3 = d1["train_d3"]["acc"]
        d2_t12 = None
        if arm != "B" and out["D2"][arm].get("val_d3_sys_ridge"):
            per_step = out["D2"][arm]["val_d3_sys_ridge"]["per_step"]
            ns_c = 0
            ns_n = 0
            for t in ("1", "2"):
                if t in per_step:
                    ns_c += per_step[t]["correct"]
                    ns_n += per_step[t]["n"]
            d2_t12 = (ns_c / ns_n) if ns_n else None
        sc = out["D3"].get(arm, {}).get("val_d3_sys", {}).get("SC_match")
        compositional = False  # held-out depth-4 is unavailable on calibration seeds
        memorisation = train_d3 >= 0.85 and (
            (val < 0.35) or (d2_t12 is not None and d2_t12 < 0.15)
        )
        if compositional:
            label = "Compositional"
        elif memorisation:
            label = "Memorisation"
        else:
            label = "Inconclusive / mixed"
        out["classification"][arm] = {
            "label": label,
            "val_d3_sys": val,
            "G_d3": g,
            "train_d3": train_d3,
            "heldout_d4": None,
            "heldout_pooled": None,
            "D2_ridge_t1_t2": d2_t12,
            "D3_SC_match": sc,
            "note": (
                "descriptive only; never alters hyperparameter selection. "
                "Compositional depth-4 criterion is N/A because depths 4-6 "
                "were not generated on calibration seeds."
            ),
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
    d5_pool["val_d3_sys"]["acc"] = d5_pool["val_d3_sys"]["correct"] / d5_pool["val_d3_sys"]["n"]
    for name in d6_pool:
        d6_pool[name]["val_d3_sys"]["acc"] = (
            d6_pool[name]["val_d3_sys"]["correct"] / d6_pool[name]["val_d3_sys"]["n"]
        )
    out["D5"] = d5_pool
    out["D6"] = d6_pool
    return out


def write_calibration_freeze(
    rows: list[dict],
    selected: dict,
    diagnostics: dict,
    invariants: dict,
    wall_clock_s: float,
    wall_clock_start_utc: str,
    wall_clock_end_utc: str,
) -> dict:
    expected = len(ARMS) * TRIALS_PER_ARM * len(CAL_SEEDS)
    if len(rows) != expected:
        raise RuntimeError(f"refusing freeze: expected {expected} calibration rows, found {len(rows)}")
    seeds_seen = sorted({int(r["seed"]) for r in rows})
    if seeds_seen != CAL_SEEDS:
        raise RuntimeError(f"calibration scores contain unexpected seeds: {seeds_seen}")
    if any(s in TEST_SEEDS for s in seeds_seen):
        raise RuntimeError("test seed found in calibration scores")
    budgets = {int(r["budget"]) for r in rows}
    if budgets != {CAL_BUDGET}:
        raise RuntimeError(f"calibration budget is not exclusively {CAL_BUDGET}: {budgets}")

    selected_rows = _selected_rows(rows, selected)
    match_counts = invariants.get("param_counts", {})
    f_count = match_counts.get("F", FROZEN_PARAMS["F"])
    param_rows = {}
    ops_rows = {}
    param_ok = True
    ops_ok = True
    for arm in ARMS:
        count = int(match_counts.get(arm, FROZEN_PARAMS[arm]))
        rel_p = (count - f_count) / f_count
        param_rows[arm] = {
            "count": count,
            "rel_to_F": rel_p,
            "within_1pct": abs(rel_p) <= 0.01,
        }
        if abs(rel_p) > 0.01:
            param_ok = False
        if arm == "B":
            n_mac = count_macs_B()
            e = modelled_energy(n_mac)
            ops_rows[arm] = {
                "n_mac": n_mac,
                "n_read": e["n_read"],
                "n_write": e["n_write"],
                "E_primary_per_item_J": e["E_primary_J"],
                "rel_to_F": (n_mac - FROZEN_MACS[3]) / FROZEN_MACS[3],
                "gated": False,
                "within_5pct": None,
                "exempt_from_ops_rule": True,
                "note": "B MACs are depth-independent; relative figure is vs F at depth 3",
            }
        else:
            n_mac = count_macs_rnn(3)
            e = modelled_energy(n_mac)
            rel_m = (n_mac - FROZEN_MACS[3]) / FROZEN_MACS[3]
            ops_rows[arm] = {
                "n_mac": n_mac,
                "n_read": e["n_read"],
                "n_write": e["n_write"],
                "E_primary_per_item_J": e["E_primary_J"],
                "rel_to_F": rel_m,
                "gated": True,
                "within_5pct": abs(rel_m) <= 0.05,
                "exempt_from_ops_rule": False,
            }
            if abs(rel_m) > 0.05:
                ops_ok = False

    arm_sd = {}
    for arm in ARMS:
        accs = [selected[arm]["per_seed_val_acc"][str(s)] for s in CAL_SEEDS]
        bits = []
        eta = []
        e_item = ops_rows[arm]["E_primary_per_item_J"]
        e_run = e_item * N_VAL
        for a in accs:
            b = N_VAL * delivered_bits_per_item(1.0 - a)
            bits.append(b)
            eta.append((b / e_run) if e_run > 0 else 0.0)
        arm_sd[arm] = {
            "sd_val_acc": sample_sd(accs),
            "mean_val_acc": float(np.mean(accs)),
            "sd_bits_cal_val": sample_sd(bits),
            "sd_eta_cal_val": sample_sd(eta),
            "limitation": "estimated on val_d3_sys (512 items/seed), not held-out depths 4-6",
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
        paired[f"F_minus_{ctrl}"] = {
            "sd_paired_val_acc": sd,
            "mean_paired_val_acc": float(np.mean(diffs)),
            "d_z_if_delta_0_05": d_z_for_0_05,
            "power_n40_alpha025_onesided_for_delta_0_05": power,
            "mde_accuracy_at_protocol_dz_0_55": 0.55 * sd,
            "protocol_n_unchanged": 40,
            "protocol_thresholds_unchanged": True,
        }

    rng_used = []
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
            (12, "world"),
            (14, "heldback_select"),
            (16, "D5"),
            (17, "D6"),
        ):
            rng_used.append(
                {
                    "seed": seed,
                    "tag": tag,
                    "rng_id": rng_id(seed, tag),
                    "purpose": purpose,
                    "instantiated": tag != 4,
                }
            )

    freeze_obj = {
        "protocol_commit": PROTOCOL_COMMIT,
        "protocol_blob": PROTOCOL_BLOB,
        "stage": "calibration_freeze",
        "analysis_plan_reference": (
            "PROTOCOL.md Sections 6-8 at commit "
            f"{PROTOCOL_COMMIT} (blob {PROTOCOL_BLOB})"
        ),
        "pilot_budget": CAL_BUDGET,
        "test_stage_ran": False,
        "heldout_test_items_generated": False,
        "heldout_depth_4_6_generated_on_calibration_seeds": False,
        "tag13_instantiated": False,
        "tag20_instantiated": False,
        "cal_seeds": CAL_SEEDS,
        "test_seeds": TEST_SEEDS,
        "test_seeds_status": "reserved/unused",
        "cal_evals_total": len(rows),
        "cal_evals_distinct": len(ARMS) * TRIALS_PER_ARM,
        "cal_evals_distinct_per_arm": {arm: TRIALS_PER_ARM for arm in ARMS},
        "cal_evals_total_per_arm": {arm: TRIALS_PER_ARM * len(CAL_SEEDS) for arm in ARMS},
        "grid": {"lr": list(LR_GRID), "wd": list(WD_GRID), "n_trials_per_arm": TRIALS_PER_ARM},
        "selection_rule": (
            "mean val_d3_sys accuracy (512 queries/seed, K=8) averaged equally over "
            "calibration seeds 22101-22110; ties take lower lr, then lower wd; "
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
                "per_seed_val_acc": selected[arm]["per_seed_val_acc"],
                "grid": selected[arm]["grid"],
            }
            for arm in ARMS
        },
        "between_seed_sd": arm_sd,
        "paired_sd_and_sensitivity": {
            "protocol_design": {
                "n": 40,
                "d_z": 0.55,
                "alpha_onesided": 0.025,
                "stated_power": 0.90,
                "recomputed_normal_approx_power": paired_power_onesided(0.55, n=40, alpha=0.025),
            },
            "from_calibration_sds": paired,
            "cannot_change_n_or_thresholds": True,
            "limitation": (
                "SDs and this sensitivity check use val_d3_sys accuracy on calibration "
                "seeds 22101-22110. Held-out depths 4-6 were not generated, so these "
                "SDs are not held-out test SDs."
            ),
            "inadequate_sample_would_require_amendment": True,
        },
        "matching_checks": {
            "reference_seed_for_structure": CAL_INVARIANT_SEED,
            "parameters": param_rows,
            "operations": ops_rows,
            "parameter_matching_pass": param_ok,
            "operations_matching_FSTL_pass": ops_ok,
            "B_ops_exempt": True,
            "tuning_trials_per_arm": TRIALS_PER_ARM,
            "training_steps": CAL_BUDGET,
            "identical_data_order": True,
        },
        "diagnostics_D1_D6": diagnostics,
        "invariants_seed22101_pass": bool(invariants.get("pass")),
        "energy_constants": {
            "c_MAC_J": C_MAC,
            "c_read_J": C_READ,
            "c_write_J": C_WRITE,
            "memory_rule": "each counted MAC charged two 32-bit reads and one 32-bit write",
        },
        "hardware_secondary": {
            "status": "NOT RUN",
            "reason": "protocol places interleaved hardware measurement after the confirmatory test sweep; not required for calibration",
        },
        "rng": {
            "STREAM_BASE": STREAM_BASE,
            "formula": "np.random.default_rng(2410000 + seed * 100 + tag)",
            "cal_streams": rng_used,
            "test_seeds_reserved_unused": TEST_SEEDS,
            "heldout_tag_20_never_instantiated": True,
            "pilot_tag_13_never_instantiated_on_calibration_seeds": True,
            "confirmatory_tag_8_never_instantiated": True,
            "hardware_tag_22_never_instantiated": True,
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
        "library_versions": {
            "python": sys.version,
            "numpy": np.__version__,
            "torch": __import__("torch").__version__,
        },
        "code_sha256": {
            "src/pf_j30.py": sha256_file(os.path.join(BASE, "src", "pf_j30.py")),
            "src/analyze.py": sha256_file(os.path.join(BASE, "src", "analyze.py")),
            "PROTOCOL.md": sha256_file(os.path.join(BASE, "PROTOCOL.md")),
        },
        "wall_clock_calibration_s": wall_clock_s,
        "wall_clock_start_utc": wall_clock_start_utc,
        "wall_clock_end_utc": wall_clock_end_utc,
        "limitations": [
            "Between-seed SDs use val_d3_sys, because held-out depths 4-6 were not generated on calibration seeds.",
            "Power/sensitivity is reported only and cannot change n=40 or any threshold.",
            "Diagnostics D1-D6 are reported only and were computed on val_d3_sys at the frozen hyperparameters.",
        ],
    }

    os.makedirs(RES, exist_ok=True)
    for path in (os.path.join(RES, "calibration.json"), os.path.join(BASE, "calibration.json")):
        with open(path, "w") as f:
            json.dump(_jsonable(freeze_obj), f, indent=2)

    grid_path = os.path.join(RES, "calibration_grid.csv")
    with open(grid_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            ["arm", "trial_index", "lr", "wd", "mean_val_d3_sys", "sd_val_d3_sys", "selected"]
        )
        for arm in ARMS:
            for cell in selected[arm]["grid"]:
                is_sel = (
                    hp_key(cell["lr"], cell["wd"])
                    == hp_key(selected[arm]["lr_star"], selected[arm]["wd_star"])
                )
                w.writerow(
                    [
                        arm,
                        cell["trial_index"],
                        cell["lr"],
                        cell["wd"],
                        cell["mean_val_acc"],
                        cell["sd_val_acc"],
                        is_sel,
                    ]
                )

    sel_csv = os.path.join(RES, "calibration_selected_per_seed.csv")
    with open(sel_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["arm", "seed", "lr_star", "wd_star", "val_d3_sys_acc"])
        for arm in ARMS:
            for s in CAL_SEEDS:
                w.writerow(
                    [
                        arm,
                        s,
                        selected[arm]["lr_star"],
                        selected[arm]["wd_star"],
                        selected[arm]["per_seed_val_acc"][str(s)],
                    ]
                )
    return freeze_obj


def run_calibration_stage(workers: int = 4) -> dict:
    if TEST_STAGE_ENABLED:
        raise ForbiddenStage("test stage must remain disabled during calibration")
    enable_calibration_stage()
    assert_protocol_unchanged()
    os.makedirs(RES, exist_ok=True)

    start_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    t_all = time.time()

    print("running calibration structural invariants on seed 22101", flush=True)
    inv = run_calibration_invariants(CAL_INVARIANT_SEED)
    inv_path = os.path.join(RES, "seed22101_invariants.json")
    with open(inv_path, "w") as f:
        json.dump(_jsonable(inv), f, indent=2)
    if not inv["pass"]:
        raise RuntimeError(f"seed-22101 invariants failed: {inv_path}")

    for seed in CAL_SEEDS:
        print(f"preparing calibration train/val data seed={seed} (no tag 13, no tag 20)", flush=True)
        ensure_seed_cache(seed, max_steps=CAL_BUDGET)

    done = load_cal_done_keys()
    jobs = []
    configs = grid_configs()
    for arm in ARMS:
        for t_i, (lr, wd) in enumerate(configs):
            for seed in CAL_SEEDS:
                key = (arm, seed, hp_key(lr, wd))
                if key in done:
                    continue
                jobs.append(
                    {
                        "arm": arm,
                        "seed": seed,
                        "budget": int(CAL_BUDGET),
                        "lr": float(lr),
                        "wd": float(wd),
                        "trial_index": t_i,
                        "ckpt": cal_ckpt_path(arm, seed, lr, wd),
                    }
                )
    print(
        f"calibration jobs remaining: {len(jobs)} (already done {len(done)}; "
        f"target {len(ARMS) * TRIALS_PER_ARM * len(CAL_SEEDS)})",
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
    expected = len(ARMS) * TRIALS_PER_ARM * len(CAL_SEEDS)
    if len(rows) != expected:
        raise RuntimeError(
            f"partial calibration run cannot be used for selection: "
            f"{len(rows)} of {expected} rows present"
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
            f"lr_edge={selected[arm]['lr_edge']} wd_edge={selected[arm]['wd_edge']}",
            flush=True,
        )

    print("computing firewalled diagnostics D1-D6 on val_d3_sys at frozen hyperparameters", flush=True)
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
                    "budget": int(CAL_BUDGET),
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
        json.dump(
            _jsonable({"per_run": diag_rows, "d5_d6_per_seed": d5d6, "pooled": diagnostics}),
            f,
            indent=2,
        )

    wall = time.time() - t_all
    end_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    freeze = write_calibration_freeze(
        rows, selected, diagnostics, inv, wall, start_utc, end_utc
    )
    freeze["wall_clock_training_s"] = train_seconds
    for path in (os.path.join(RES, "calibration.json"), os.path.join(BASE, "calibration.json")):
        with open(path, "w") as f:
            json.dump(_jsonable(freeze), f, indent=2)
    return freeze


PRE_RUN_DEVIATIONS = [
    {
        "id": "pre_run_firewall_probe_rng_22201_tag6",
        "when": "pre-run local firewall probe, before the confirmatory test",
        "detail": (
            "During a local firewall check, --stage test was left enabled and a "
            "pilot-invariant refusal probe called make_rng(22201, 6). That constructed "
            "one in-memory Generator for seed 22201 tag 6. No world, query, candidate "
            "set, training run, held-out item, or confirmatory tag (8, 15, 20, 21, 22) "
            "was generated from it, and nothing was written to results/. Refusal probes "
            "were then switched to assert_seed_allowed so a failed refusal cannot "
            "instantiate an RNG."
        ),
    }
]


CRASH_EXCEPTION_DEVIATION = {
    "kind": "exception",
    "detail": "F unit 27 has zero recurrent fan-in",
}

FANIN_RERUN_DEVIATION = {
    "kind": "pi_option1_fanin_rerun",
    "detail": (
        "The confirmatory test crashed on seed 22204 with RuntimeError "
        "'F unit 27 has zero recurrent fan-in'. The init guard was stricter than "
        "PROTOCOL.md line 84, which draws nonzero W entries with fan-in equal to "
        "the receiving unit's in-degree; a unit with in-degree 0 has no entries to "
        "draw. Jessica Fox chose Option 1 before any tag 20 held-out item was "
        "generated and before any primary endpoint was computed: remove only that "
        "zero recurrent fan-in guard, keep the 197 finished runs, and retrain all "
        "five arms of seed 22204 from scratch. The guard-removal code commit is "
        "recorded as fanin_fix_commit in test_run_info.json."
    ),
}


def collect_execution_deviations(rows: list[dict] | None, hardware: dict | None, exceptions: list | None = None) -> list:
    out = [dict(CRASH_EXCEPTION_DEVIATION), dict(FANIN_RERUN_DEVIATION)]
    if exceptions:
        for exc in exceptions:
            detail = str(exc)
            if detail == CRASH_EXCEPTION_DEVIATION["detail"]:
                continue
            out.append({"kind": "exception", "detail": detail})
    if rows:
        for r in rows:
            diverged = str(r.get("diverged")).lower() in ("true", "1") or r.get("diverged") is True
            held_nf = str(r.get("heldout_nonfinite")).lower() in ("true", "1") or r.get("heldout_nonfinite") is True
            if diverged or held_nf:
                out.append(
                    {
                        "kind": "nonfinite_run",
                        "arm": r.get("arm"),
                        "seed": int(r.get("seed")),
                        "reason": r.get("reason"),
                    }
                )
    if hardware is not None:
        status = hardware.get("status")
        if status in ("NOT MEASURED", "UNRELIABLE"):
            out.append(
                {
                    "kind": "hardware_status",
                    "status": status,
                    "reason": hardware.get("reason"),
                }
            )
    return out


def enable_test_stage() -> None:
    global TEST_STAGE_ENABLED
    if CALIBRATION_STAGE_ENABLED:
        raise ForbiddenStage("calibration stage must be inactive during the confirmatory test")
    TEST_STAGE_ENABLED = True


def disable_test_stage() -> None:
    global TEST_STAGE_ENABLED
    TEST_STAGE_ENABLED = False


def test_ckpt_path(arm: str, seed: int) -> str:
    os.makedirs(CKPT, exist_ok=True)
    return os.path.join(CKPT, f"test_{arm}_seed{seed}_budget{CAL_BUDGET}.pt")


def test_ckpt_meta_path(ckpt_file: str) -> str:
    return ckpt_file + ".meta.json"


def current_code_commit() -> str:
    try:
        import subprocess

        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=BASE, text=True
        ).strip()
    except Exception:
        return "unknown"


def write_test_ckpt_meta(path: str, arm: str, seed: int, lr: float, wd: float, budget: int) -> None:
    meta = {
        "arm": arm,
        "seed": int(seed),
        "lr": float(lr),
        "wd": float(wd),
        "budget": int(budget),
        "code_commit": current_code_commit(),
        "code_sha256_pf_j30": sha256_file(os.path.join(BASE, "src", "pf_j30.py")),
    }
    with open(test_ckpt_meta_path(path), "w") as f:
        json.dump(meta, f, indent=2)


def verify_test_checkpoint(path: str, arm: str, seed: int, lr: float, wd: float, budget: int) -> dict:
    expected = test_ckpt_path(arm, seed)
    if os.path.abspath(path) != os.path.abspath(expected):
        raise RuntimeError(f"checkpoint path mismatch: {path} != {expected}")
    if not os.path.exists(path):
        raise RuntimeError(f"missing checkpoint {path}")
    meta_path = test_ckpt_meta_path(path)
    recorded = {
        "arm": arm,
        "seed": int(seed),
        "lr": float(lr),
        "wd": float(wd),
        "budget": int(budget),
        "code_provenance": "3ac8c16c0787996097abde62c23b2e562633ded6",
        "sidecar_present": False,
    }
    if os.path.exists(meta_path):
        with open(meta_path) as f:
            meta = json.load(f)
        recorded["sidecar_present"] = True
        recorded["code_provenance"] = meta.get("code_commit")
        for key, val in (("arm", arm), ("seed", int(seed)), ("budget", int(budget))):
            if meta.get(key) != val:
                raise RuntimeError(f"checkpoint metadata mismatch {key}: {meta.get(key)} != {val}")
        if abs(float(meta.get("lr")) - float(lr)) > 1e-15 or abs(float(meta.get("wd")) - float(wd)) > 1e-15:
            raise RuntimeError("checkpoint metadata lr/wd mismatch")
    else:
        # Legacy checkpoints from code 3ac8c16 store tensors only; identity is the filename.
        base = os.path.basename(path)
        if base != f"test_{arm}_seed{int(seed)}_budget{int(budget)}.pt":
            raise RuntimeError(f"legacy checkpoint filename mismatch: {base}")
    torch = _require_torch()
    state = torch.load(path, map_location="cpu", weights_only=True)
    expected_keys = {"W1", "b1", "W2", "b2", "W3", "b3"} if arm == "B" else {"U", "W", "b", "Wr", "br"}
    if set(state) != expected_keys:
        raise RuntimeError(f"checkpoint keys {sorted(state)} != {sorted(expected_keys)}")
    for key, tensor in state.items():
        if not torch.isfinite(tensor).all():
            raise RuntimeError(f"checkpoint {path} has nonfinite {key}")
    recorded["sha256"] = sha256_file(path)
    recorded["verified"] = True
    return recorded


def evaluate_loaded_test_checkpoint(arm: str, seed: int, budget: int, lr: float, wd: float, ckpt_file: str) -> dict:
    torch = _require_torch()
    torch.manual_seed(0)
    ensure_seed_cache(seed, max_steps=max(PILOT_BUDGETS))
    blob = load_train_val_cache(seed)
    verified = verify_test_checkpoint(ckpt_file, arm, seed, lr, wd, budget)
    raw, _masks = init_arm_params(seed, arm)
    params, mask_t, _tensors = torch_params_from_raw(torch, arm, raw)
    state = torch.load(ckpt_file, map_location="cpu", weights_only=True)
    for key, value in params.items():
        value.data.copy_(state[key])
    if arm != "B":
        params["W"].data.mul_(mask_t)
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
        "mask_rng_id": (
            rng_id(seed, 2) if arm in ("F", "T") else rng_id(seed, 3) if arm == "S" else None
        ),
        "budget": int(budget),
        "lr": float(lr),
        "wd": float(wd),
        "arm": arm,
        "seed": int(seed),
        "ckpt": ckpt_file,
        "resumed_from_checkpoint": True,
        "checkpoint_verification": verified,
    }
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


def load_frozen_calibration() -> dict:
    """Load frozen per-arm lr/wd from the committed calibration files. No retuning."""
    assert_protocol_unchanged()
    paths = [
        os.path.join(RES, "calibration.json"),
        os.path.join(BASE, "calibration.json"),
    ]
    blobs = []
    for path in paths:
        if not os.path.exists(path):
            raise RuntimeError(f"frozen calibration file missing: {path}")
        with open(path) as f:
            blobs.append(json.load(f))
    freeze = blobs[0]
    other = blobs[1]
    if freeze.get("protocol_blob") != PROTOCOL_BLOB or other.get("protocol_blob") != PROTOCOL_BLOB:
        raise ProtocolDrift("calibration freeze protocol blob does not match frozen PROTOCOL.md")
    if int(freeze.get("pilot_budget", -1)) != int(CAL_BUDGET):
        raise RuntimeError(f"frozen budget {freeze.get('pilot_budget')} != {CAL_BUDGET}")
    selected = {}
    for arm in ARMS:
        a = freeze["selected"][arm]
        b = other["selected"][arm]
        if float(a["lr_star"]) != float(b["lr_star"]) or float(a["wd_star"]) != float(b["wd_star"]):
            raise RuntimeError(f"calibration.json copies disagree on frozen settings for {arm}")
        lr = float(a["lr_star"])
        wd = float(a["wd_star"])
        if lr not in LR_GRID or wd not in WD_GRID:
            raise RuntimeError(f"frozen {arm} lr/wd {(lr, wd)} is outside the committed 15-trial grid")
        selected[arm] = {"lr": lr, "wd": wd, "lr_edge": bool(a.get("lr_edge")), "wd_edge": bool(a.get("wd_edge"))}
    freeze["_selected_hp"] = selected
    freeze["_paths"] = paths
    return freeze


def generate_confirmatory_heldout(seed: int, world: np.ndarray) -> dict:
    """Tag 20. 1,000 queries per depth 4, 5, 6; queries then candidates in drawn order."""
    if not TEST_STAGE_ENABLED:
        raise ForbiddenStage("confirmatory held-out generation requires --stage test")
    if seed not in TEST_SEEDS:
        raise ForbiddenSeed(f"confirmatory held-out generation refused for seed {seed}")
    rng = make_rng(seed, TAG_CONFIRMATORY_HELDOUT)
    queries: list[tuple[int, tuple[int, ...]]] = []
    cand_rows, slots, corrects = [], [], []
    per_depth = {}
    for depth in (4, 5, 6):
        sorted_q = enumerate_queries(depth)
        n_draw = TEST_HELDOUT_COUNTS[depth]
        drawn_idx = rng.choice(len(sorted_q), size=n_draw, replace=False)
        drawn = [sorted_q[int(i)] for i in drawn_idx]
        if len(set(drawn)) != n_draw:
            raise RuntimeError("duplicate confirmatory held-out queries")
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
    packed["rng_id"] = rng_id(seed, TAG_CONFIRMATORY_HELDOUT)
    packed["queries"] = queries
    return packed


def save_test_heldout_cache(seed: int, packed: dict) -> None:
    paths = cache_paths(seed)
    np.savez_compressed(
        paths["test_heldout"],
        u=packed["u"],
        xB=packed["xB"],
        cand=packed["cand"],
        slot=packed["slot"],
        depth=packed["depth"],
        correct=packed["correct"],
        starts=packed["starts"],
        rels=packed["rels"],
        inter=packed["inter"],
    )


def load_test_heldout_cache(seed: int) -> dict:
    paths = cache_paths(seed)
    z = np.load(paths["test_heldout"])
    blob = {k: z[k] for k in z.files}
    blob["n"] = int(blob["slot"].shape[0])
    return blob


def _split_keys_from_cache(blob: dict, prefix: str) -> set:
    keys = set()
    depth = blob[f"{prefix}_depth"]
    starts = blob[f"{prefix}_starts"]
    rels = blob[f"{prefix}_rels"]
    for i in range(int(depth.shape[0])):
        d = int(depth[i])
        keys.add((d, int(starts[i]), tuple(int(r) for r in rels[i, :d])))
    return keys


def ensure_test_heldout_cache(seed: int) -> dict:
    if not TEST_STAGE_ENABLED:
        raise ForbiddenStage("confirmatory held-out cache requires --stage test")
    if seed not in TEST_SEEDS:
        raise ForbiddenSeed(f"confirmatory held-out cache refused for seed {seed}")
    paths = cache_paths(seed)
    if not os.path.exists(paths["test_heldout"]):
        blob = load_train_val_cache(seed)
        packed = generate_confirmatory_heldout(seed, blob["world"])
        train_keys = _split_keys_from_cache(blob, "train")
        val_keys = _split_keys_from_cache(blob, "val")
        held_keys = set(packed["keys"])
        if train_keys & held_keys or val_keys & held_keys:
            raise RuntimeError("confirmatory held-out queries overlap train or val_d3_sys")
        if train_keys & val_keys:
            raise RuntimeError("training and val_d3_sys overlap")
        if len(held_keys) != N_TEST_HELDOUT:
            raise RuntimeError("confirmatory held-out split has duplicates or wrong size")
        if len(train_keys) != N_TRAIN or len(val_keys) != N_VAL:
            raise RuntimeError("train or val_d3_sys split has duplicates or wrong size")
        save_test_heldout_cache(seed, packed)
    return load_test_heldout_cache(seed)


def _zero_test_heldout_block() -> dict:
    out = {
        "heldout_acc": 0.0,
        "heldout_correct": 0,
        "heldout_n": N_TEST_HELDOUT,
        "heldout_bits": 0.0,
        "heldout_n_mac": 0,
        "heldout_E_J": 0.0,
        "heldout_eta": 0.0,
    }
    for d, n in TEST_HELDOUT_COUNTS.items():
        out[f"heldout_d{d}_acc"] = 0.0
        out[f"heldout_d{d}_correct"] = 0
        out[f"heldout_d{d}_n"] = n
    return out


def _heldout_energy(arm: str, held: dict) -> tuple[int, dict]:
    n_mac = 0
    depth = held["depth"]
    for d in (4, 5, 6):
        n = int(np.sum(depth == d))
        n_mac += n * (count_macs_B() if arm == "B" else count_macs_rnn(d))
    return n_mac, modelled_energy(n_mac)


def evaluate_test_heldout_one(arm: str, seed: int, diverged: bool) -> dict:
    torch = _require_torch()
    ensure_seed_cache(seed, max_steps=max(PILOT_BUDGETS))
    held = ensure_test_heldout_cache(seed)
    path = test_ckpt_path(arm, seed)
    n_mac, energy = _heldout_energy(arm, held)
    out = {
        "arm": arm,
        "seed": int(seed),
        "heldout_rng_id": rng_id(seed, TAG_CONFIRMATORY_HELDOUT),
        "nonfinite": False,
        "heldout_n_mac": energy["n_mac"],
        "heldout_E_J": energy["E_primary_J"],
    }
    if diverged or not os.path.exists(path):
        out["nonfinite"] = True
        zero = _zero_test_heldout_block()
        zero["heldout_n_mac"] = energy["n_mac"]
        zero["heldout_E_J"] = energy["E_primary_J"]
        zero["heldout_eta"] = 0.0
        out.update(zero)
        return out
    params, mask_t, raw = load_ckpt_params(torch, arm, seed, CAL_BUDGET, ckpt_file=path)
    metrics = evaluate_arrays(
        torch, arm, params, mask_t, held["u"], held["xB"], held["cand"], held["slot"], held["depth"]
    )
    out["n_params"] = count_params(arm, raw)
    if metrics["nonfinite"]:
        out["nonfinite"] = True
        zero = _zero_test_heldout_block()
        zero["heldout_n_mac"] = energy["n_mac"]
        zero["heldout_E_J"] = energy["E_primary_J"]
        out.update(zero)
        return out
    out["heldout_acc"] = float(metrics["acc"])
    out["heldout_correct"] = int(metrics["correct"])
    out["heldout_n"] = int(metrics["n"])
    err = 1.0 - float(metrics["acc"])
    bits = float(metrics["n"]) * delivered_bits_per_item(err)
    out["heldout_bits"] = bits
    out["heldout_eta"] = (bits / energy["E_primary_J"]) if energy["E_primary_J"] > 0 else 0.0
    for d in (4, 5, 6):
        row = metrics["per_depth"][d]
        out[f"heldout_d{d}_acc"] = float(row["acc"])
        out[f"heldout_d{d}_correct"] = int(row["correct"])
        out[f"heldout_d{d}_n"] = int(row["n"])
    return out


def shortcut_baseline_for_seed(seed: int) -> dict:
    """Answer-frequency shortcut on confirmatory held-out queries; fallback tag 15."""
    blob = load_train_val_cache(seed)
    held = ensure_test_heldout_cache(seed)
    counts = np.zeros(N_ENT, dtype=np.int32)
    for ans in blob["train_correct"]:
        counts[int(ans)] += 1
    preferred = int(np.argmax(counts))  # ties -> lowest entity index
    rng = make_rng(seed, TAG_SHORTCUT)
    held_q = _query_list_from_blob(held["starts"], held["rels"], held["depth"])
    hits = 0
    n = 0
    per_depth = {}
    fallbacks = 0
    for d in (4, 5, 6):
        idx = np.flatnonzero(held["depth"] == d)
        d_hits = 0
        for i in idx:
            cand_list = [int(c) for c in held["cand"][int(i)]]
            if preferred in cand_list:
                pred = preferred
            else:
                slot = int(rng.integers(0, K_ANS))
                pred = cand_list[slot]
                fallbacks += 1
            if pred == int(held["correct"][int(i)]):
                d_hits += 1
                hits += 1
            n += 1
        per_depth[str(d)] = {"correct": d_hits, "n": int(len(idx)), "acc": d_hits / max(1, len(idx))}
    return {
        "seed": int(seed),
        "preferred_entity": preferred,
        "correct": hits,
        "n": n,
        "acc": hits / n,
        "fallbacks": fallbacks,
        "per_depth": per_depth,
        "shortcut_rng_id": rng_id(seed, TAG_SHORTCUT),
        "held_query_order_note": "depths 4,5,6 in drawn order",
        "n_held_queries_listed": len(held_q),
    }


def _rapl_energy_uj_paths() -> list[str]:
    root = "/sys/class/powercap"
    if not os.path.isdir(root):
        return []
    found = []
    for dirpath, _dirnames, filenames in os.walk(root):
        if "energy_uj" in filenames and "intel-rapl" in dirpath:
            # Prefer package domains (name often contains package).
            found.append(os.path.join(dirpath, "energy_uj"))
    return found


def _read_rapl_uj(paths: list[str]) -> int | None:
    total = 0
    try:
        for path in paths:
            with open(path) as f:
                total += int(f.read().strip())
        return total
    except (OSError, ValueError):
        return None


def _cpu_governors() -> list[str]:
    vals = []
    base = "/sys/devices/system/cpu"
    if not os.path.isdir(base):
        return vals
    for name in sorted(os.listdir(base)):
        path = os.path.join(base, name, "cpufreq", "scaling_governor")
        if os.path.exists(path):
            try:
                with open(path) as f:
                    vals.append(f.read().strip())
            except OSError:
                continue
    return vals


def _try_set_performance_governor() -> dict:
    base = "/sys/devices/system/cpu"
    attempted = 0
    succeeded = 0
    if os.path.isdir(base):
        for name in sorted(os.listdir(base)):
            path = os.path.join(base, name, "cpufreq", "scaling_governor")
            if not os.path.exists(path):
                continue
            attempted += 1
            try:
                with open(path, "w") as f:
                    f.write("performance")
                succeeded += 1
            except OSError:
                continue
    return {
        "attempted": attempted,
        "succeeded": succeeded,
        "governors_after": _cpu_governors(),
    }


def _infer_heldout_batches(torch, arm, params, mask_t, held, batch=HW_BATCH) -> None:
    n = int(held["depth"].shape[0])
    with torch.no_grad():
        if arm != "B" and mask_t is not None:
            params["W"].data.mul_(mask_t)
        for d in (4, 5, 6):
            sel = np.flatnonzero(held["depth"] == d)
            for i in range(0, len(sel), batch):
                idx = sel[i : i + batch]
                if arm == "B":
                    xb = torch.from_numpy(np.asarray(held["xB"][idx], dtype=np.float32))
                    _ = mlp_forward(torch, params, xb)
                else:
                    depths_np = held["depth"][idx]
                    u_pad = torch.from_numpy(pad_u_batch(held["u"][idx], depths_np))
                    depths_t = torch.from_numpy(np.asarray(depths_np, dtype=np.int64))
                    _ = rnn_forward_padded(torch, params, u_pad, depths_t, arm)


def measure_hardware_secondary(score_rows: list[dict]) -> dict:
    """Secondary RAPL measurement. Descriptive only; never gates."""
    rapl_paths = _rapl_energy_uj_paths()
    package_paths = []
    for path in rapl_paths:
        name_path = os.path.join(os.path.dirname(path), "name")
        try:
            with open(name_path) as f:
                if "package" in f.read():
                    package_paths.append(path)
        except OSError:
            continue
    paths = package_paths or rapl_paths
    report = {
        "status": "NOT MEASURED",
        "reason": None,
        "never_gates": True,
        "batch": HW_BATCH,
        "repeats": HW_REPEATS,
        "tag22_rng_id": HARDWARE_RNG_ID,
        "tag22_instantiated": False,
        "governor": _try_set_performance_governor(),
        "rapl_paths": paths,
        "per_arm": {},
    }
    if not paths or _read_rapl_uj(paths) is None:
        report["reason"] = "Intel RAPL / AMD equivalent counters unavailable"
        return report

    torch = _require_torch()
    rng = make_rng(HARDWARE_SEED, TAG_HARDWARE)
    report["tag22_instantiated"] = True
    orders = []
    for _rep in range(HW_REPEATS):
        perm = [ARMS[int(i)] for i in rng.permutation(len(ARMS))]
        orders.append(perm)
    report["interleaving_orders"] = orders

    # Load available checkpoints; diverged runs are skipped and reported.
    loaded = {}
    skipped = []
    diverged = {
        (r["arm"], int(r["seed"]))
        for r in score_rows
        if str(r.get("diverged")).lower() in ("true", "1")
    }
    for seed in TEST_SEEDS:
        ensure_test_heldout_cache(seed)
        for arm in ARMS:
            path = test_ckpt_path(arm, seed)
            if (arm, seed) in diverged or not os.path.exists(path):
                skipped.append({"arm": arm, "seed": seed})
                continue
            params, mask_t, _raw = load_ckpt_params(torch, arm, seed, CAL_BUDGET, ckpt_file=path)
            loaded[(arm, seed)] = (params, mask_t)

    idle_uj = []
    per_arm_uj = {arm: [] for arm in ARMS}
    for rep, order in enumerate(orders):
        t_idle0 = time.time()
        e0 = _read_rapl_uj(paths)
        time.sleep(0.25)
        e1 = _read_rapl_uj(paths)
        idle_dt = max(1e-9, time.time() - t_idle0)
        idle_rate = ((e1 - e0) / idle_dt) if (e0 is not None and e1 is not None and e1 >= e0) else 0.0
        idle_uj.append({"repeat": rep, "delta_uj": None if e0 is None or e1 is None else int(e1 - e0), "seconds": idle_dt})

        for arm in order:
            e_start = _read_rapl_uj(paths)
            t0 = time.time()
            for seed in TEST_SEEDS:
                if (arm, seed) not in loaded:
                    continue
                params, mask_t = loaded[(arm, seed)]
                held = load_test_heldout_cache(seed)
                _infer_heldout_batches(torch, arm, params, mask_t, held, batch=HW_BATCH)
            dt = max(1e-9, time.time() - t0)
            e_end = _read_rapl_uj(paths)
            if e_start is None or e_end is None or e_end < e_start:
                report["status"] = "NOT MEASURED"
                report["reason"] = "RAPL counter read failed or wrapped during measurement"
                report["idle"] = idle_uj
                report["skipped_diverged_or_missing"] = skipped
                return report
            raw = float(e_end - e_start)
            net = max(0.0, raw - idle_rate * dt)
            per_arm_uj[arm].append({"repeat": rep, "raw_uj": raw, "idle_subtracted_uj": net, "seconds": dt})

    per_arm = {}
    unreliable = False
    for arm in ARMS:
        vals = [row["idle_subtracted_uj"] for row in per_arm_uj[arm]]
        med = float(np.median(vals)) if vals else 0.0
        variation = ((max(vals) - min(vals)) / med) if med > 0 else None
        if variation is not None and variation > 0.10:
            unreliable = True
        per_arm[arm] = {
            "repeats": per_arm_uj[arm],
            "median_idle_subtracted_uj": med,
            "variation": variation,
        }
    report["idle"] = idle_uj
    report["per_arm"] = per_arm
    report["skipped_diverged_or_missing"] = skipped
    report["status"] = "UNRELIABLE" if unreliable else "RELIABLE"
    report["reason"] = "repeat variation > 10%" if unreliable else None
    report["unit"] = "microjoules; descriptive only; distinct from modelled joules"
    return report


TEST_SCORE_FIELDS = SCORE_FIELDS + [
    "heldout_acc",
    "heldout_correct",
    "heldout_n",
    "heldout_bits",
    "heldout_eta",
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
    "heldout_rng_id",
    "heldout_nonfinite",
]


def test_scores_csv_path() -> str:
    os.makedirs(RES, exist_ok=True)
    return os.path.join(RES, "test_scores.csv")


def load_test_score_rows() -> list[dict]:
    path = test_scores_csv_path()
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def write_test_score_rows(rows: list[dict]) -> None:
    path = test_scores_csv_path()
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=TEST_SCORE_FIELDS)
        w.writeheader()
        for r in sorted(rows, key=lambda x: (x["arm"], int(x["seed"]))):
            w.writerow({k: r.get(k, "") for k in TEST_SCORE_FIELDS})


def _test_train_worker(job: dict) -> dict:
    enable_test_stage()
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    seed = int(job["seed"])
    ckpt = job["ckpt"]
    if seed != 22204 and os.path.exists(ckpt):
        result = evaluate_loaded_test_checkpoint(
            job["arm"], seed, job["budget"], job["lr"], job["wd"], ckpt
        )
        result["resume_action"] = "loaded"
        return result
    result = train_one(
        job["arm"],
        job["seed"],
        job["budget"],
        job["lr"],
        job["wd"],
        ckpt_file=ckpt,
    )
    result["resume_action"] = "retrained"
    result["resumed_from_checkpoint"] = False
    return result


def _test_heldout_worker(job: dict) -> dict:
    enable_test_stage()
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    return evaluate_test_heldout_one(job["arm"], job["seed"], job["diverged"])


def _test_diag_worker(job: dict) -> dict:
    enable_test_stage()
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    held = load_test_heldout_cache(job["seed"])
    return diagnostics_one(
        job["arm"],
        job["seed"],
        job["budget"],
        include_heldout=True,
        ckpt_file=job["ckpt"],
        heldout_blob=held,
    )


def run_test_firewall_checks() -> dict:
    """Refusal checks that must not instantiate test-seed or confirmatory-tag RNGs."""
    report = {"checks": {}, "pass": True}

    def record(name, ok, detail=None):
        report["checks"][name] = {"ok": bool(ok), "detail": detail}
        if not ok:
            report["pass"] = False

    refused = []
    for s in CAL_SEEDS:
        for tag in (6, 7, 8, 13, 15, 20, 22):
            try:
                assert_seed_allowed(s, tag)
                refused.append(False)
            except ForbiddenSeed:
                refused.append(True)
    for s in PILOT_SEEDS:
        try:
            assert_seed_allowed(s, 6)
            refused.append(False)
        except ForbiddenSeed:
            refused.append(True)
    for tag in (4, 7, 13, 18, 19, 21, 23, 99):
        try:
            assert_seed_allowed(22201, tag)
            refused.append(False)
        except ForbiddenSeed:
            refused.append(True)
    try:
        assert_seed_allowed(22202, 22)
        refused.append(False)
    except ForbiddenSeed:
        refused.append(True)
    record("forbidden_test_stage_seeds_and_tags_refused", all(refused), {"n": len(refused)})

    allowed = []
    for tag in sorted(TEST_TAGS_ALWAYS):
        try:
            assert_seed_allowed(22201, tag)
            allowed.append(True)
        except ForbiddenSeed:
            allowed.append(False)
    try:
        assert_seed_allowed(BOOTSTRAP_SEED, TAG_BOOTSTRAP)
        allowed.append(True)
    except ForbiddenSeed:
        allowed.append(False)
    try:
        assert_seed_allowed(HARDWARE_SEED, TAG_HARDWARE)
        allowed.append(True)
    except ForbiddenSeed:
        allowed.append(False)
    record("declared_test_tags_allowed_without_instantiating", all(allowed), {"n": len(allowed)})
    record("bootstrap_rng_id", rng_id(BOOTSTRAP_SEED, TAG_BOOTSTRAP) == BOOTSTRAP_RNG_ID, BOOTSTRAP_RNG_ID)
    record("hardware_rng_id", rng_id(HARDWARE_SEED, TAG_HARDWARE) == HARDWARE_RNG_ID, HARDWARE_RNG_ID)
    return report


def run_test_stage(workers: int = 4) -> dict:
    if CALIBRATION_STAGE_ENABLED:
        raise ForbiddenStage("disable the calibrate stage before --stage test")
    enable_test_stage()
    try:
        return _run_test_stage_body(workers)
    except Exception as exc:
        os.makedirs(RES, exist_ok=True)
        path = os.path.join(RES, "test_run_info.json")
        meta = {}
        if os.path.exists(path):
            try:
                with open(path) as f:
                    meta = json.load(f)
            except (OSError, json.JSONDecodeError):
                meta = {}
        meta["stage"] = "confirmatory_test"
        meta["deviations"] = list(PRE_RUN_DEVIATIONS)
        exec_dev = list(meta.get("execution_deviations") or [])
        if not any(e.get("kind") == "exception" and e.get("detail") == CRASH_EXCEPTION_DEVIATION["detail"] for e in exec_dev):
            exec_dev.insert(0, dict(CRASH_EXCEPTION_DEVIATION))
        if not any(e.get("kind") == FANIN_RERUN_DEVIATION["kind"] for e in exec_dev):
            exec_dev.append(dict(FANIN_RERUN_DEVIATION))
        detail = str(exc)
        if detail != CRASH_EXCEPTION_DEVIATION["detail"]:
            exec_dev.append({"kind": "exception", "detail": detail})
        meta["execution_deviations"] = exec_dev
        meta["fanin_fix_commit"] = current_code_commit()
        with open(path, "w") as f:
            json.dump(_jsonable(meta), f, indent=2)
        raise


def _run_test_stage_body(workers: int = 4) -> dict:
    assert_protocol_unchanged()
    freeze = load_frozen_calibration()
    selected = freeze["_selected_hp"]
    os.makedirs(RES, exist_ok=True)

    fw = run_test_firewall_checks()
    if not fw["pass"]:
        raise RuntimeError(f"test-stage firewall checks failed: {fw}")

    start_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    t_all = time.time()

    pre_rerun_22204 = {}
    for arm in ("L", "B"):
        path = test_ckpt_path(arm, 22204)
        pre_rerun_22204[arm] = {
            "path": path,
            "existed": os.path.exists(path),
            "sha256": sha256_file(path) if os.path.exists(path) else None,
        }

    for seed in TEST_SEEDS:
        print(f"preparing confirmatory train/val data seed={seed} (tag 8; no tag 20 yet)", flush=True)
        ensure_seed_cache(seed, max_steps=max(PILOT_BUDGETS))

    jobs = []
    for arm in ARMS:
        lr = selected[arm]["lr"]
        wd = selected[arm]["wd"]
        for seed in TEST_SEEDS:
            jobs.append(
                {
                    "arm": arm,
                    "seed": seed,
                    "budget": int(CAL_BUDGET),
                    "lr": float(lr),
                    "wd": float(wd),
                    "ckpt": test_ckpt_path(arm, seed),
                }
            )
    print(
        f"confirmatory training jobs: {len(jobs)} "
        f"(5 arms x 40 seeds; frozen budget {CAL_BUDGET})",
        flush=True,
    )
    t0 = time.time()
    train_rows = []
    n_done = 0
    if workers <= 1:
        for job in jobs:
            result = _test_train_worker(job)
            train_rows.append(result)
            n_done += 1
            print(
                f"[{n_done}/{len(jobs)}] {result['arm']} seed={result['seed']} "
                f"val={result.get('val_acc')} ok={result.get('ok')} {result.get('seconds', 0):.1f}s",
                flush=True,
            )
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(_test_train_worker, job): job for job in jobs}
            for fut in as_completed(futs):
                result = fut.result()
                train_rows.append(result)
                n_done += 1
                print(
                    f"[{n_done}/{len(jobs)}] {result['arm']} seed={result['seed']} "
                    f"val={result.get('val_acc')} ok={result.get('ok')} {result.get('seconds', 0):.1f}s "
                    f"elapsed={time.time()-t0:.0f}s",
                    flush=True,
                )
    train_seconds = time.time() - t0
    print(f"confirmatory training finished in {train_seconds:.1f}s", flush=True)

    if len(train_rows) != len(ARMS) * len(TEST_SEEDS):
        raise RuntimeError(f"expected 200 training rows, got {len(train_rows)}")
    resume_loaded = [
        {"arm": r["arm"], "seed": int(r["seed"]), "sha256": (r.get("checkpoint_verification") or {}).get("sha256")}
        for r in train_rows
        if r.get("resume_action") == "loaded"
    ]
    resume_retrained = [
        {"arm": r["arm"], "seed": int(r["seed"])}
        for r in train_rows
        if r.get("resume_action") == "retrained"
    ]
    post_rerun_22204 = {}
    for arm in ARMS:
        path = test_ckpt_path(arm, 22204)
        post_rerun_22204[arm] = sha256_file(path) if os.path.exists(path) else None
    seed22204_reproduction = {}
    for arm in ("L", "B"):
        before = pre_rerun_22204[arm]["sha256"]
        after = post_rerun_22204.get(arm)
        seed22204_reproduction[arm] = {
            "before_sha256": before,
            "after_sha256": after,
            "bit_identical": bool(before is not None and after is not None and before == after),
            "reported_only": True,
        }

    print("generating confirmatory held-out queries with tag 20", flush=True)
    t_h = time.time()
    for seed in TEST_SEEDS:
        ensure_test_heldout_cache(seed)
    held_jobs = []
    diverged_keys = {
        (r["arm"], int(r["seed"]))
        for r in train_rows
        if str(r.get("diverged")).lower() in ("true", "1") or r.get("diverged") is True
    }
    for arm in ARMS:
        for seed in TEST_SEEDS:
            held_jobs.append({"arm": arm, "seed": seed, "diverged": (arm, seed) in diverged_keys})
    held_rows = []
    if workers <= 1:
        for job in held_jobs:
            held_rows.append(_test_heldout_worker(job))
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(_test_heldout_worker, job): job for job in held_jobs}
            for fut in as_completed(futs):
                held_rows.append(fut.result())
    held_by_key = {(r["arm"], int(r["seed"])): r for r in held_rows}
    merged = []
    for r in train_rows:
        key = (r["arm"], int(r["seed"]))
        h = held_by_key[key]
        row = dict(r)
        if h.get("nonfinite") and str(row.get("diverged")).lower() not in ("true", "1"):
            row["ok"] = False
            row["diverged"] = True
            row["reason"] = row.get("reason") or "nonfinite_heldout_logits"
            row.update(_zero_eval_block())
        for field in TEST_SCORE_FIELDS:
            if field in h:
                row[field] = h[field]
        row["heldout_nonfinite"] = bool(h.get("nonfinite"))
        merged.append(row)
    write_test_score_rows(merged)
    print(f"held-out evaluation finished in {time.time()-t_h:.1f}s", flush=True)

    print("computing answer-frequency shortcut baseline (tag 15)", flush=True)
    shortcut_rows = [shortcut_baseline_for_seed(seed) for seed in TEST_SEEDS]
    with open(os.path.join(RES, "test_shortcut.json"), "w") as f:
        json.dump(_jsonable(shortcut_rows), f, indent=2)

    print("computing firewalled diagnostics D1-D6", flush=True)
    t2 = time.time()
    diag_jobs = []
    for arm in ARMS:
        for seed in TEST_SEEDS:
            diag_jobs.append(
                {
                    "arm": arm,
                    "seed": seed,
                    "budget": int(CAL_BUDGET),
                    "ckpt": test_ckpt_path(arm, seed),
                }
            )
    diag_rows = []
    if workers <= 1:
        for job in diag_jobs:
            diag_rows.append(_test_diag_worker(job))
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(_test_diag_worker, job): job for job in diag_jobs}
            for fut in as_completed(futs):
                diag_rows.append(fut.result())
    d5d6 = []
    for seed in TEST_SEEDS:
        d5d6.append(
            compute_d5_d6_for_seed(seed, include_heldout=True, heldout_blob=load_test_heldout_cache(seed))
        )
    print(f"diagnostics finished in {time.time()-t2:.1f}s", flush=True)
    with open(os.path.join(RES, "test_diagnostics.json"), "w") as f:
        json.dump(_jsonable({"per_run": diag_rows, "d5_d6_per_seed": d5d6}), f, indent=2)

    print("secondary hardware measurement (descriptive only)", flush=True)
    t3 = time.time()
    hardware = measure_hardware_secondary(merged)
    hardware["seconds"] = time.time() - t3
    with open(os.path.join(RES, "test_hardware.json"), "w") as f:
        json.dump(_jsonable(hardware), f, indent=2)

    wall = time.time() - t_all
    end_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    run_meta = {
        "stage": "confirmatory_test",
        "protocol_commit": PROTOCOL_COMMIT,
        "protocol_blob": PROTOCOL_BLOB,
        "protocol_blob_verified": git_blob_sha1(os.path.join(BASE, "PROTOCOL.md")),
        "budget": CAL_BUDGET,
        "frozen_hyperparameters": selected,
        "test_seeds": TEST_SEEDS,
        "n_train_runs": len(merged),
        "firewall": fw,
        "hardware_status": hardware.get("status"),
        "wall_clock_training_s": train_seconds,
        "wall_clock_total_s": wall,
        "wall_clock_start_utc": start_utc,
        "wall_clock_end_utc": end_utc,
        "workers": workers,
        "code_sha256": {
            "src/pf_j30.py": sha256_file(os.path.join(BASE, "src", "pf_j30.py")),
            "src/analyze.py": sha256_file(os.path.join(BASE, "src", "analyze.py")),
            "PROTOCOL.md": sha256_file(os.path.join(BASE, "PROTOCOL.md")),
        },
        "calibration_freeze_code_sha256": freeze.get("code_sha256"),
        "STREAM_BASE": STREAM_BASE,
        "deviations": list(PRE_RUN_DEVIATIONS),
        "execution_deviations": collect_execution_deviations(merged, hardware),
        "fanin_fix_commit": current_code_commit(),
        "resume": {
            "loaded": resume_loaded,
            "retrained": resume_retrained,
            "n_loaded": len(resume_loaded),
            "n_retrained": len(resume_retrained),
            "seed_22204_pre_rerun_sha256": pre_rerun_22204,
            "seed_22204_post_rerun_sha256": post_rerun_22204,
            "seed_22204_L_B_reproduction_reported_only": seed22204_reproduction,
        },
    }
    with open(os.path.join(RES, "test_run_info.json"), "w") as f:
        json.dump(_jsonable(run_meta), f, indent=2)

    src_dir = os.path.join(BASE, "src")
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
    import analyze as analyze_mod

    summary = analyze_mod.write_test_summary()
    summary["run_meta"] = run_meta
    summary["deviations"] = list(PRE_RUN_DEVIATIONS)
    summary["execution_deviations"] = list(run_meta["execution_deviations"])
    with open(os.path.join(RES, "test.json"), "w") as f:
        json.dump(_jsonable(summary), f, indent=2)
    with open(os.path.join(RES, "test_summary.json"), "w") as f:
        json.dump(_jsonable(summary), f, indent=2)
    return summary


def main(argv=None):
    p = argparse.ArgumentParser(description="PF-J30 implementation")
    p.add_argument(
        "--stage",
        choices=("invariants", "pilot", "calibrate", "test"),
        default="pilot",
    )
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args(argv)
    if args.stage == "calibrate":
        freeze = run_calibration_stage(workers=max(1, args.workers))
        print(
            json.dumps(
                {
                    arm: {
                        "lr": freeze["selected"][arm]["lr_star"],
                        "wd": freeze["selected"][arm]["wd_star"],
                        "mean_val_d3_sys": freeze["selected"][arm]["mean_val_acc"],
                        "lr_edge": freeze["selected"][arm]["lr_edge"],
                        "wd_edge": freeze["selected"][arm]["wd_edge"],
                    }
                    for arm in ARMS
                },
                indent=2,
            )
        )
        return
    if args.stage == "test":
        summary = run_test_stage(workers=max(1, args.workers))
        print(
            json.dumps(
                {
                    "verdict": summary.get("verdict"),
                    "FR0": summary.get("FR0", {}).get("pass"),
                    "kill_switch": summary.get("kill_switch"),
                },
                indent=2,
            )
        )
        return
    if args.stage == "invariants":
        inv = run_invariants()
        os.makedirs(RES, exist_ok=True)
        path = os.path.join(RES, "seed22001_invariants.json")
        with open(path, "w") as f:
            json.dump(_jsonable(inv), f, indent=2)
        print(json.dumps({"pass": inv["pass"], "path": path}, indent=2))
        if not inv["pass"]:
            sys.exit(1)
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
