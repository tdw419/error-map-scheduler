# Error-Map Scheduler (EMS)

Selective recompute under power/latency SLOs. Every artifact (video tile, SQL partition,
search segment, GIS tile, ML layer/tile) carries an **ErrorMap**. The scheduler recomputes
only the minimal upstream cover of **hot** granules and packs them under **energy/latency** budgets.

## Features (v0.1)
- Portable CRDs: `ErrorMap`, `LineageSpec`, `ReplayTask`
- Reference scheduler (Python) with lineage→minimal-cover→budgeted-pack
- Example domain: Video (FFmpeg + SSIM probe)
- Helm chart & examples to bootstrap a demo cluster (skeleton)

> Origin idea: *Error-Map scheduling* — attach error/impact maps to artifacts and replay only
bad regions under SLO/power budgets.

---

## Quickstart (Local PoC)

1) Create a Python venv and run the demo scheduler on synthetic data:
```bash
cd scheduler/py
python3 -m venv .venv && source ./.venv/bin/activate
python3 scheduler.py
```

2) Inspect chosen recompute set `C*` and cost stats printed to stdout.

---

## Kubernetes (skeleton)

```bash
# Apply CRDs
kubectl apply -f crds/errormap.yaml
kubectl apply -f crds/lineagespec.yaml
kubectl apply -f crds/replaytask.yaml

# Install (skeleton) Helm chart
helm install ems ./helm/ems
```

> The operator/controller is intentionally lightweight in v0.1; it can be implemented with
`controller-runtime` (Go) or Kopf (Python). See `operator/README.md`.

---

## Folder Layout
```
crds/           # Kubernetes CRD specs
helm/ems/       # Skeleton Helm chart
scheduler/py/   # Minimal reference scheduler (pure Python)
plugins/        # Emitters (video ffmpeg probe example)
examples/       # Example manifests & data
docs/           # Roadmap & design notes
operator/       # Controller skeleton (README + stubs)
```

## License
MIT
