# NetCheck MCP Tool Reference

Details the 14 registered MCP tools, their schemas, and live-captured payloads.

> **Note on captured outputs:** All payloads were captured live on Windows in a local loopback
> environment. Timestamps appear as `"<timestamp>"`, port numbers are real integers,
> and machine-specific names are shown as `"<hostname>"` / `"<adapter-name>"` / `"<process>"` / `"<pid>"`.
> Error strings reflect the Windows platform; POSIX wording is expected on Linux/macOS
> but was not captured here.

---

## 1. Protocol Architecture & Tool Execution

NetCheck runs a zero-dependency JSON-RPC 2.0 stdio MCP server (`protocolVersion: 2024-11-05`).

### Tool-Name Prefixes
Some clients add a prefix to tool names, for example `mcp__<server>__<tool>` or `<server>_<tool>`.
Always match any tool whose name ends with one of the 14 base names (tool names themselves contain underscores).

### Result Structure
Every tool execution returns:
```json
{
  "content": [
    {
      "type": "text",
      "text": "<JSON_STRING>"
    }
  ]
}
```
When a network check fails (`success: false` or `status: "FAILED"`), or when a safety limit / invalid argument / unknown tool is encountered, the server sets `"isError": true` on the MCP result alongside the payload. Always parse `content[0].text` as JSON to inspect verbatim errors and metadata.

## 2. All Registered MCP Tools (14 Tools)

Registered MCP tools:

| Tool Base Name | Description | Required | Optional |
|---|---|---|---|
| `check_tcp_connectivity` | TCP reachability (host + port, accepts ranges/CIDRs, max 256 checks) | `host`, `port` | `timeout` (5.0), `retries` (1) |
| `check_http_status` | HTTP status, latency, waterfall timings, size, redirects | `url` | `timeout` (5.0) |
| `check_ssl_certificate` | SSL/TLS cert validity and expiry | `host` | `port` (443), `timeout` (5.0) |
| `dns_lookup` | IPv4/IPv6 resolution, optional reverse PTR or propagation | `host` | `timeout` (5.0), `reverse` (false), `propagate` (false) |
| `ping_host` | ICMP ping for RTT and packet loss | `host` | `count` (4), `timeout` (2.0) |
| `get_network_interfaces` | Local interfaces, IPs, primary interface | -- | -- |
| `get_listening_ports` | Local listening TCP sockets, processes, PIDs | -- | -- |
| `get_public_ip` | Public WAN IP via external lookup | -- | `timeout` (3.0) |
| `traceroute` | Network hop trace | `host` | `max_hops` (30), `timeout` (2.0) |
| `scan_ports` | Concurrent TCP port scan with tri-state & optional banners | `host` | `ports` (int[]), `fast` (false), `top_ports` (int), `banner` (false), `delay` (0.0), `timeout` (1.5), `max_workers` (20) |
| `whois_lookup` | RDAP/WHOIS registrar lookup | `target` | -- |
| `check_udp` | UDP probe check | `host`, `port` | `timeout` (3.0) |
| `run_mtr` | MTR-style hop-by-hop latency and packet-loss | `host` | `count` (3), `max_hops` (30), `timeout` (2.0) |
| `diagnose_host` | Combined DNS, ping, ports, HTTP, and SSL check | `target` | `ports` (int[]), `check_http` (true), `check_ssl` (true), `ping_count` (2), `timeout` (3.0) |

---

## 3. Live Captured Payloads

### A. `check_tcp_connectivity` -- Successful connection
- **Call:** `check_tcp_connectivity(host="127.0.0.1", port="<port>")`
- **Payload (example values, redacted from a real capture; `<port>` in the call is a real integer):**
```json
[
  {
    "type": "tcp",
    "target": "127.0.0.1:12345",
    "status": "SUCCESS",
    "latency_ms": 1.03,
    "success": true,
    "error": null,
    "metadata": {
      "host": "127.0.0.1",
      "port": 12345,
      "ip": "127.0.0.1",
      "resolved": true,
      "method": "socket",
      "service": ""
    }
  }
]
```

