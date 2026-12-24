GO ?= go
.PHONY: setup index graphs refresh llm-audit truth score check

setup: ## fetch pinned repositories, create both environments
	scripts/setup.sh
graphs: ## build the cold graphs used by the tasks
	scripts/build_graphs.sh
index: ## cold index time, memory and socket events, network denied
	scripts/index.sh
refresh: ## incremental refresh and stale-graph tests
	audit/run_refresh.sh
	audit/run_stale_query.sh
llm-audit: ## capture LLM payloads locally; needs `make graphs`
	audit/run_llm_audit.sh
truth: ## compiler ground truth for T2Q3; downloads Go 1.27 into .cache; GO=path to any Go 1.21+
	GOTOOLCHAIN=auto python3 tasks/compiler_truth.py $(GO)
score: ## rebuild results.json
	python3 tasks/coverage.py > tasks/coverage.json
	python3 tasks/score.py
check: ## validate results, citations and report
	python3 scripts/check.py
