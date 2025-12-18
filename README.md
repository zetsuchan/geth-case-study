# Lhava Case Study: Fault-Tolerant Ethereum RPC on a Laptop (Geth + blsync + HAProxy)

This stack runs on one laptop using:

- 2x Geth execution clients (Sepolia) in snap sync mode
- Geth integrated beacon light client (blsync) for a "light-like" setup
- HAProxy as a load-balanced RPC endpoint with health checks
- Prometheus + Grafana for observability
- A Python client app that polls LB + public RPC and exposes custom metrics

## Architecture overview

### Components

- 2x Geth nodes (execution) in snap sync mode with beacon light client bootstrapping (redundancy and failover)
- HAProxy as the JSON-RPC load balancer and health checker
- Prometheus for scraping node + app metrics
- Grafana for dashboards
- Python app for LB + public RPC polling and custom metrics

### Traffic flow

- Client app sends JSON-RPC calls to HAProxy on port 8545
- HAProxy distributes requests to geth1/geth2 and removes unhealthy nodes

### Metrics flow

- Geth exposes Prometheus metrics on :6060/debug/metrics/prometheus
- App exposes custom metrics on :9100/metrics
- Prometheus scrapes both and Grafana visualizes them

### Beyond a laptop

- Run multiple execution clients across hosts/regions with a shared LB tier
- Use a managed metrics stack (Prometheus remote-write + Grafana)
- Add alerting (RPC error rate, peer drops, head lag) and SLOs
- Add autoscaling and node pool rotation for upgrades/chain events

## Prereqs

- Docker + Docker Compose (Orbstack on macOS is what im using)
- Ports free: 8545, 3000, 9090, 9100, 8404

## Start

```bash
docker compose up -d --build
```

### Optional overrides

```bash
BEACON_ENDPOINT=https://ethereum-sepolia-beacon-api.publicnode.com \
PUBLIC_URL=https://ethereum-rpc.publicnode.com \
docker compose up -d --build
```

If the beacon endpoint is unreachable in your network, set `BEACON_ENDPOINT` to another public Sepolia beacon API.
If you see beacon API restrictions in geth logs, switch to a less restricted endpoint.

## Verify RPC (Load Balancer)

```bash
curl -s http://localhost:8545 \
  -H 'content-type: application/json' \
  --data '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}'
```

If the nodes are still syncing, the LB may return `0x0` initially.

## Verify Prometheus scrape targets

Open:

- http://localhost:9090/targets

## Verify app metrics

```bash
curl -s http://localhost:9100/metrics | egrep 'app_block_height_(lb|public)|app_rpc_'
```

## Example app output

```
[app] LB_URL=http://haproxy:8545 PUBLIC_URL=https://ethereum-rpc.publicnode.com INTERVAL=5.0s METRICS_PORT=9100
[2025-12-18 12:00:00] lb=6254123 public=6254126 lag=3
```

## Grafana

Open:

- http://localhost:3000
  Login:
- admin / admin

Dashboard:

- "Lhava Case: Fault-Tolerant RPC (Laptop)"

## Observability screenshots

Screenshots are stored in `observabilityScreenshots/` and map directly to the required verification points:

- `observabilityScreenshots/haproxy-stats-up.png` - HAProxy backend health (2/2 up)
- `observabilityScreenshots/prom-targets-up.png` - Prometheus targets (geth + app up)
- `observabilityScreenshots/prom-app-heights.png` - App custom metrics (LB vs public)
- `observabilityScreenshots/prom-chain-head-block.png` - Per-node block height
- `observabilityScreenshots/prom-p2p-peers.png` - Node health (peers)
- `observabilityScreenshots/grafana-app-panels1.png` and `observabilityScreenshots/grafana-app-panels2.png` - App panels
- `observabilityScreenshots/grafana-geth-panels1.png` and `observabilityScreenshots/grafana-geth-panels2.png` - Geth panels

## HAProxy stats (optional)

- http://localhost:8404/

## Client program

The client program provides a simple, repeatable workload that _only_ talks to the load balancer and exports custom metrics.

### What it does

- Every `INTERVAL` seconds (default 5s), it:
  - Calls `eth_blockNumber` against the **LB endpoint** (`LB_URL`, default `http://haproxy:8545`)
  - Calls `eth_blockNumber` against a **public RPC** (`PUBLIC_URL`, default `https://ethereum-rpc.publicnode.com`)
  - Prints a one-line summary to stdout
- Exposes a Prometheus `/metrics` endpoint so Prometheus can scrape it.

### Metrics emitted

- `app_block_height_lb` — latest block height from LB endpoint
- `app_block_height_public` — latest block height from public RPC
- `app_rpc_latency_seconds` — histogram of RPC latency, labeled by target
- `app_rpc_errors_total` — counter of RPC errors, labeled by target

### Why this is useful

- Confirms the LB is functional (app never talks to individual nodes).
- Quantifies lag between local node(s) and public RPC.
- Surfaces end-to-end RPC health (latency/errors) in Grafana alongside node metrics.

### Example output

```
[app] LB_URL=http://haproxy:8545 PUBLIC_URL=https://ethereum-rpc.publicnode.com INTERVAL=5.0s METRICS_PORT=9100
[2025-12-18 18:57:52] lb=0 public=24042616 lag=24042616
```

## Failure test (fault tolerance)

Stop one node:

```bash
docker compose stop geth2
```

RPC should still work:

```bash
curl -s http://localhost:8545 \
  -H 'content-type: application/json' \
  --data '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}'
```

Bring it back:

```bash
docker compose start geth2
```

## Notes on metrics

Geth exposes metrics inside the Docker network at:

- JSON: http://geth1:6060/debug/metrics
- Prometheus: http://geth1:6060/debug/metrics/prometheus

Prometheus scrapes these endpoints directly. To inspect manually from your host:

```bash
docker exec geth1 sh -lc 'curl -s http://127.0.0.1:6060/debug/metrics/prometheus | head -n 20'
```

If a dashboard panel metric name is missing, inspect the Prometheus endpoint and update the dashboard JSON accordingly.
