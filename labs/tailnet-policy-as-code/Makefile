# Tailnet policy as code: the policy, enforced by real nodes. Runs in containers
# on this machine: no vendor account, nothing installed on the host.
#
#   make             certs, policy, up, join every node, test every case
#   make check       the local check and the tool's unit tests (no containers)
#   make test        run the policy's test cases against the nodes again
#   make policy      render the policy again and reload Headscale with it
#   make exercise    break one rule on purpose, watch the tests catch it, restore
#   make shell C=cloud
#   make down        stop and delete containers and networks
#   make clean       down, and delete certs/ and work/
#
# POLICY=path/to/other.hujson tests another policy file (default: policy.hujson).
SHELL := /bin/bash
.DEFAULT_GOAL := all
.PHONY: all certs check policy up join test exercise shell down clean

POLICY ?= policy.hujson
TOOL := python3 scripts/policy.py
HS := docker compose exec -T headscale headscale
TAGGED := cloud hypervisor router k8s k8s-operator docker lab

all: up join test

certs/headscale.crt:
	@mkdir -p certs
	@openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 30 \
	  -subj "/CN=tailnet-policy-lab CA" -keyout certs/ca.key -out certs/ca.crt 2>/dev/null
	@openssl req -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -subj "/CN=headscale.lab" \
	  -keyout certs/headscale.key -out certs/headscale.csr 2>/dev/null
	@openssl x509 -req -in certs/headscale.csr -CA certs/ca.crt -CAkey certs/ca.key -CAcreateserial \
	  -days 30 -out certs/headscale.crt 2>/dev/null \
	  -extfile <(printf 'subjectAltName=DNS:headscale.lab,IP:172.31.0.10\nextendedKeyUsage=serverAuth')
	@chmod 644 certs/headscale.key
	@echo "✓ lab CA and certificate for headscale.lab (30 days, lab only)"

certs: certs/headscale.crt

# The rules first (same check as CI), then the file Headscale loads:
# group:admins becomes the lab user "admin", and "tests" is left out because
# probe.sh runs those cases against real nodes instead.
check:
	@python3 -m unittest discover -s tests -q
	@$(TOOL) check --strict $(POLICY)

work/policy.json: $(POLICY) scripts/policy.py
	@$(TOOL) check $(POLICY)
	@mkdir -p work
	@$(TOOL) render $(POLICY) --admin admin@ > work/policy.json
	@echo "✓ policy rendered for Headscale → work/policy.json"

policy: work/policy.json
	@if docker compose ps --status running -q headscale | grep -q .; then \
	  docker compose restart headscale >/dev/null && sleep 2 && echo "✓ Headscale reloaded the policy"; fi

up: certs work/policy.json
	docker compose up -d headscale
	@for i in $$(seq 20); do $(HS) users list >/dev/null 2>&1 && exit 0; sleep 1; done; \
	  echo "✗ Headscale did not start: docker compose logs headscale" >&2; exit 1

# One personal key for "admin" and one tagged key per tag, each valid 2 h. They
# only live in this shell's environment and in the containers.
join:
	@$(HS) users list -o json | grep -q '"name": "admin"' || $(HS) users create admin >/dev/null
	@uid=$$($(HS) users list -o json | python3 -c 'import sys,json; print([u["id"] for u in json.load(sys.stdin) if u["name"]=="admin"][0])'); \
	key() { python3 -c 'import sys,json; print(json.load(sys.stdin)["key"])'; }; \
	export KEY_ADMIN=$$($(HS) preauthkeys create -u $$uid -e 2h -o json | key); \
	for t in $(TAGGED); do \
	  v=KEY_$$(echo $$t | tr a-z- A-Z_); \
	  export $$v=$$($(HS) preauthkeys create --tags tag:$$t --reusable -e 2h -o json | key) || exit 1; \
	done; \
	docker compose up -d admin $(TAGGED) lab2
	@for i in $$(seq 45); do \
	  n=$$($(HS) nodes list -o json | python3 -c 'import sys,json; print(len(json.load(sys.stdin) or []))'); \
	  [ "$$n" -ge 9 ] && { echo "✓ 9 nodes joined the tailnet"; exit 0; }; sleep 1; \
	done; echo "✗ not every node joined: docker compose logs cloud" >&2; exit 1

test:
	@scripts/probe.sh $(POLICY)

# The exercise: give tag:cloud a way into the hypervisors, the kind of change a
# hurried PR makes. The local check must refuse it before anything is applied.
exercise:
	@mkdir -p work
	@python3 -c 'import sys; s=open("$(POLICY)").read(); \
	  old="\"src\": [\"group:admins\"],\n\t\t\t\"dst\": [\"tag:hypervisor\"],"; \
	  assert s.count(old)==1, "the hypervisor grant changed shape: update the exercise"; \
	  open("work/broken.hujson","w").write(s.replace(old, old.replace("[\"group:admins\"]", "[\"group:admins\", \"tag:cloud\"]")))'
	@echo "→ work/broken.hujson: tag:cloud added to the src of the hypervisor grant"
	@echo "1/2 the local check (what CI runs on the PR):"
	@if $(TOOL) check work/broken.hujson; then echo "✗ the local check let it through" >&2; exit 1; fi; true
	@echo "2/2 the same policy loaded into Headscale, tried on the nodes:"
	@$(TOOL) render work/broken.hujson --admin admin@ > work/policy.json
	@docker compose restart headscale >/dev/null && sleep 3
	@out=$$(scripts/probe.sh $(POLICY) || true); echo "$$out" | grep -E '✗|cases'; \
	  if echo "$$out" | grep -q '| ✗ |'; then echo "✓ the nodes let tag:cloud into the hypervisors: the tests above say so"; r=0; \
	  else echo "✗ the nodes did not change: is Headscale applying the policy?" >&2; r=1; fi; \
	  $(TOOL) render $(POLICY) --admin admin@ > work/policy.json; \
	  docker compose restart headscale >/dev/null && sleep 3; \
	  echo "✓ restored the policy"; exit $$r

shell:
	docker compose exec $(C) sh

down:
	docker compose down -v --remove-orphans

clean: down
	rm -r certs work
