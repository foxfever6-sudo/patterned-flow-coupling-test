# PF-J31 Seed & STREAM_BASE Collision Check

**Checked against:** `origin/main` commit `b76049d58d386896cf014e712636fc2b2cf7315e` (read-only `git ls-tree` and `git grep` across all `343` tracked files).  
**Date:** 1 January 2027  
**Result:** **PASS — ZERO COLLISION.**

---

## 1. PF-J31 Proposed Fresh Ranges

- **`STREAM_BASE`:** `2510000`
- **RNG formula:** `np.random.default_rng(2510000 + seed * 100 + tag)`, `1 <= tag <= 99`
- **Pilot seeds (`5`):** `23001, 23002, 23003, 23004, 23005`
- **Calibration seeds (`10`):** `23101, 23102, 23103, 23104, 23105, 23106, 23107, 23108, 23109, 23110`
- **Confirmatory test seeds (`50`):** `23201, 23202, 23203, 23204, 23205, 23206, 23207, 23208, 23209, 23210, 23211, 23212, 23213, 23214, 23215, 23216, 23217, 23218, 23219, 23220, 23221, 23222, 23223, 23224, 23225, 23226, 23227, 23228, 23229, 23230, 23231, 23232, 23233, 23234, 23235, 23236, 23237, 23238, 23239, 23240, 23241, 23242, 23243, 23244, 23245, 23246, 23247, 23248, 23249, 23250`
- **Full RNG ID envelope:** `4,810,101 .. 4,835,099`
  - Bootstrap RNG ID (`seed = 23101, tag = 21`): `4,820,121`
  - Hardware interleaving RNG ID (`seed = 23201, tag = 22`): `4,830,122`

---

## 2. Historical Inventory Across the Entire Repository (`b76049d`)

Every `STREAM_BASE` and seed range declared in the repository (scanned across all `.md`, `.py`, and `.json` files):

| Study Folder | `STREAM_BASE` | Declared Seed Ranges |
|---|---|---|
| `pf-j6-gated-kalman` | — | `1001–1040` |
| `pf-j7-adaptive-noise` | — | `1101–1110`, `1201–1240` |
| `pf-j8-unclamped-adaptive` | — | `1301–1340`, `1401–1410`, `1501–1540` |
| `pf-j9-cross-class-scalenorm` | — | `1701–1710`, `1801–1840` |
| `pf-j10-floor1-adaptive` | — | `1901–1910`, `2001–2040`, `2801–2840` |
| `pf-j11-gated-floor1` | `510000` | `2101–2110`, `2201–2240`, `3201–3240` |
| `pf-j12-multidim-nondelay` | `610000` | `3501–3510`, `3601–3640`, `4601–4640` |
| `pf-j13-drift-vs-noise` | `710000` | `5101–5110`, `5201–5240` |
| `pf-j14-asymmetric-decoupled` | `810000` | `6101–6110`, `6201–6240` |
| `pf-j15-harmonic-resonance` | `910000` | `7101–7110`, `7201–7240` |
| `pf-j16-hybrid-spectrum` | `1010000` | `8101–8110`, `8201–8240` |
| `pf-j17-unrotated-tanh-hybrid` | `1110000` | `9101–9110`, `9201–9240` |
| `pf-j18-regime-switching` | `1210000` | `10101–10110`, `10201–10240` |
| `pf-j19-retention-ablation` | `1310000` | `11101–11110`, `11201–11240` |
| `pf-j20-spiking-wider` | `1410000` | `12101–12110`, `12201–12240` |
| `pf-j21-carrier-length-scale` | `1510000` | `13101–13110`, `13201–13240` |
| `pf-j22-hysteresis` | `1610000` | `14201–14240` |
| `pf-j23-hysteresis-retest` | `1710000` | `15201–15240` |
| `pf-j24-equations-network` | `1810000` | `16101–16110`, `16201–16240` |
| `pf-j25-carrier-parity-break` | `1910000` | `17101–17110`, `17201–17240` |
| `pf-j26-hedge-matched-tuning` | `2010000` | `18101–18110`, `18201–18240` |
| `pf-j27-larger-n-arranged-current` | `2110000` | `19101–19110`, `19201–19240` |
| `pf-j28-flow-reasoning-energy` | `2210000` | `20101–20110`, `20201–20240` (test sealed) |
| `pf-j29-learnable-fixed-world` | `2310000` | `21001–21005`, `21101–21110` (sealed), `21201–21240` (sealed) |
| `pf-j30-compositional-fixed-world` | `2410000` | `22001–22005`, `22101–22110`, `22201–22240` |
| **`pf-j31-locality-vs-flow` (NEW)** | **`2510000`** | **`23001–23005`, `23101–23110`, `23201–23250`** |

---

## 3. Exact `git grep` Verification on `b76049d`

1. **`STREAM_BASE = 2510000`:**
   - Command: `git grep -n -P '(?<![0-9.])2510000(?![0-9])' b76049d58d386896cf014e712636fc2b2cf7315e`
   - Matches: **`0`**.
2. **RNG ID envelope `4810101 .. 4835099`:**
   - Command: `git grep -n -P '(?<![0-9.])48[123][0-9]{4}(?![0-9])' b76049d58d386896cf014e712636fc2b2cf7315e`
   - Matches: **`0`**.
3. **Seed integers `23001–23250`:**
   - Command: `git grep -n -P '(?<![0-9.])23[012][0-9]{2}(?![0-9])' b76049d58d386896cf014e712636fc2b2cf7315e`
   - Matches: **`8`**, every one of which is an unrelated metric value in PF-J30 result files (not a seed):
     - `test.json:1701` & `test_summary.json:1701`: `"correct": 23204` (pooled correct count).
     - `test.json:3739`, `test_summary.json:3739`, `test_scores.csv:106`: `23118.511910774632` (metric value on seed `22225`, arm `L`).
     - `test.json:3742`, `test_summary.json:3742`, `test_scores.csv:109`: `23267.115887908076` (metric value on seed `22228`, arm `L`).
   - Seed collisions: **`0`**.

**Conclusion:** PF-J31's `STREAM_BASE = 2510000`, seed ranges `23001–23005`, `23101–23110`, `23201–23250`, and RNG envelope `4,810,101 .. 4,835,099` are 100% fresh and strictly disjoint from every prior study in the repository.
