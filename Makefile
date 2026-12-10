# platform-casebook — entry point
UVX ?= uvx
MKDOCS = $(UVX) --with mkdocs-material==9.6.14 mkdocs==1.6.1

.PHONY: help check lint forbidden mermaid shell serve build lab-run

help: ## list targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

check: lint shell mermaid forbidden build ## everything CI runs

lint: ## yamllint
	$(UVX) yamllint==1.37.1 -s .

shell: ## shellcheck all scripts
	shellcheck scripts/*.sh labs/*/*.sh

mermaid: ## no Mermaid blocks
	scripts/check-no-mermaid.sh

forbidden: ## no client or employer names (private list, outside the repo)
	scripts/check-forbidden.sh

build: ## build the site in strict mode
	$(MKDOCS) build --strict --site-dir site

serve: ## preview the site on http://127.0.0.1:8000
	$(MKDOCS) serve

lab-run: ## run the control-plane-only upgrade lab end to end
	$(MAKE) -C labs/kubeadm-cp-only-upgrade all
