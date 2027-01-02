# PF-J32 Seed & STREAM_BASE Collision Check

**Checked against:** `origin/main` commit `6260184386017925bf27b35c3cbba02361de1a2c` (all `348` tracked pre-pilot files) plus `git diff --name-only 6260184 00572514` confirming that `00572514e68d7d539b32493ab65e5f4d0d479260` (`358` tracked files) modified only `pf-j31-locality-vs-flow/README.md` and added `10` files under `pf-j31-locality-vs-flow/results/` (excluded under the PF-J31 pilot firewall; no new study or seed range was added).  
**Date:** 1 January 2027  
**Result:** **PASS — ZERO COLLISION.**

---

## 1. PF-J32 Proposed Fresh Ranges

- **`STREAM_BASE`:** `2610000`
- **RNG formula:** `np.random.default_rng(2610000 + seed * 100 + tag)`, `1 <= tag <= 99`
- **Pilot seeds (`5`):** `24001, 24002, 24003, 24004, 24005`
- **Calibration seeds (`10`):** `24101, 24102, 24103, 24104, 24105, 24106, 24107, 24108, 24109, 24110`
- **Confirmatory test seeds (`50`):** `24201, 24202, 24203, 24204, 24205, 24206, 24207, 24208, 24209, 24210, 24211, 24212, 24213, 24214, 24215, 24216, 24217, 24218, 24219, 24220, 24221, 24222, 24223, 24224, 24225, 24226, 24227, 24228, 24229, 24230, 24231, 24232, 24233, 24234, 24235, 24236, 24237, 24238, 24239, 24240, 24241, 24242, 24243, 24244, 24245, 24246, 24247, 24248, 24249, 24250`
- **Full RNG ID envelope:** `5,010,101 .. 5,035,099`
  - Bootstrap RNG ID (`seed = 24101, tag = 21`): `5,020,121`
  - Hardware interleaving RNG ID (`seed = 24201, tag = 22`): `5,030,122`

---

## 2. Historical Inventory Across the Entire Repository (`6260184` / `00572514`)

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
| `pf-j31-locality-vs-flow` | `2510000` | `23001–23005` (pilot failed floor), `23101–23110` (untouched), `23201–23250` (untouched) |
| **`pf-j32-locality-vs-flow-redesign` (NEW)** | **`2610000`** | **`24001–24005`, `24101–24110`, `24201–24250`** |

---

## 3. Exact `git grep` Verification on `6260184`

1. **`STREAM_BASE = 2610000`:**
   - Command: `git grep -n -P '(?<![0-9.])2610000(?![0-9])' 6260184`
   - Matches: **`0`**.
2. **RNG ID envelope `5010101 .. 5035099`:**
   - Command: `git grep -n -P '(?<![0-9.])50[123][0-9]{4}(?![0-9])' 6260184`
   - Matches: **`0`**.
3. **Seed integers `24001–24250`:**
   - Command: `git grep -n -P '(?<![0-9.])24[012][0-9]{2}(?![0-9])' 6260184`
   - Matches: **`9`**, every one of which is an unrelated floating-point `η` (`Bits/E`) metric value on three PF-J30 test seeds (`22205`, `22209`, `22238`, arm `F`) in `pf-j30-compositional-fixed-world/results/` (`24167.093145569645` and `24091.549451174633` across `test.json`, `test_summary.json`, and `test_scores.csv`).
   - Seed collisions: **`0`**.

**Conclusion:** PF-J32's `STREAM_BASE = 2610000`, seed ranges `24001–24005`, `24101–24110`, `24201–24250`, and RNG envelope `5,010,101 .. 5,035,099` are 100% fresh and strictly disjoint from every prior study in the repository (including all PF-J31 declared seeds and RNG envelope `4,810,101 .. 4,835,099`).
