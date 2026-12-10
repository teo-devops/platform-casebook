# Velero on a self-hosted S3 (SeaweedFS): back up, restore-test into a scratch namespace,
# lose the namespace, restore it, and measure how long each step takes.
CLUSTER   ?= bkp
VELERO    ?= v1.19.0
AWS_PLUG  ?= v1.15.0
SEAWEED   ?= 4.57
KUBECTL    = kubectl --context kind-$(CLUSTER)
WORK       = work
VCLI       = $(WORK)/bin/velero
V          = $(VCLI) --kubecontext kind-$(CLUSTER) -n velero
IMAGES     = velero/velero:$(VELERO) velero/velero-plugin-for-aws:$(AWS_PLUG) busybox:1.37
SW         = $(CLUSTER)-seaweedfs
export CLUSTER

.PHONY: all up seaweedfs velero workload backup restore-test disaster restore down

all: up seaweedfs velero workload backup restore-test disaster restore ## the whole lab

up: ## kind cluster, images loaded from the host
	kind create cluster --config kind.yaml --name $(CLUSTER)
	for i in $(IMAGES); do docker pull -q $$i >/dev/null && kind load docker-image $$i --name $(CLUSTER) >/dev/null 2>&1; done

seaweedfs: ## SeaweedFS (master + volume + filer + S3) in a container next to the cluster, bucket "velero"
	docker run -d --name $(SW) --network kind -v $(CURDIR)/s3.json:/etc/seaweedfs/s3.json:ro \
	  chrislusf/seaweedfs:$(SEAWEED) server -dir=/data -s3 -s3.config=/etc/seaweedfs/s3.json >/dev/null
	for i in $$(seq 1 40); do \
	  docker exec $(SW) sh -c 'echo "s3.bucket.create -name velero" | weed shell -master=localhost:9333' >/dev/null 2>&1; \
	  docker exec $(SW) sh -c 'echo "s3.bucket.list" | weed shell -master=localhost:9333' 2>/dev/null | grep -q velero && break; \
	  sleep 3; done
	docker exec $(SW) sh -c 'echo "s3.bucket.list" | weed shell -master=localhost:9333' | grep velero

velero: ## Velero with the AWS plugin pointed at SeaweedFS, node agent for file-system backup (Kopia)
	mkdir -p $(WORK)/bin
	[ -x $(VCLI) ] || curl -sfL https://github.com/velero-io/velero/releases/download/$(VELERO)/velero-$(VELERO)-linux-amd64.tar.gz \
	  | tar -xz -C $(WORK)/bin --strip-components=1 velero-$(VELERO)-linux-amd64/velero
	$(VCLI) install --kubecontext kind-$(CLUSTER) --image velero/velero:$(VELERO) \
	  --provider aws --plugins velero/velero-plugin-for-aws:$(AWS_PLUG) \
	  --bucket velero --secret-file ./credentials --use-volume-snapshots=false \
	  --use-node-agent --default-volumes-to-fs-backup \
	  --backup-location-config region=us-east-1,s3ForcePathStyle=true,s3Url=http://$$(docker inspect -f '{{.NetworkSettings.Networks.kind.IPAddress}}' $(SW)):8333 \
	  --wait >/dev/null
	until $(V) backup-location get default -o json | grep -q '"phase": "Available"'; do sleep 5; done
	$(V) backup-location get

workload: ## namespace "shop" with 64 MiB of data and its checksum
	$(KUBECTL) apply -f workload.yaml
	./check.sh shop

backup: ## back up the namespace, volume data included
	@start=$$(date +%s); $(V) backup create shop-1 --include-namespaces shop --wait >/dev/null; \
	  echo "backup took $$(( $$(date +%s) - start )) s"
	$(V) backup get shop-1

restore-test: ## the monthly test: restore into a scratch namespace while production keeps running
	@start=$$(date +%s); $(V) restore create shop-test --from-backup shop-1 --namespace-mappings shop:shop-restore-test --wait >/dev/null; \
	  echo "restore test took $$(( $$(date +%s) - start )) s"
	./check.sh shop-restore-test
	$(KUBECTL) delete namespace shop-restore-test --wait=false

disaster: ## lose the namespace: deployment, claim and data
	$(KUBECTL) delete namespace shop --wait=true --timeout=180s
	@$(KUBECTL) get namespace shop >/dev/null 2>&1 && echo "shop still exists" || echo "namespace shop: gone"

restore: ## restore it and verify the data: this is the RTO, measured
	@start=$$(date +%s); $(V) restore create shop-dr --from-backup shop-1 --wait >/dev/null; \
	  echo "restore took $$(( $$(date +%s) - start )) s"
	./check.sh shop

down: ## delete the cluster and the SeaweedFS container
	-docker rm -f $(SW) >/dev/null
	kind delete cluster --name $(CLUSTER)
