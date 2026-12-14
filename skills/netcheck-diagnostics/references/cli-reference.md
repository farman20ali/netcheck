# NetCheck CLI Reference

Verified exit codes, JSON result shapes, and live-captured outputs for NetCheck CLI subcommands.

> **Note on captured outputs:** All outputs were captured live on Windows in a local loopback
> environment. Timestamps are shown as `"<timestamp>"`, the port number used in a given capture
> appears as a real integer (e.g. `58904`), and host/process names are shown as
> `"<hostname>"` / `"<adapter-name>"` / `"<process>"` / `"<pid>"` where machine-specific.
> Error strings reflect the Windows platform; POSIX wording (e.g. `[Errno 111] Connection refused`)
> is expected on Linux/macOS but was not captured here.

---

## 1. Invocation Syntax & Fallback

```bash
netcheck <subcommand> [args] -f json
python -m netcheck <subcommand> [args] -f json
```

---

## 2. Exit Codes

| Exit Code | Constant | Meaning |
|:---:|---|---|
| `0` | `EXIT_OK` | All checks passed. |
| `1` | `EXIT_FAIL` | One or more checks failed or target unreachable. |
| `2` | `EXIT_BAD_ARGS` | Invalid arguments, unsupported flags, empty target list, or exceeded scan safety limits. |
| `3` | `EXIT_ERROR` | Unexpected internal exception. |
| `130` | `EXIT_INTERRUPT` | Killed by Ctrl+C / SIGINT. |

> **Note on exit code 2 (`EXIT_BAD_ARGS`):** Invalid port arguments (such as `abc` on `tcp` or `scan`,
> or `--top-ports 2000`) exit with code **2**. When `-f json` / `--json` is passed, structured
> error JSON is emitted on stdout.

---

## 3. Subcommand Reference & Captured Outputs

### `netcheck tcp`

#### A. Successful connection
- **Command:** `netcheck tcp 127.0.0.1 <port> -f json`
- **Exit code:** `0`
- **Output (example values, redacted from a real capture; `<port>` is a real integer):**
```json
{
  "check_date": "<timestamp>",
  "results": [
    {
      "status": "success",
      "host": "127.0.0.1",
      "port": 12345,
      "method": "socket",
      "latency_ms": 1.03,
      "timestamp": "<timestamp>"
    }
  ]
}
```
Top-level key is `"results"`. Each entry confirms a successful TCP three-way handshake.

#### B. Failed connection (port closed / refused)
- **Command:** `netcheck tcp 127.0.0.1 <port> -f json`
- **Exit code:** `1`
- **Output (example values, redacted from a real capture; `<port>` is a real integer):**
```json
{
  "check_date": "<timestamp>",
  "failures": [
    {
      "status": "failed",
      "host": "127.0.0.1",
      "port": 12345,
      "reason": "All connection attempts failed: 127.0.0.1 ([WinError 10061] No connection could be made because the target machine actively refused it)",
      "latency_ms": 2034.28,
      "timestamp": "<timestamp>"
    }
  ]
}
```
Top-level key is `"failures"`. Inspect `failures[0].reason` for the verbatim OS error.
Do not quote failed-TCP `latency_ms` as network latency.

#### C. Mixed result (some ports open, some closed)
- **Command:** `netcheck tcp 127.0.0.1 <open>,<closed> -f json`
- **Exit code:** `1`
- **Output (example values, redacted from a real capture):**
```json
{
  "check_date": "<timestamp>",
  "all_results": [
    {
      "status": "success",
      "host": "127.0.0.1",
      "port": 56461,
      "method": "socket",
      "latency_ms": 1.12,
      "timestamp": "<timestamp>"
    },
    {
      "status": "failed",
      "host": "127.0.0.1",
      "port": 19999,
      "reason": "All connection attempts failed: 127.0.0.1 ([WinError 10061] No connection could be made because the target machine actively refused it)",
      "latency_ms": 2029.45,
      "timestamp": "<timestamp>"
    }
  ]
}
```
Mixed results use the top-level key `"all_results"` (not `"results"` or `"failures"`).

#### D. Invalid port argument
- **Command:** `netcheck tcp 127.0.0.1 abc -f json`
- **Exit code:** `2`
- **Output (captured):**
```json
{
  "check_date": "<timestamp>",
  "failures": [
    {
      "status": "failed",
      "host": "127.0.0.1",
      "port": 0,
      "reason": "Invalid host or port specified: host='127.0.0.1' port='abc'",
      "latency_ms": null,
      "timestamp": "<timestamp>"
    }
  ]
}
```