### B. `check_tcp_connectivity` -- Port closed / refused
- **Call:** `check_tcp_connectivity(host="127.0.0.1", port="<port>")`
- **Payload (`isError: true`):**
```json
[
  {
    "type": "tcp",
    "target": "127.0.0.1:12345",
    "status": "FAILED",
    "latency_ms": 2034.28,
    "success": false,
    "error": "All connection attempts failed: 127.0.0.1 ([WinError 10061] No connection could be made because the target machine actively refused it)",
    "metadata": {
      "host": "127.0.0.1",
      "port": 12345,
      "ip": "127.0.0.1",
      "resolved": true,
      "method": "socket",
      "service": ""
    }
  }
]
```
> **Note on failed-TCP timing:** On Windows, a 1.0 s timeout may abort as `timed out` before the OS reports refusal (`[WinError 10061]`). Never report failed-TCP `latency_ms` as network latency.

### C. `dns_lookup` -- Successful localhost resolution
- **Call:** `dns_lookup(host="localhost")`
- **Payload (captured, hostname redacted):**
```json
{
  "type": "dns",
  "target": "localhost",
  "status": "SUCCESS",
  "latency_ms": 40.92,
  "success": true,
  "error": null,
  "ips": [
    "127.0.0.1",
    "::1"
  ],
  "metadata": {
    "resolved_host": "localhost",
    "ips": [
      "127.0.0.1",
      "::1"
    ],
    "aliases": [
      "<hostname>"
    ],
    "reverse_dns": "<hostname>"
  }
}
```
Both top-level `ips` and `metadata.ips` are populated. Pass `reverse=true` for PTR lookups or `propagate=true` to compare public resolvers.

### D. `ping_host` -- Successful loopback ping
- **Call:** `ping_host(host="127.0.0.1", count=2)`
- **Payload (captured, `ping_output` trimmed):**
```json
{
  "type": "ping",
  "target": "127.0.0.1",
  "status": "SUCCESS",
  "latency_ms": 0.0,
  "success": true,
  "error": null,
  "metadata": {
    "host": "127.0.0.1",
    "packets_sent": 2,
    "packets_received": 2,
    "packet_loss_pct": 0.0,
    "min_rtt_ms": 0.0,
    "avg_rtt_ms": 0.0,
    "max_rtt_ms": 0.0,
    "command_time_ms": 1107.57,
    "ping_output": "<ping command text trimmed>"
  }
}
```
`latency_ms` equals `avg_rtt_ms`; total subprocess time is in `metadata.command_time_ms`.

### E. `get_network_interfaces` & `get_listening_ports`
- **`get_network_interfaces()`** (redacted IPs):
```json
{
  "type": "interfaces",
  "target": "interfaces",
  "status": "SUCCESS",
  "latency_ms": 0.0,
  "success": true,
  "error": null,
  "metadata": {
    "primary_ip": "192.0.2.1",
    "interfaces": {
      "<adapter-name-1>": {
        "ipv4": ["192.0.2.1"],
        "ipv6": [],
        "status": "UP",
        "active": true
      }
    },
    "gateway_ip": "192.0.2.254",
    "gateway_dev": null,
    "public_ip": "Unknown",
    "public_ip_checked": false,
    "all_interfaces_shown": false
  }
}
```
- **`get_listening_ports()`** (redacted):
```json
{
  "type": "ports",
  "target": "ports",
  "status": "SUCCESS",
  "latency_ms": 0.0,
  "success": true,
  "error": null,
  "metadata": {
    "listening_ports": [
      {
        "proto": "TCP",
        "address": "127.0.0.1",
        "port": 58904,
        "process": "<process>",
        "pid": "<pid>"
      }
    ]
  }
}
```

### F. `check_http_status` -- Successful HTTP check with waterfall timings
- **Call:** `check_http_status(url="http://127.0.0.1:58904/")`
- **Payload (captured):**
```json
{
  "type": "http",
  "target": "http://127.0.0.1:58904/",
  "status": "SUCCESS",
  "latency_ms": 43.82,
  "success": true,
  "error": null,
  "metadata": {
    "status_code": 200,
    "redirect_url": null,
    "size_bytes": 2,
    "headers": {
      "server": "SimpleHTTP/0.6 Python/3.13.3",
      "date": "<date>",
      "content-type": "text/plain",
      "content-length": "2"
    },
    "dns_ms": 0.17,
    "connect_ms": 0.77,
    "tls_ms": null,
    "ttfb_ms": 42.3
  }
}
```

