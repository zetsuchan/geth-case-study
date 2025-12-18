# Observability Screenshots

These screenshots demonstrate that the metrics pipeline and dashboards are wired correctly.

## HAProxy
- `haproxy-stats-up.png`
  - HAProxy stats UI showing backend `geth_rpc` with 2/2 servers UP.

## Prometheus
- `prom-targets-up.png`
  - Prometheus targets page with `geth` and `app` jobs UP.
- `prom-app-heights.png`
  - Query: `app_block_height_lb` and `app_block_height_public`.
- `prom-chain-head-block.png`
  - Query: `chain_head_block` showing per-node series.
- `prom-p2p-peers.png`
  - Query: `p2p_peers` showing per-node peer counts.

## Grafana
- `grafana-app-panels1.png`, `grafana-app-panels2.png`
  - App panels: LB vs public height, lag, latency, errors.
- `grafana-geth-panels1.png`, `grafana-geth-panels2.png`
  - Geth panels: head block, finalized vs head, peers, RPC requests.