---

### `netcheck dns`

- **Command:** `netcheck dns localhost -f json`
- **Exit code:** `0`
- **Output (example values, redacted from a real capture):**
```json
{
  "check_date": "<timestamp>",
  "type": "dns",
  "target": "localhost",
  "success": true,
  "error": null,
  "latency_ms": 48.33,
  "resolved_host": "localhost",
  "ips": [
    "::1",
    "127.0.0.1"
  ],
  "aliases": [
    "<hostname>"
  ],
  "reverse_dns": "<hostname>"
}
```
Additional flags: `netcheck dns --reverse <ip> -f json` (PTR lookup) and `netcheck dns --propagate <domain> -f json` (or `netcheck dns-propagation <domain> -f json`).

---

### `netcheck ping`

- **Command:** `netcheck ping 127.0.0.1 -c 2 -f json`
- **Exit code:** `0`
- **Output (example values, redacted from a real capture):**
```json
{
  "check_date": "<timestamp>",
  "type": "ping",
  "target": "127.0.0.1",
  "success": true,
  "error": null,
  "latency_ms": 0.0,
  "host": "127.0.0.1",
  "packets_sent": 2,
  "packets_received": 2,
  "packet_loss_pct": 0.0,
  "min_rtt_ms": 0.0,
  "avg_rtt_ms": 0.0,
  "max_rtt_ms": 0.0,
  "command_time_ms": 1071.66,
  "ping_output": "<ping command output>"
}
```
Top-level `latency_ms` equals parsed `avg_rtt_ms` (`null` on failure); total subprocess wall-clock time is in `command_time_ms`.

---

### `netcheck interfaces`

- **Command:** `netcheck interfaces -f json`
- **Exit code:** `0`
- **Output (example values, redacted from a real capture):**
```json
{
  "check_date": "<timestamp>",
  "type": "interfaces",
  "primary_ip": "192.0.2.10",
  "interfaces": {
    "<adapter-name>": {
      "ipv4": ["192.0.2.10"],
      "ipv6": [],
      "status": "UP",
      "active": true
    }
  },
  "gateway_ip": "192.0.2.1",
  "gateway_dev": null,
  "public_ip": "Unknown",
  "public_ip_checked": false,
  "all_interfaces_shown": false
}
```
`gateway_ip` comes from OS route tables and can be `null` if no default gateway is detected.

---

### `netcheck ports`

- **Command:** `netcheck ports -f json`
- **Exit code:** `0`
- **Output (example values, redacted from a real capture):**
```json
{
  "check_date": "<timestamp>",
  "type": "ports",
  "success": true,
  "error": null,
  "latency_ms": 0.0,
  "listening_ports": [
    {
      "proto": "TCP",
      "address": "0.0.0.0",
      "port": 12345,
      "process": "<process>",
      "pid": "<pid>"
    }
  ]
}
```
IPv6 listeners appear with the address in brackets (e.g. `"[::1]"`) and IPv4 listeners with the plain address (e.g. `"127.0.0.1"` or `"0.0.0.0"`).

---

### `netcheck http`

- **Command:** `netcheck http http://127.0.0.1:<port>/ -f json`
- **Exit code:** `0`
- **Output (example values, redacted from a real capture):**
```json
{
  "check_date": "<timestamp>",
  "type": "http",
  "target": "http://127.0.0.1:58904/",
  "success": true,
  "error": null,
  "latency_ms": 38.28,
  "status_code": 200,
  "redirect_url": null,
  "size_bytes": 2,
  "headers": {
    "server": "SimpleHTTP/0.6 Python/3.13.3",
    "date": "<date>",
    "content-type": "text/plain",
    "content-length": "2"
  },
  "dns_ms": 4.09,
  "connect_ms": 1.75,
  "tls_ms": null,
  "ttfb_ms": 31.94
}
```
> **Outbound reach:** `netcheck http` follows the URL as given and can reach internal hosts,
> localhost services, and external URLs. Disclose this to the user before running.

---

### `netcheck scan`

