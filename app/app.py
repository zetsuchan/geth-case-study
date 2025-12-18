import os
import time
import requests
from prometheus_client import start_http_server, Gauge, Counter, Histogram

LB_URL = os.getenv("LB_URL", "http://haproxy:8545")
PUBLIC_URL = os.getenv("PUBLIC_URL", "https://cloudflare-eth.com")
INTERVAL = float(os.getenv("INTERVAL", "5"))
METRICS_PORT = int(os.getenv("METRICS_PORT", "9100"))
TIMEOUT = float(os.getenv("TIMEOUT_SECONDS", "3"))

g_lb = Gauge("app_block_height_lb", "Latest block height via LB endpoint")
g_pub = Gauge("app_block_height_public", "Latest block height via public endpoint")

h_latency = Histogram("app_rpc_latency_seconds", "RPC call latency", ["target"])
c_errors = Counter("app_rpc_errors_total", "RPC errors", ["target"])


def eth_block_number(url: str):
    payload = {"jsonrpc": "2.0", "method": "eth_blockNumber", "params": [], "id": 1}
    t0 = time.time()
    try:
        response = requests.post(url, json=payload, timeout=TIMEOUT)
        response.raise_for_status()
        data = response.json()
        if "result" not in data:
            raise RuntimeError(f"missing result: {data}")
        h_latency.labels(target=url).observe(time.time() - t0)
        return int(data["result"], 16)
    except Exception:
        c_errors.labels(target=url).inc()
        return None


def main():
    print(
        f"[app] LB_URL={LB_URL} PUBLIC_URL={PUBLIC_URL} INTERVAL={INTERVAL}s METRICS_PORT={METRICS_PORT}"
    )
    start_http_server(METRICS_PORT)

    while True:
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        lb_height = eth_block_number(LB_URL)
        pub_height = eth_block_number(PUBLIC_URL) if PUBLIC_URL else None

        if lb_height is not None:
            g_lb.set(lb_height)
        if pub_height is not None:
            g_pub.set(pub_height)

        lag = (
            pub_height - lb_height
            if (pub_height is not None and lb_height is not None)
            else None
        )
        print(f"[{ts}] lb={lb_height} public={pub_height} lag={lag}")
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
