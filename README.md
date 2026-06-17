# DevOps AI Copilot

An AI-powered incident analysis tool that monitors containerized infrastructure, detects anomalies in real time, and generates plain-English incident reports — with root cause analysis and prioritized remediation steps.

Built on **Azure** · **Terraform** · **Kubernetes** · **Docker** · **Jenkins** · **Claude AI**

---

## What It Does

```
$ python copilot.py analyze --demo
```

```
╭──────────────────────────────────────────────────────╮
│ [CRITICAL] PostgreSQL connection exhaustion cascading │
│            into API gateway OOM restarts              │
╰──────────────────────────────────────────────────────╯

Executive Summary
  A database connection pool exhaustion in postgres-db triggered a cascade
  failure across order-service and api-gateway. The api-gateway has restarted
  3 times and is approaching its OOM kill threshold.

Root Cause
  postgres-db hit max_connections (100/100) due to a long-running unindexed
  query (SELECT * FROM orders, 180s duration). This caused order-service DB
  pool exhaustion, which caused api-gateway upstream timeouts, which caused
  memory pressure from queued requests leading to OOMKill.

Remediation Steps
  1. Kill the long-running query immediately
     $ psql -c "SELECT pg_terminate_backend(1847);"
  2. Roll out a temporary connection limit increase
     $ kubectl set env deployment/order-service DB_POOL_SIZE=5 -n production
  3. Add index to prevent repeat
     $ psql -c "CREATE INDEX CONCURRENTLY idx_orders_status ON orders(status);"
```

The AI analyzes logs and metrics across all containers simultaneously, identifies cascading failures, and surfaces the true root cause — not just symptoms.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Azure (eastus)                           │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                  AKS Cluster (Terraform)                  │  │
│  │                                                          │  │
│  │  ┌─────────────────┐    ┌──────────────────────────┐    │  │
│  │  │  devops-ai-      │    │   Application Workloads  │    │  │
│  │  │  copilot pod     │───▶│   api-gateway            │    │  │
│  │  │  (monitoring ns) │    │   order-service          │    │  │
│  │  │                 │    │   postgres-db             │    │  │
│  │  │  Collects:      │    │   redis-cache             │    │  │
│  │  │  • Pod logs     │    └──────────────────────────┘    │  │
│  │  │  • CPU/mem stats│                                     │  │
│  │  └────────┬────────┘                                     │  │
│  └───────────┼──────────────────────────────────────────────┘  │
│              │                                                   │
│              ▼                                                   │
│  ┌──────────────────────┐    ┌──────────────────────────────┐  │
│  │   Claude AI (Sonnet) │    │  Log Analytics Workspace     │  │
│  │   Incident Analysis  │    │  (Splunk-compatible export)  │  │
│  └──────────────────────┘    └──────────────────────────────┘  │
│                                                                 │
│  ┌───────────────┐  ┌─────────────────┐  ┌──────────────────┐  │
│  │  ACR (images) │  │  Key Vault      │  │  Jenkins CI/CD   │  │
│  └───────────────┘  │  (API keys)     │  │  (build→push→    │  │
│                     └─────────────────┘  │   deploy)        │  │
│                                          └──────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Stack

| Layer | Technology |
|---|---|
| Cloud | Azure (AKS, ACR, Key Vault, Log Analytics) |
| IaC | Terraform |
| CI/CD | Jenkins (multi-stage pipeline) |
| Containers | Docker, Kubernetes |
| AI | Anthropic Claude (claude-sonnet-4-6) |
| Scripting | Python 3.12, Bash |

---

## Quick Start

**Requirements:** Python 3.10+, an [Anthropic API key](https://console.anthropic.com)

```bash
git clone https://github.com/YOUR_USERNAME/devops-ai-copilot
cd devops-ai-copilot

pip install -r requirements.txt

cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY

# Run with built-in demo data (no Docker needed)
python copilot.py analyze --demo

# Run against live Docker containers (requires Docker)
python copilot.py analyze

# Continuous monitoring mode (re-analyzes every 60s)
python copilot.py watch --interval 60 --demo
```

---

## Infrastructure Deployment (Azure)

```bash
cd terraform

# Configure Azure credentials
az login
az account set --subscription <your-subscription-id>

# Deploy AKS + ACR + Key Vault
terraform init
terraform plan -var="anthropic_api_key=$ANTHROPIC_API_KEY"
terraform apply

# Deploy the copilot to the cluster
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/deployment.yaml
```

---

## CI/CD Pipeline

The `Jenkinsfile` implements a full GitOps pipeline:

1. **Lint & Test** — ruff + pytest on every push
2. **Build** — Docker image build
3. **Push** — Push to Azure Container Registry (main branch only)
4. **Terraform Plan** — Validate infra changes
5. **Deploy** — `kubectl set image` + rollout status check

---

## Project Structure

```
devops-ai-copilot/
├── copilot.py              # CLI entrypoint
├── src/
│   ├── collector.py        # Docker/K8s telemetry collection
│   ├── analyzer.py         # Claude API integration
│   └── reporter.py         # Rich terminal report renderer
├── terraform/              # Azure IaC (AKS, ACR, Key Vault)
├── k8s/                    # Kubernetes manifests
├── demo/sample_logs.json   # Realistic demo scenario
├── Dockerfile
├── docker-compose.yml
└── Jenkinsfile
```
