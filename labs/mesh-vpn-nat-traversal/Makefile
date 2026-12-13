# Lab 00 · NAT traversal with Tailscale. Everything runs in containers on this
# machine: no Tailscale account, nothing installed on the host.
#
#   make            certs, up, join both clients, run the matrix once
#   make matrix     run every scenario again (ROUNDS=3 to repeat it)
#   make scenario A=easy B=hard [INPUT=drop|accept]
#   make shell C=client-a       a shell in a container
#   make down       stop and delete the containers and networks
#   make clean      down, and delete the lab certificates in certs/
SHELL := /bin/bash
.DEFAULT_GOAL := all
.PHONY: all certs up join matrix scenario shell down clean

ROUNDS ?= 1
INPUT ?= drop
RESULTS := results/matrix-$(shell date +%Y%m%d-%H%M%S).md
# Every scenario the lab documents: nat-a, nat-b, what the routers do with
# unsolicited packets addressed to themselves.
SCENARIOS := easy:easy:accept easy:easy:drop easy:hard:drop hard:easy:drop \
             hard:hard:drop fwd:hard:drop hard:fwd:drop noudp:easy:drop noudp:noudp:drop

all: up join matrix

certs/headscale.crt:
	@mkdir -p certs
	@openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 30 \
	  -subj "/CN=mesh-nat-lab CA" -keyout certs/ca.key -out certs/ca.crt 2>/dev/null
	@openssl req -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -subj "/CN=headscale.lab" \
	  -keyout certs/headscale.key -out certs/headscale.csr 2>/dev/null
	@openssl x509 -req -in certs/headscale.csr -CA certs/ca.crt -CAkey certs/ca.key -CAcreateserial \
	  -days 30 -out certs/headscale.crt 2>/dev/null \
	  -extfile <(printf 'subjectAltName=DNS:headscale.lab,IP:172.30.0.10\nextendedKeyUsage=serverAuth')
	@chmod 644 certs/headscale.key
	@echo "✓ lab CA and certificate for headscale.lab (30 days, lab only)"

certs: certs/headscale.crt

up: certs
	docker compose up -d --build headscale nat-a nat-b

# A reusable key for the two clients, valid 2 h. It only exists in this
# shell's environment and in the containers.
join:
	@docker compose exec -T headscale headscale users list -o json | grep -q '"name": "lab"' \
	  || docker compose exec -T headscale headscale users create lab >/dev/null
	@uid=$$(docker compose exec -T headscale headscale users list -o json \
	  | python3 -c 'import sys,json; print([u["id"] for u in json.load(sys.stdin) if u["name"]=="lab"][0])'); \
	key=$$(docker compose exec -T headscale headscale preauthkeys create -u $$uid --reusable -e 2h -o json \
	  | python3 -c 'import sys,json; print(json.load(sys.stdin)["key"])'); \
	TS_AUTHKEY=$$key docker compose up -d client-a client-b
	@for i in $$(seq 30); do \
	  n=$$(docker compose exec -T headscale headscale nodes list -o json | python3 -c 'import sys,json; print(len(json.load(sys.stdin) or []))'); \
	  [ "$$n" -ge 2 ] && { echo "✓ both clients joined the tailnet"; exit 0; }; sleep 1; \
	done; echo "✗ the clients did not join: docker compose logs client-a" >&2; exit 1

matrix:
	@mkdir -p results
	@{ echo "Lab 00 · $$(date -u +%FT%TZ) · tailscale $$(docker compose exec -T client-a tailscale version | head -1) · headscale $$(docker compose exec -T headscale headscale version | head -1 | awk '{print $$3}')"; \
	  echo; \
	  echo "| nat-a | nat-b | router INPUT | UDP a / b | path | s to direct | median RTT |"; \
	  echo "|---|---|---|---|---|---|---|"; } > $(RESULTS)
	@for r in $$(seq $(ROUNDS)); do for s in $(SCENARIOS); do \
	  IFS=: read -r a b i <<<"$$s"; scripts/scenario.sh "$$a" "$$b" "$$i" | tee -a $(RESULTS); \
	done; done
	@echo "→ $(RESULTS)"

scenario:
	@scripts/scenario.sh $(A) $(B) $(INPUT)

shell:
	docker compose exec $(C) sh

down:
	docker compose down -v --remove-orphans

clean: down
	rm -r certs