- **Command:** `netcheck scan 127.0.0.1 -p 58904,59999 -sV -f json`
- **Exit code:** `0`
- **Output (captured):**
```json
{
  "check_date": "<timestamp>",
  "type": "scan",
  "target": "127.0.0.1",
  "success": true,
  "error": null,
  "latency_ms": 2028.58,
  "ips": [
    "127.0.0.1"
  ],
  "open_ports": [
    {
      "port": 58904,
      "status": "OPEN",
      "service": "",
      "latency_ms": 1.24,
      "version": null,
      "banner": null
    }
  ],
  "closed_ports": [
    {
      "port": 59999,
      "status": "CLOSED",
      "service": "",
      "latency_ms": null
    }
  ],
  "filtered_ports": []
}
```
Flags: `-F` (top 100 ports), `--top-ports <N>` (max 1000), `-sV` / `--banner`, `--delay <seconds>`.

---

### `netcheck discover`

- **Command:** `netcheck discover 127.0.0.1/32 -t 0.5 -f json`
- **Exit code:** `0`
- **Output (captured, hostname redacted):**
```json
{
  "check_date": "<timestamp>",
  "type": "discover",
  "target": "127.0.0.1/32",
  "success": true,
  "error": null,
  "latency_ms": 113.92,
  "total_hosts": 1,
  "live_hosts": 1,
  "scan_time_ms": 113.92,
  "hosts": [
    {
      "ip": "127.0.0.1",
      "status": "UP",
      "method": "icmp",
      "latency_ms": 26.89,
      "hostname": "<hostname>"
    }
  ]
}
```

---

### `netcheck udp`

- **Command:** `netcheck udp 127.0.0.1 58904 -t 0.5 -f json`
- **Exit code:** `1` (ICMP port unreachable) or `0` (`OPEN_OR_FILTERED`)
- **Output (captured):**
```json
{
  "check_date": "<timestamp>",
  "type": "udp",
  "target": "127.0.0.1:58904",
  "success": false,
  "status": "FAILED",
  "error": "[WinError 10054] An existing connection was forcibly closed by the remote host",
  "latency_ms": 1.52,
  "host": "127.0.0.1",
  "port": 58904,
  "service": "",
  "ip": "127.0.0.1"
}
```
UDP silence is inherently ambiguous (`OPEN_OR_FILTERED` vs `CLOSED` / `FAILED`).

---

### `netcheck traceroute` & `netcheck mtr`

- **Command (`traceroute`):** `netcheck traceroute 127.0.0.1 -m 2 -t 1 -f json` (exit `0`)
```json
{
  "check_date": "<timestamp>",
  "type": "traceroute",
  "target": "127.0.0.1",
  "success": true,
  "error": null,
  "latency_ms": 47.7,
  "hops": [
    {
      "hop": 1,
      "ip": "127.0.0.1",
      "name": "<hostname>",
      "latency_ms": 0.81
    }
  ]
}
```
- **Command (`mtr`):** `netcheck mtr 127.0.0.1 -c 1 -m 2 -t 1 -f json` (exit `0`)
```json
{
  "check_date": "<timestamp>",
  "type": "mtr",
  "target": "127.0.0.1",
  "success": true,
  "error": null,
  "latency_ms": null,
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
  ],
  "host": "127.0.0.1"
}
```

---

### `netcheck diagnose`

- **Command:** `netcheck diagnose http://127.0.0.1:58904/ -p 58904 --no-ssl -c 1 -t 1 -f json`
- **Exit code:** `0` (`SUCCESS` or `PARTIAL`), `1` (`FAILED`), `2` (`EXIT_BAD_ARGS`)
- **Output (captured, truncated ping output):**
```json
{
  "check_date": "<timestamp>",
  "type": "diagnose",
  "target": "http://127.0.0.1:58904/",
  "status": "SUCCESS",
  "success": true,
  "error": null,
  "latency_ms": 194.41,
  "ips": [
    "127.0.0.1"
  ],
  "host": "127.0.0.1",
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
```

---

### Other subcommands
- `netcheck ssl <host> [port] -f json`: TLS certificate validity, SANs, cipher, and expiry.
- `netcheck whois <target> -f json`: RDAP/WHOIS lookup (makes outbound registrar requests).
- `netcheck preset <name> -f json` / `netcheck preset --list`: Named endpoint presets.
- `netcheck skill install --agent <claude|cursor|copilot|antigravity> [--scope project|user]`: Installs this agent skill (do not run without user request).
