> Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.

# COMPUTE_PLAN — FareWedgePlay (`orch`, Hard 8-Core Cap)

Follows `Meta/COMPUTE_POLICY.md` and the hard 8-core ceiling for `FareWedgePlay`.

## 1. Resource Envelope on `orch` (`AMD Ryzen 5 3600` · 6C/12T · 62 GB RAM · 460 GB NVMe)

| Resource | Hard Limit | Rationale |
|---|---:|---|
| **CPU threads** | **`8` of `12` max** | `compute_runner.MAX_THREADS = 8`; sets `OMP/OPENBLAS/MKL/NUMBA/VECLIB/NUMEXPR_NUM_THREADS=8` and DuckDB `PRAGMA threads=8;`, leaving **4 threads** free for SSH, FrontDoor, scheduled cron/backups, and peer jobs. |
| **Scheduling priority** | `nice -n 5`, `ionice -c 2 -n 4` | Responsive host without starving system services. |
| **RAM ceiling** | **`36.0 GB` max** | Enforces `MemAvailable >= 12.0 GB` before heavy runs. |
| **NVMe disk floor** | **`>= 50.0 GB` free** | Keeps total footprint in `data/` **`<= 14.0 GB`** by streaming/aggregating monthly Parquets via DuckDB/PyArrow rather than retaining 80 raw months simultaneously. |
| **Backup blackout** | `05:00–06:00` local time | Avoids heavy disk writes during `snapshot.py` (`05:30`), `pages_index.py` (`05:50`), and `backup.sh` (`02:30`). |

## 2. Coordination with `compute_yield.py`, `quiet`, and `sweep`

- **Read-only `quiet` check:** Check `.local/bin/quiet status` before heavy runs (`compute_runner.read_quiet_status()`). Never override or end another project's lock.
- **Priority-1 claim:** Wrap foreground heavy scripts in `compute_runner.priority_compute(reason, ttl_min=..., threads=8)` so claims release cleanly in `finally:`.
- **Long sweeps (`G1–G4`):**
  - Background (idle cores): `sweep add main/sweeps/<file>.py --project FareWedgePlay --priority 2`
  - On-demand (hard 8-core cap): `sweep now main/sweeps/<file>.py --cores 8`

## 3. Optional Hugging Face ZeroGPU Burst Architecture (`"GPU Discovers, 8-Core CPU Proves"`)

- Shared coordinator: `main/src/zerogpu_client.py` (reads **all five** SQLite ledgers in `?mode=ro`: `TeraBharatDistill`, `StudioVisual`, `PillarTwoPlay`, `SignalCapPlay`, and `FareWedgePlay`).
- Shared lock: `tbdata/distill/zerogpu/worker.lock` (`LOCK_EX | LOCK_NB`).
- Rolling 24h combined cap: **`2160 s`**, reserve floor **`>= 240 s`** untouched; `overquotaUsed != 0` strictly blocks bursts.
- ZeroGPU is strictly optional; every candidate equilibrium must be re-verified locally on `orch` CPU (`<= 8` threads) in float64 arithmetic.
