# Operator (Controller) Skeleton

Implement with either:
- Go + controller-runtime
- Python + Kopf

Watches:
- `ErrorMap` and `LineageSpec` resources
- Computes minimal upstream cover
- Emits `ReplayTask` objects (or K8s Jobs) with nodeSelectors for DVFS bands

This folder intentionally ships with a README in v0.1 to keep the repo lightweight.
See `docs/ROADMAP.md` for milestones.
