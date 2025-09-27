# Error-Map Scheduler (EMS) — Implementation Kit (v0.1)

This document is the single-source reference for implementing **Error-Map Scheduling**: data model, core algorithms, K8s integration, cost model, and workload emitters. It mirrors and expands what's in this repo (CRDs, Python PoC, Helm skeleton).

## 1) Concept in one sentence
Attach **ErrorMaps** to every artifact and recompute only the **minimal upstream cover** of **hot** granules, packed under **energy/latency** budgets.

## 2) Core contracts
- **ErrorMap** (granule-level telemetry): `{artifactId, metric, granules[{id, err, confidence, timestamp, deps[]}]}`
- **LineageSpec** (DAG): edges `{from, to, transform, granularityMap, cost{joules, ms}}`
- **ReplayTask** (unit of work): `{targetGranule, inputArtifact, command[], resourceProfile{cpu_m,gpu_pct,joules_est,latency_ms_p95}, dvfsHint}`

## 3) Scheduler loop (minimal version)
1. Build hotspots `H = { g | err(g)*conf(g) > θ }`.
2. Compute **minimal_upstream_cover(H, lineage)** via greedy set-cover (coarse-first).
3. **budgeted_pack(C, power_cap, latency_slo)** by gain/(J+λ·ms).
4. Emit `ReplayTask`s with DVFS hint (`eco|normal|boost`) and QoS.

> See `scheduler/py/scheduler.py` for a runnable toy.

## 4) Cost model (reference)
- Per-type base cost: joules & ms (e.g., ml-tile, sql-partition, video-gop, search-seg, gis-tile).
- DVFS scaling: `eco: (×0.7J, ×1.3ms)`, `boost: (×1.2J, ×0.7ms)`.
- Gain: `err * conf * impact`, where *impact* ≈ number/area of descendants.

## 5) Kubernetes
- CRDs in `crds/`: ErrorMap, LineageSpec, ReplayTask.
- Operator (skeleton in `operator/`): watches CRDs → computes C* → submits Jobs/ReplayTasks.
- Helm chart (`helm/ems`): CRDs + Deployment + values for image/dvfs/prometheus.

## 6) Emitters (per workload)
- **Video**: FFmpeg `ssim/psnr` → per-GOP ErrorMap.
- **ETL/SQL**: Spark DQ (nulls/skew/freshness) → per-partition ErrorMap.
- **Search**: rerank/drift (KL/NDCG) → per-segment ErrorMap.
- **ML**: activation drift (KL) → per-layer/tile ErrorMap.
- **GIS**: vector deltas → z/x/y tile ErrorMap.

## 7) Rollout
- Shadow → Advisory → Guardrailed ON (5%) → Tune θ/weights → Expand.
- Guardrails: canaries, cohort fairness checks, auto-rollback on SLO breach.

## 8) Quickstart
```bash
# local demo
cd scheduler/py
python3 -m venv .venv && source .venv/bin/activate
python scheduler.py
```
```bash
# k8s (skeleton)
kubectl apply -f crds/
helm install ems ./helm/ems
```

## 9) Roadmap
- v0.2: Go operator reconciler, metrics, delta-cache service.
- v0.3: Emitters (Spark/Faiss/GDAL), canaries, CI/e2e.

---

**License:** MIT
