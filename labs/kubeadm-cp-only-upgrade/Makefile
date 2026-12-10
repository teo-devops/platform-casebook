# Control-plane-only upgrade rehearsal: 1.30 -> 1.31 -> 1.32 -> 1.33, kubelets stay on 1.30.
CLUSTER    ?= cp-only
NODE_IMAGE ?= kindest/node:v1.30.13
CILIUM     ?= 1.19.0
V131 ?= v1.31.14
V132 ?= v1.32.13
V133 ?= v1.33.13
KUBECTL = kubectl --context kind-$(CLUSTER)
export CLUSTER

.PHONY: all up preload cilium workload step-131 step-132-unsafe clean-kube-proxy step-132 step-133 restart-cp-kubelet down

all: up cilium workload step-131 step-132-unsafe clean-kube-proxy step-132 step-133 restart-cp-kubelet ## the whole rehearsal

up: ## cluster with 1.30 nodes, no kube-proxy, no CNI
	kind create cluster --config kind.yaml --name $(CLUSTER) --image $(NODE_IMAGE)

preload: ## LOAD_IMAGES=1: pull on the host and load into the nodes (proxies, TLS inspection)
ifeq ($(LOAD_IMAGES),1)
	for i in quay.io/cilium/cilium:v$(CILIUM) quay.io/cilium/operator-generic:v$(CILIUM) registry.k8s.io/e2e-test-images/agnhost:2.52; do \
	  docker pull -q $$i >/dev/null && kind load docker-image $$i --name $(CLUSTER) >/dev/null 2>&1; done
endif

cilium: preload ## Cilium with kube-proxy replacement (as on the bare-metal cluster)
	helm repo add cilium https://helm.cilium.io >/dev/null 2>&1 || true
	helm upgrade --install cilium cilium/cilium --version $(CILIUM) -n kube-system \
	  --kube-context kind-$(CLUSTER) \
	  --set kubeProxyReplacement=true --set k8sServiceHost=$(CLUSTER)-control-plane --set k8sServicePort=6443 \
	  --set ipam.mode=kubernetes --set operator.replicas=1 --set envoy.enabled=false \
	  --set image.useDigest=false --set operator.image.useDigest=false --wait --timeout 10m
	$(KUBECTL) wait --for=condition=Ready nodes --all --timeout=180s

workload: ## sample Deployment + Service, then baseline check
	$(KUBECTL) apply -f workload.yaml
	$(KUBECTL) rollout status deploy/echo --timeout=180s
	./check.sh "baseline 1.30"

step-131: ## 1.31: kubeadm skips kube-proxy on its own when its ConfigMap is absent
	./step.sh $(V131)
	./check.sh "control plane $(V131)"

step-132-unsafe: ## 1.32 WITHOUT the skip: shows kube-proxy coming back
	./step.sh $(V132)
	./check.sh "control plane $(V132), no --skip-phases"

clean-kube-proxy: ## remove what kubeadm recreated
	-$(KUBECTL) -n kube-system delete ds/kube-proxy cm/kube-proxy sa/kube-proxy role/kube-proxy rolebinding/kube-proxy
	-$(KUBECTL) delete clusterrolebinding kubeadm:node-proxier

step-132: ## 1.32 again, the safe way
	./step.sh $(V132) --skip-phases=addon/kube-proxy
	./check.sh "control plane $(V132), with --skip-phases"

step-133: ## 1.33 with the skip
	./step.sh $(V133) --skip-phases=addon/kube-proxy
	./check.sh "control plane $(V133)"

restart-cp-kubelet: ## the 1.30 kubelet must restart with the config written by kubeadm 1.33
	docker exec $(CLUSTER)-control-plane systemctl restart kubelet
	sleep 40
	./check.sh "after restarting the 1.30 kubelet on the control plane"

down: ## delete the lab cluster
	kind delete cluster --name $(CLUSTER)
