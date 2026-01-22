GRAFANA_RABBITMQ_DASHBOARD=config/grafana/dashboards/rabbitmq-dashboard.json
ARCH_DOC=docs/architecture-overview

.PHONY: all
all: $(GRAFANA_RABBITMQ_DASHBOARD)

$(GRAFANA_RABBITMQ_DASHBOARD):
	curl -L https://grafana.com/api/dashboards/10991/revisions/15/download -o $(GRAFANA_RABBITMQ_DASHBOARD)

.PHONY: docs
docs: $(ARCH_DOC).png

$(ARCH_DOC).png: $(ARCH_DOC).d2
	d2 -l elk $(ARCH_DOC).d2 $(ARCH_DOC).png

.PHONY: run
run: $(GRAFANA_RABBITMQ_DASHBOARD)
	docker compose up -d
