REGISTRY ?= registry.local
TAG      ?= 1.0
PLATFORM ?= linux/arm64

.PHONY: build push k8s-apply k8s-delete compose-up compose-down verify

build:
    docker buildx build --platform $(PLATFORM) -t $(REGISTRY)/edge-agent:$(TAG) apps/agent --load
    docker buildx build --platform $(PLATFORM) -t $(REGISTRY)/compute-consumer:$(TAG) apps/consumer --load

push:
    docker push $(REGISTRY)/edge-agent:$(TAG)
    docker push $(REGISTRY)/compute-consumer:$(TAG)

k8s-apply:
    kubectl apply -k kubernetes/

k8s-delete:
    kubectl delete -k kubernetes/

compose-up:
    cd docker && docker compose up -d

compose-down:
    cd docker && docker compose down

verify:
    ./scripts/verify.sh