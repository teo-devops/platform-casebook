# platform-casebook — entry point
UVX ?= uvx
MKDOCS = $(UVX) --with mkdocs-material==9.6.14 mkdocs==1.6.1
KIT = skills/casebook-post/scripts

.PHONY: help check lint forbidden mermaid shell structure diagrams new-case new-post serve build lab-run lab-backup lab-mesh lab-policy

help: ## list targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

check: lint shell mermaid forbidden structure build ## everything CI runs

lint: ## yamllint
	$(UVX) yamllint==1.37.1 -s .

shell: ## shellcheck all scripts
	shellcheck scripts/*.sh labs/*/*.sh

mermaid: ## no Mermaid blocks
	scripts/check-no-mermaid.sh

forbidden: ## no client or employer names (private list, outside the repo)
	scripts/check-forbidden.sh

structure: ## cases, posts and diagrams follow the casebook format
	python3 $(KIT)/check_structure.py .

diagrams: ## regenerate every SVG from docs/cases/*/diagrams/_src/build.py
	@for f in docs/cases/*/diagrams/_src/build.py; do echo "  $$f"; python3 $$f || exit 1; done

new-case: ## scaffold a case: SLUG= TITLE= ADR_SLUG= ADR_TITLE=
	python3 $(KIT)/new.py case --slug "$(SLUG)" --title "$(TITLE)" --adr-slug "$(ADR_SLUG)" --adr-title "$(ADR_TITLE)"

new-post: ## scaffold a blog post: SLUG= CASE=NNNN TITLE=
	python3 $(KIT)/new.py post --slug "$(SLUG)" --case "$(CASE)" --title "$(TITLE)"

build: ## build the site in strict mode
	$(MKDOCS) build --strict --site-dir site

serve: ## preview the site on http://127.0.0.1:8000
	$(MKDOCS) serve

lab-run: ## run the control-plane-only upgrade lab end to end
	$(MAKE) -C labs/kubeadm-cp-only-upgrade all

lab-backup: ## run the Velero + SeaweedFS restore lab end to end
	$(MAKE) -C labs/velero-seaweedfs-restore all

lab-mesh: ## run the mesh VPN NAT traversal lab end to end
	$(MAKE) -C labs/mesh-vpn-nat-traversal all

lab-policy: ## run the tailnet policy lab end to end, with the exercise
	$(MAKE) -C labs/tailnet-policy-as-code all exercise
