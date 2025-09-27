.DEFAULT_GOAL := help

help: ## Show targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' Makefile | sort | awk 'BEGIN {FS := ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

venv: ## Create Python venv for demo
	cd scheduler/py && python3 -m venv .venv && . .venv/bin/activate && python -V

demo: ## Run demo scheduler
	cd scheduler/py && . .venv/bin/activate || true && python scheduler.py

lint: ## Lint YAML (requires yamllint)
	yamllint crds helm || true

helm-template: ## Render Helm templates (requires helm)
	helm template ems ./helm/ems

docker-build: ## Build operator/scheduler image (placeholder)
	docker build -t ems/scheduler:dev -f docker/Dockerfile . || true
