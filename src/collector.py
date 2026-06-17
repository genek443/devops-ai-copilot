import json
import os
from pathlib import Path
from typing import Any

DEMO_DATA_PATH = Path(__file__).parent.parent / "demo" / "sample_logs.json"


def collect_demo() -> dict[str, Any]:
    with open(DEMO_DATA_PATH) as f:
        return json.load(f)


def collect_live() -> dict[str, Any]:
    import docker  # type: ignore

    client = docker.from_env()
    containers = []

    for c in client.containers.list():
        stats = c.stats(stream=False)
        cpu_delta = stats["cpu_stats"]["cpu_usage"]["total_usage"] - stats["precpu_stats"]["cpu_usage"]["total_usage"]
        sys_delta = stats["cpu_stats"]["system_cpu_usage"] - stats["precpu_stats"]["system_cpu_usage"]
        num_cpus = stats["cpu_stats"].get("online_cpus", 1)
        cpu_percent = (cpu_delta / sys_delta) * num_cpus * 100.0 if sys_delta > 0 else 0.0

        mem_usage = stats["memory_stats"]["usage"]
        mem_limit = stats["memory_stats"]["limit"]

        net_rx = sum(v["rx_bytes"] for v in stats.get("networks", {}).values())
        net_tx = sum(v["tx_bytes"] for v in stats.get("networks", {}).values())

        raw_logs = c.logs(tail=50, timestamps=True).decode("utf-8", errors="replace")
        log_lines = []
        for line in raw_logs.strip().splitlines():
            parts = line.split(" ", 1)
            if len(parts) == 2:
                ts, msg = parts
                level = "ERROR" if "error" in msg.lower() else ("WARN" if "warn" in msg.lower() else "INFO")
                log_lines.append({"ts": ts, "level": level, "msg": msg.strip()})

        containers.append({
            "id": c.short_id,
            "name": c.name,
            "image": c.image.tags[0] if c.image.tags else c.image.short_id,
            "status": c.status,
            "metrics": {
                "cpu_percent": round(cpu_percent, 1),
                "memory_usage_mb": round(mem_usage / 1024 / 1024, 1),
                "memory_limit_mb": round(mem_limit / 1024 / 1024, 1),
                "memory_percent": round(mem_usage / mem_limit * 100, 1),
                "network_rx_mb": round(net_rx / 1024 / 1024, 1),
                "network_tx_mb": round(net_tx / 1024 / 1024, 1),
                "restarts": c.attrs["RestartCount"],
            },
            "logs": log_lines,
        })

    return {
        "containers": containers,
        "cluster_metadata": {
            "environment": os.getenv("ENVIRONMENT", "local"),
            "region": os.getenv("AZURE_REGION", "unknown"),
            "collected_at": __import__("datetime").datetime.utcnow().isoformat() + "Z",
        },
    }


def collect(demo: bool = False) -> dict[str, Any]:
    if demo:
        return collect_demo()
    try:
        return collect_live()
    except Exception:
        return collect_demo()
