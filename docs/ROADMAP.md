# EMS Roadmap (v0.1 → v0.3)

## v0.1 (this repo)
- CRDs for ErrorMap, LineageSpec, ReplayTask
- Minimal Python scheduler (demo lineage + packing)
- FFmpeg probe example (toy)
- Helm chart skeleton

## v0.2
- Operator: implement controller in Go (controller-runtime)
- Scheduler as Deployment (REST endpoint) + queue consumer
- Delta cache microservice (Redis) + eviction policy

## v0.3
- Domain emitters (Spark DQ, Faiss drift meter, GIS tile deltas)
- Canary/rollback guardrails + Prometheus metrics
- CI/CD and e2e tests
