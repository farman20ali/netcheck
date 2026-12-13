"""
netcheck.modules.diagnose
~~~~~~~~~~~~~~~~~~~~~~~~~

Batch host diagnostic orchestrator: runs DNS resolution, ICMP ping,
common port probing, HTTP check, and SSL certificate validation in one call.
"""

from __future__ import annotations

import time
import urllib.parse
from concurrent.futures import as_completed
from typing import Any, Dict, List, Optional

from netcheck.modules.dns import dns_lookup
from netcheck.modules.http import check_http_status
from netcheck.modules.ping import ping_host
from netcheck.modules.port_scanner import scan_ports
from netcheck.modules.ssl import check_ssl_certificate
from netcheck.utils.normalize import normalize_host
from netcheck.utils.threads import DaemonThreadPoolExecutor, cleanup_thread_queues

DEFAULT_DIAGNOSE_PORTS = [22, 80, 443, 8080, 8443]
MAX_DIAGNOSE_PORTS = 100


def _parse_diagnose_target(raw_target: str) -> tuple:
    """Return (host, explicit_url_or_None, explicit_port_or_None)."""
    cleaned = (raw_target or "").strip()
    if not cleaned:
        return "", None, None

    if cleaned.startswith(("http://", "https://")):
        parsed = urllib.parse.urlparse(cleaned)
        host = parsed.hostname or ""
        return host, cleaned, parsed.port

    host = normalize_host(cleaned)
    return host, None, None


def diagnose_host(
    raw_target: str,
    ports: Optional[List[int]] = None,
    check_http: bool = True,
    check_ssl: bool = True,
    ping_count: int = 2,
    timeout: float = 3.0,
) -> Dict[str, Any]:
    """
    Run DNS, ping, common port scan, HTTP, and SSL checks for a single host.

    Short-circuits downstream network probes if DNS resolution fails.
    Runs independent probes concurrently after DNS succeeds.
    """
    t0 = time.perf_counter()
    host, explicit_url, explicit_port = _parse_diagnose_target(raw_target)
    target_ports = list(ports) if ports is not None else list(DEFAULT_DIAGNOSE_PORTS)

    base_result: Dict[str, Any] = {
        "type": "diagnose",
        "target": raw_target,
        "status": "FAILED",
        "latency_ms": None,
        "success": False,
        "error": None,
        "ips": [],
        "metadata": {
            "host": host,
            "ips": [],
            "summary": {
                "dns_ok": False,
                "ping_ok": None,
                "open_ports": [],
                "http_status": None,
                "ssl_valid": None,
            },
            "checks": {},
        },
    }

    if not host:
        base_result["latency_ms"] = 0.0
        base_result["error"] = "Empty host target"
        return base_result

    if len(target_ports) > MAX_DIAGNOSE_PORTS:
        base_result["latency_ms"] = 0.0
        base_result["error"] = (
            f"diagnose_host port list exceeds safety limit of {MAX_DIAGNOSE_PORTS} ports "
            f"({len(target_ports)} requested)."
        )
        return base_result

    # 1. DNS lookup first — short-circuit if resolution fails
    dns_res = dns_lookup(host, timeout=timeout)
    base_result["metadata"]["checks"]["dns"] = dns_res
    ips = dns_res.get("ips") or dns_res.get("metadata", {}).get("ips", [])
    base_result["ips"] = ips
    base_result["metadata"]["ips"] = ips
    base_result["metadata"]["summary"]["dns_ok"] = bool(dns_res.get("success"))

    if not dns_res.get("success") or not ips:
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        base_result["latency_ms"] = elapsed_ms
        base_result["error"] = f"DNS resolution failed: {dns_res.get('error') or 'No IPs resolved'}"
        return base_result

    # 2. Concurrent probes: ping, port scan, HTTP, SSL
    probe_timeout = min(timeout, 2.0)
    http_url = explicit_url or (f"https://{host}" if check_ssl else f"http://{host}")
    ssl_port = explicit_port if (explicit_port and explicit_url and explicit_url.startswith("https://")) else 443

    tasks: Dict[str, Any] = {}
    checks: Dict[str, Dict[str, Any]] = {"dns": dns_res}

    with DaemonThreadPoolExecutor(max_workers=4) as executor:
        tasks["ping"] = executor.submit(ping_host, host, ping_count, probe_timeout)
        tasks["ports"] = executor.submit(
            scan_ports,
            host,
            ports=target_ports,
            timeout=probe_timeout,
            max_workers=min(len(target_ports) or 1, 20),
        )
        if check_http:
            tasks["http"] = executor.submit(check_http_status, http_url, timeout)
        if check_ssl:
            tasks["ssl"] = executor.submit(check_ssl_certificate, host, ssl_port, timeout)

        future_to_name = {fut: name for name, fut in tasks.items()}
        try:
            for fut in as_completed(future_to_name):
                name = future_to_name[fut]
                try:
                    checks[name] = fut.result()
                except Exception as exc:
                    checks[name] = {
                        "type": name,
                        "target": host,
                        "status": "FAILED",
                        "latency_ms": None,
                        "success": False,
                        "error": str(exc),
                        "metadata": {},
                    }
        except KeyboardInterrupt:
            for f in future_to_name:
                f.cancel()
            try:
                executor.shutdown(wait=False, cancel_futures=True)
            except TypeError:
                executor.shutdown(wait=False)
            cleanup_thread_queues()
            raise

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    base_result["latency_ms"] = elapsed_ms
    base_result["metadata"]["checks"] = checks

    ping_ok = bool(checks["ping"].get("success")) if "ping" in checks else None
    open_ports = [
        p.get("port")
        for p in checks.get("ports", {}).get("metadata", {}).get("open_ports", [])
        if p.get("port") is not None
    ]
    http_status = (
        checks["http"].get("metadata", {}).get("status_code")
        if "http" in checks
        else None
    )
    http_ok = bool(checks["http"].get("success")) if "http" in checks else None
    ssl_ok = bool(checks["ssl"].get("success")) if "ssl" in checks else None

    base_result["metadata"]["summary"] = {
        "dns_ok": True,
        "ping_ok": ping_ok,
        "open_ports": open_ports,
        "http_status": http_status,
        "ssl_valid": ssl_ok,
    }

    enabled_outcomes = [x for x in (ping_ok, http_ok, ssl_ok) if x is not None]
    any_reachable = bool(open_ports) or any(enabled_outcomes)
    all_ok = all(enabled_outcomes) if enabled_outcomes else bool(open_ports)

    if all_ok:
        base_result["status"] = "SUCCESS"
        base_result["success"] = True
    elif any_reachable:
        base_result["status"] = "PARTIAL"
        base_result["success"] = True
        failed_parts = [
            k for k, ok in (("ping", ping_ok), ("http", http_ok), ("ssl", ssl_ok))
            if ok is False
        ]
        if failed_parts:
            base_result["error"] = f"Partial failure in: {', '.join(failed_parts)}"
    else:
        base_result["status"] = "FAILED"
        base_result["success"] = False
        base_result["error"] = "Host unreachable across ping, common ports, HTTP, and SSL probes"

    return base_result