### G. `scan_ports` -- Tri-state port scan with `banner=True`
- **Call:** `scan_ports(host="127.0.0.1", ports=[58904, 59999], banner=True)`
- **Payload (captured):**
```json
{
  "type": "scan",
  "target": "127.0.0.1",
  "status": "SUCCESS",
  "latency_ms": 1520.9,
  "success": true,
  "error": null,
  "metadata": {
    "open_ports": [
      {
        "port": 58904,
        "status": "OPEN",
        "service": "",
        "latency_ms": 0.66,
        "version": null,
        "banner": null
      }
    ],
    "closed_ports": [],
    "filtered_ports": [
      {
        "port": 59999,
        "status": "FILTERED",
        "service": "",
        "latency_ms": null
      }
    ],
    "ips": [
      "127.0.0.1"
    ]
  }
}
```

### H. `traceroute`, `check_udp`, `run_mtr`
- **`traceroute(host="127.0.0.1", max_hops=2, timeout=1.0)`**:
```json
{
  "type": "traceroute",
  "target": "127.0.0.1",
  "status": "SUCCESS",
  "latency_ms": 2.03,
  "success": true,
  "error": null,
  "metadata": {
    "hops": [
      {
        "hop": 1,
        "ip": "127.0.0.1",
        "name": "<hostname>",
        "latency_ms": 0.26
      }
    ],
    "method": "native"
  }
}
```
- **`check_udp(host="127.0.0.1", port=58904, timeout=0.5)`** (`isError: true` when closed):
```json
{
  "type": "udp",
  "target": "127.0.0.1:58904",
  "status": "FAILED",
  "success": false,
  "latency_ms": 0.32,
  "error": "[WinError 10054] An existing connection was forcibly closed by the remote host",
  "metadata": {
    "host": "127.0.0.1",
    "port": 58904,
    "service": "",
    "ip": "127.0.0.1"
  }
}
```
- **`run_mtr(host="127.0.0.1", count=1, max_hops=2, timeout=1.0)`**:
```json
{
  "type": "mtr",
  "target": "127.0.0.1",
  "status": "SUCCESS",
  "success": true,
  "latency_ms": null,
  "error": null,
  "metadata": {
    "host": "127.0.0.1",
    "hops": [
      {
        "hop": 1,
        "ip": "*",
        "name": "*",
        "loss_pct": 100.0,
        "sent": 1,
        "recv": 0,
        "min_ms": null,
        "avg_ms": null,
        "max_ms": null
      }
    ]
  }
}
```

### I. `diagnose_host` -- Combined host check
- **Call:** `diagnose_host(target="http://127.0.0.1:58904/", ports=[58904], check_ssl=False, ping_count=1, timeout=1.0)`
- **Payload (captured, `checks` summarized):**
```json
{
  "type": "diagnose",
  "target": "http://127.0.0.1:58904/",
  "status": "SUCCESS",
  "latency_ms": 95.4,
  "success": true,
  "error": null,
  "ips": [
    "127.0.0.1"
  ],
  "metadata": {
    "host": "127.0.0.1",
    "ips": [
      "127.0.0.1"
    ],
    "summary": {
      "dns_ok": true,
      "ping_ok": true,
      "open_ports": [
        58904
      ],
      "http_status": 200,
      "ssl_valid": null
    },
    "checks": {}
  }
}
```

### J. Error handling & invalid inputs
- **Unknown tool name:** returns `"isError": true` with `"Unknown tool: <name>"`.
- **Empty/invalid `check_tcp_connectivity` port:** returns `"[]"` (`isError` not set; empty array means no check ran).
- **Empty `dns_lookup` host:** returns `"isError": true` with `{"status": "FAILED", "success": false, "error": "Empty host target", "ips": []}`.
- **Safety cap violations** (`check_tcp_connectivity` > 256 checks, `scan_ports` > 1000 ports, `diagnose_host` > 100 ports): returns `"isError": true` with limit message.

### External-target tools (not captured in loopback run)
`check_ssl_certificate`, `get_public_ip`, and `whois_lookup` require external or TLS endpoints and were omitted from the local loopback capture; see their schemas in Section 2.

---

## 4. `netcheck mcp` Subcommand

- `netcheck mcp install`: prints a JSON config snippet to stdout and shows the detected Claude Desktop config file path (read-only; does not modify files).
- `netcheck mcp status`: spawns the MCP server in a subprocess, sends an `initialize` request, and prints a health result.
