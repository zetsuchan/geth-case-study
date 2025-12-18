# Architecture Overview

This setup runs **two Geth execution nodes** on a single laptop for **fault tolerance** and **load distribution**. Two nodes are enough to demonstrate:
- Redundancy (one node can fail without losing the RPC endpoint).
- Health‑checked load balancing across multiple backends.
- Per‑node observability (peers, head/finalized, RPC activity).

## Traffic Flow (RPC)

```mermaid
flowchart LR
  user[Client / curl / app] --> lb[HAProxy :8545]
  lb -->|round‑robin + health checks| geth1[Geth node 1]
  lb -->|round‑robin + health checks| geth2[Geth node 2]
  geth1 -->|JSON‑RPC| chain[(Sepolia network)]
  geth2 -->|JSON‑RPC| chain
```

**Why the LB matters:** it centralizes retries/health checks and provides a single, stable RPC endpoint. If `geth2` goes down, HAProxy automatically routes all traffic to `geth1`.

## Metrics & Observability Flow

```mermaid
flowchart LR
  subgraph Nodes
    geth1[Geth node 1 :6060]
    geth2[Geth node 2 :6060]
  end

  subgraph App
    app[Client app :9100 /metrics]
  end

  prom[Prometheus] --> graf[Grafana]
  geth1 -->|/debug/metrics/prometheus| prom
  geth2 -->|/debug/metrics/prometheus| prom
  app -->|/metrics| prom
```

**What you see in Grafana:**
- Per‑node block height and finalized vs head (sync status).
- Health indicators like peers and RPC request rate.
- App metrics comparing LB vs public RPC block height, plus latency/errors.

## Scaling Beyond a Laptop (Real Environment)

**Execution tier**
- Run multiple execution clients across hosts/regions with persistent storage (EBS/PD/local NVMe).
- Move from snap‑sync to full nodes or pruned full nodes with snapshot management.
- Use node pool rotation for upgrades and chain events.

**Load balancing**
- Use Envoy/HAProxy in an HA pair with active health checks and outlier detection.
- Add rate limits, request allowlists, and circuit breakers.

**Observability**
- Remote‑write Prometheus metrics to a scalable backend (Mimir/Thanos).
- Add alerting (Alertmanager) for peer drops, head lag, and RPC error spikes.
- Dashboard SLOs (availability, latency, freshness).

## With More Time: Explicit Next Steps

- Add alerting rules for lag and peer count drops (Prometheus Alertmanager).
- Harden LB with circuit breakers, request method allowlists, and rate limits.
- Expand client to measure latency distributions and error taxonomy.
- Evaluate Envoy for richer health checks and outlier detection.
- Transition to full nodes with persistent storage; add pruning strategies and snapshot management.
