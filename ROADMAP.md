# NetCheck: Next Steps and Roadmap

Oct 2026 · Project Roadmap

## Where things stand

The core executor, safe interrupt handling, Phase 1 bugfixes, Phase 2 native port intelligence, Phase 3 deep diagnostics, unified CLI/MCP schema, `diagnose_host`, and `netcheck skill install` are implemented; the test suite passes 448 tests (1 skipped).

| Area | Status | Evidence |
| --- | --- | --- |
| Graceful Ctrl+C Interrupts | **Done** | `DaemonThreadPoolExecutor` and `cleanup_thread_queues` eliminate hangs |
| Phase 1 Bugfixes (1, 2, 3, 4, 8, 9) | **Done** | Preset CLI, Exit code 2 JSON, scan bounds, tri-state ports, MCP `isError`, `sync_version()` cleaned |
| Phase 2 Port Intelligence | **Done** | Top 100/1000 ports, banner grabbing (`-sV` incl. Postgres), rate-limiting (`--delay`) |
| Phase 3 Subnet Discovery & Deep Diagnostics | **Done** | `discover`, HTTP waterfall, DNS propagation & PTR, MCP `check_udp` & `run_mtr` |
| Phase 4 Schema, `diagnose_host`, Skill Installer & Docs | **Done** | Unified `latency_ms`/`ips`, `diagnose_host`, `netcheck skill install`, live captures, updated `README.md` |
| Skill content (SKILL.md, two references) | **Done** | 14 registered MCP tools with parity tests & verified loopback captures |
| Tests | Done locally | **448 passed, 1 skipped** |
| Reproducible ZIP | **Done (cross-OS)** | sha256 `9164851c…901c` identical on Windows and Ubuntu CI |
| Release job `package-skill` | **Done** | Ran on `v3.0.0`; attached `netcheck-diagnostics-3.0.0.zip` |
| Python 3.8 support | **Done** | CI runs 3.10–3.13 + `uv` matrix for 3.8/3.9 |
| Linux/macOS error strings | Unverified | All captures are Windows loopback |
| Agent re-test on 3.0.0 | Not done | Ready for clean-install validation before tagging `v3.0.0` |
| Agensi listing | Not started | Terms and security page unread |

## Next Up: Release v3.0.0 & Phase 5 (Nmap Execution Layer, v3.1.0+)

With Phase 4 engineering tasks complete, the immediate next focus is:
1. **Cross-OS CI & Clean-Install Validation**: Verify Python 3.8–3.12 CI matrix, cross-OS skill ZIP sha256, and end-to-end agent test.
2. **Release `v3.0.0`**: Run `--sync-version 3.0.0`, write `RELEASE_NOTES_V3.0.0.md`, tag `v3.0.0`, and submit skill ZIP to Agensi.
3. **Phase 5 (`v3.1.0+`)**: Optional Nmap execution layer (`--engine [native|nmap|auto]`, `--deep`).

## Known bugs and drift

Nine items found while testing; file each as a GitHub issue. Severity is my judgement from the captures.

| # | Issue | Severity | Where seen | Status |
| --- | --- | --- | --- | --- |
| 0 | Unhandled KeyboardInterrupt / thread hang on Ctrl+C | Critical | CLI batch/scan | **Fixed** (`DaemonThreadPoolExecutor`) |
| 1 | `netcheck preset` is broken | High | CLI | **Fixed** (wired preset subcommands & tests) |
| 2 | Invalid port exits 1 with no JSON; README says exit 2 | Medium | CLI `tcp` | **Fixed** (exits 2 `EXIT_BAD_ARGS` with JSON support) |
| 3 | Port and host ranges are unbounded in MCP `scan_ports` and CLI `scan` | High (safety) | MCP, CLI | **Fixed** (bounded <=1000 ports and <=256 hosts) |
| 4 | A 1 s timeout reports "timed out" for a refused port; 3 s reports refused | Medium | Windows | **Fixed** (Tri-State `OPEN`/`CLOSED`/`FILTERED` handling) |
| 5 | `ping` `latency_ms` is total command time, not round-trip time | Medium | CLI, MCP | **Fixed** (`latency_ms` = `avg_rtt_ms`; `command_time_ms` in metadata) |
| 6 | Failed MCP results include `latency_ms`; failed CLI JSON does not | Low | Schema consistency | **Fixed** (`latency_ms` included across CLI JSON formatters) |
| 7 | `dns` returns `ips` top level in the CLI but `metadata.ips` in MCP | Low | Schema consistency | **Fixed** (`ips` exposed at top level in both CLI JSON and MCP) |
| 8 | MCP failures never set `isError`; only unknown tool names do | Medium | MCP | **Fixed** (sets `isError: true` on check failures) |
| 9 | A stale `netcheck` binary on PATH shadows the checkout (reported 2.4.0 vs 2.5.0); the `server.py` entry in `sync_version()` is dead code | Low | Dev setup | **Fixed** (dead `server.py` entry removed from `sync_version()`) |

Items 0 to 9 are resolved.

## Gaps in MCP and skill coverage

The MCP server exposes 11 tools, and two CLI diagnostics, `udp` and `mtr`, have no MCP tool yet.

**Product gaps**

- No MCP tool for `udp` or `mtr` (Planned for Phase 3).
- ~~MCP failures do not set `isError`~~ (**Fixed** in v2.5.1).
- ~~No input bounds on scan targets~~ (**Fixed** in v2.5.1).
- No structured way to run several checks in one call (batch) (Planned for Phase 4 `diagnose_host`).

**Skill and docs gaps**

- Uncaptured payloads: CLI `ssl`, `traceroute`, `scan`, `whois`, `mtr`, `udp`; MCP `check_ssl_certificate`, `get_listening_ports`, `get_public_ip`, `traceroute`, `scan_ports`, `whois_lookup`.
- All captures are Windows loopback; Linux and macOS error text is unseen.
- Tested in one agent only, on 2.4.0.
- Main README has no "Use with AI agents" section.
- Install is manual copy; no `netcheck skill install` command (deferred on purpose).

## Comparable tools

The network tooling ecosystem spans specialized CLI scanners, probe networks, and AI agent MCP servers. NetCheck occupies a unique space: zero dependencies, one unified package serving both a CLI and an MCP server, and a vendor-neutral skill with safety guardrails.

| Tool | What it is | Has, NetCheck does not | NetCheck Strategy |
| --- | --- | --- | --- |
| **Nmap** | Gold-standard port & vulnerability scanner | SYN stealth scan (`-sS`), service/version detection (`-sV`), OS fingerprinting (`-O`), top-ports ranking (`--top-ports`), host discovery (`-sn`), timing templates (`-T0`-`-T5`), NSE Lua scripts | **Adopt user-mode features**: Tri-state port status (`OPEN`/`CLOSED`/`FILTERED`), pure-Python banner grabbing, top-port frequency lists, host discovery sweep, rate-limiting. **Reject raw-packet features** (`-sS`, `-O`) requiring root/libpcap. |
| **Naabu / Masscan** | High-performance port scanners | Extreme concurrency, SYN packet generation, fast port discovery | **Adopt heuristics**: adaptive worker pooling and connection timeout tuning for TCP connect scans without dropping packets. |
| **ProjectDiscovery `httpx`** | Deep HTTP probing & tech detection | Multi-phase timing (DNS, TCP, TLS, TTFB), HTTP title extraction, tech stack headers (`Server`, `X-Powered-By`), response hashes | **Adopt for `netcheck http`**: HTTP waterfall timing and banner metadata extraction using Python standard library. |
| [Sounding MCP](https://glama.ai/mcp/servers/seayniclabs/sounding) | 14-tool network MCP server | `http_check` with DNS, connect, TLS and TTFB timings; `dns_propagation` across 5 resolvers; `reverse_dns`; `speed_test`; `subnet_scan` limited to RFC 1918 up to /20; SSRF protection and scan rate limit | **Adopt**: HTTP waterfall, DNS propagation, reverse DNS, and RFC 1918 CIDR safety bounds. |
| [Globalping MCP](https://www.flowhunt.io/mcp-servers/globalping) | MCP front end to a hosted probe network | Runs ping, traceroute, dns, mtr and http from probes in many locations; `locations`, `limits`, `getMeasurement`; API rate limits and a key | Out of scope for standalone local zero-dependency tool. |
| **Prometheus blackbox_exporter** | Probe service for monitoring | Scheduled HTTP, TCP, ICMP and DNS probes exported as metrics; reusable probe modules | Future export format (`--format prometheus`). |
| **Trippy / MTR** | Path tracing tools | Per-hop loss and jitter over time, multi-path discovery, TUI, GeoIP and AS data | CLI `mtr` already implemented; expose to MCP server. |

---

## Nmap Integration Strategy: What We Can & Should Implement

Nmap's power comes from two distinct layers:
1. **Raw-packet / Kernel-level features** (requires `root` / `Administrator` / `CAP_NET_RAW` / WinPcap/Npcap driver).
2. **Protocol & Port Diagnostic Intelligence** (runs over standard sockets in user space).

### Architectural Boundary: Preserve NetCheck's Core Identity
NetCheck must **never** require root privileges, C compilation, or external packet-capture drivers. It must remain:
- **100% pure Python 3.8+** with **zero external dependencies**.
- Installable via standard `pipx install netcheckx` or `pip install netcheckx` on Linux, macOS, and Windows.
- Unprivileged user-mode safe for restricted environments (Docker, cloud sandboxes, AI agent runners).
- Fast and structured with dual CLI and MCP interfaces.

### Core Nmap & Modern Tool Features to Implement:

1. **Tri-State Port Status (`OPEN`, `CLOSED`, `FILTERED`)**:
   - Currently, NetCheck treats any failed connection as `CLOSED`. In reality, network behavior distinguishes firewall drops from active port rejections:
     - `OPEN`: 3-way handshake established (`socket.connect()` succeeds).
     - `CLOSED`: Target host actively rejected the connection (RST packet received; `ConnectionRefusedError` / `WSAECONNREFUSED`).
     - `FILTERED`: Packets dropped by a firewall, NAT, or router (timeout reached without RST; `socket.timeout` / `TimeoutError` or ICMP unreachable).
   - This fixes Bug #4 and turns `netcheck scan` into a genuine firewall diagnostic tool.

2. **Safe Service & Version Detection (`-sV` Banner Grabbing)**:
   - Move beyond static port-to-service mapping (`80` = `"http"`). For open ports, send lightweight non-destructive protocol probes:
     - **HTTP/HTTPS (80, 443, 8080, 8443, etc.)**: Send `HEAD / HTTP/1.1\r\nHost: <host>\r\n\r\n`. Extract `Server`, `X-Powered-By`, and HTML `<title>`.
     - **SSH (22, 2222)**: Read initial server identification string (e.g. `SSH-2.0-OpenSSH_8.9p1 Ubuntu`).
     - **FTP (21)**: Read initial welcome banner (`220 ...`).
     - **SMTP/ESMTP (25, 587, 465)**: Read greeting banner (`220 mail.example.com ESMTP Postfix`).
     - **MySQL (3306)**: Read initial server handshake packet (contains server version string like `8.0.35`).
     - **Redis (6379)**: Send `PING\r\n` (receives `+PONG` or `-NOAUTH`).
     - **PostgreSQL (5432)**: Send standard SSLRequest probe.
   - Result: returns accurate, empirically verified service and version strings.

3. **Nmap Empirical Top-Ports Ranking (`--top-ports 100`, `--top-ports 1000`, `-F`)**:
   - Replace the arbitrary 50-port list with empirical Internet port frequency distributions published by Nmap.
   - Add CLI convenience flags: `-F` (Fast scan: top 100 ports) and `--top-ports <N>`.

4. **Host Discovery Sweep (`netcheck discover` / `sweep` - Nmap `-sn`)**:
   - Subnet scanner to find active hosts on local or remote subnets (`192.168.1.0/24`).
   - Uses multi-vector probing: concurrent ICMP ping + TCP connect probe to common ports (80, 443, 22) for hosts blocking ICMP.

5. **Timing Templates & Rate-Limiting (`-T1` to `-T5`, `--delay`, `--rate-limit`)**:
   - Configurable delay between socket connection dispatches to prevent flooding embedded network devices, hitting IDS/WAF tripwires, or exhausting file descriptors.

6. **HTTP Timing Waterfall (from `httpx` & Sounding MCP)**:
   - Provide granular phase latency: DNS resolution (`dns_ms`), TCP handshake (`connect_ms`), TLS negotiation (`tls_ms`), and Time to First Byte (`ttfb_ms`).

---

## Feature ideas, ranked

Ranked by diagnostic value, safety, and alignment with the zero-dependency architecture.

| Rank | Feature | Why | Value | Effort | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Bound scan inputs (max ports, no broad CIDR by default) in MCP & CLI | Closes bug 3; safety rule preventing runaway scans | High | Low | **Done** |
| 2 | Set `isError` on failed MCP checks | Lets AI clients distinguish failure from success | High | Low | **Done** |
| 3 | Tri-State Port Classification (`OPEN`, `CLOSED`, `FILTERED`) | Accurately reveals firewalls vs closed services; fixes bug 4 | High | Low | **Done** |
| 4 | Safe Service & Version Detection (Banner Grabbing `-sV`) | Replaces static guessing with verified service & server strings | High | Medium | **Done** |
| 5 | Empirical Top-Ports Lists (`--top-ports 100/1000`, `-F`) | Standardized port coverage based on real Internet frequency | High | Low | **Done** |
| 6 | Timing & Rate-Limiting (`--delay`) | Protects fragile devices and prevents IDS/WAF blocking | Medium | Low | **Done** |
| 7 | Host Discovery Sweep (`netcheck discover` / `sweep`) | Finds live hosts across subnets without third-party tools | High | Medium | **Done** |
| 8 | HTTP timing waterfall (DNS, connect, TLS, TTFB) | Most requested HTTP diagnostic feature; detects server slowdowns | High | Medium | **Done** |
| 9 | Multi-resolver DNS propagation | Checks DNS changes across Google, Cloudflare, Quad9, OpenDNS | Medium | Low | **Done** |
| 10 | Reverse DNS (`PTR` lookups) | Completes DNS intelligence toolkit | Medium | Low | **Done** |
| 11 | MCP tools for `udp` and `mtr` | Closes the CLI-only gap; allows AI agents to run UDP & MTR | High | Medium | **Done** |
| 12 | Unified result schema (shared `ips`, `latency_ms` rules) | Fixes bugs 6 and 7; predictable JSON for CLI & MCP | Medium | Medium | Planned (Phase 4) |
| 13 | Batch diagnostic tool: run several checks in one call | Fewer round trips for AI agents during full system checks | Medium | Medium | Planned (Phase 4) |
| 14 | `netcheck skill install --agent <name>` | Automated installation into Claude Code, Cursor, Copilot | Medium | Medium | Planned (Phase 4) |

---

## Roadmap

A structured 5-phase progression towards **NetCheck 3.0** and **3.1**:

```mermaid
flowchart TD
    subgraph CoreNative["Native Foundation (Phases 1-4: NetCheck 3.0)"]
        subgraph Phase1["Phase 1: Verify & Stabilize (v2.5.1)"]
            P1A[Confirm CI Green & Cross-OS ZIP Hash] --> P1B[Fix Bugs 1-4 & 8]
            P1B --> P1C[Enforce Scan Input Bounds]
        end

        subgraph Phase2["Phase 2: Native Port Intelligence (v2.6.0)"]
            P2A[Tri-State Detection: OPEN / CLOSED / FILTERED] --> P2B[Empirical Top-Ports: --top-ports 100/1000, -F]
            P2B --> P2C[Pure-Python Banner Grabbing -sV]
        end

        subgraph Phase3["Phase 3: Subnet Discovery & Deep Diagnostics (v2.7.0)"]
            P3A[Host Discovery Sweep: netcheck discover] --> P3B[HTTP Waterfall: DNS / Connect / TLS / TTFB]
            P3B --> P3C[Multi-Resolver DNS Propagation & Reverse DNS]
            P3C --> P3D[MCP Tools for UDP & MTR]
        end

        subgraph Phase4["Phase 4: Agent & MCP Parity, Release v3.0"]
            P4A[Unified Schema & Batch Diagnostic Tool] --> P4B[Update Skill, Captures & Parity Tests]
            P4B --> P4C[netcheck skill install Helper]
            P4C --> P4D[Full Multi-Platform Release v3.0]
        end

        Phase1 --> Phase2
        Phase2 --> Phase3
        Phase3 --> Phase4
    end

    subgraph TopLayer["Top-Layer Ecosystem (Phase 5: NetCheck 3.1+)"]
        subgraph Phase5["Phase 5: Nmap as an Execution Layer (v3.1.0)"]
            P5A[Nmap Provider Adapter: xml.etree.ElementTree Parser] --> P5B[Capability Router: --deep / --engine nmap]
            P5B --> P5C[Auto-Detection & Graceful Fallback to Native]
            P5C --> P5D[MCP Extended Schema: OS Detect, Raw SYN, CVE Scripts]
        end
        Phase4 --> Phase5
    end
```

### Phase 1: Verify & Stabilize (Target: v2.5.1)
- **Do-Next Items**:
  1. Confirm CI run green across Python 3.8-3.12 and Linux/macOS/Windows.
  2. Verify ZIP reproducibility hash across all OS runners.
  3. Re-run manual agent validation on clean install.
  4. Fix doc drift and fragile assertions in `test_package_skill.py`.
- **Bugfixes**:
  - [x] Fix `netcheck preset` (Bug #1).
  - [x] Invalid port exits 2 with JSON support (Bug #2).
  - [x] Enforce bounds on scan ports (max 1000 ports by default) and IP ranges (max /24 CIDR) in CLI and MCP (Bug #3).
  - [x] Set `isError: true` on MCP tool execution failures (Bug #8).
- **Gate**: All CI jobs green, reproducible ZIP confirmed, safety bounds covered by unit tests.

### Phase 2: Native Port Intelligence (Target: v2.6.0)
- **Tri-State Classification**:
  - [x] Differentiate `ConnectionRefusedError` (CLOSED) from `socket.timeout` (FILTERED) in `port_scanner.py` and `tcp.py`.
- **Top-Ports Integration**:
  - [x] Embed empirical Top 100 and Top 1000 frequency lists in `netcheck/utils/services.py`.
  - [x] Add `-F` (fast 100 ports) and `--top-ports <N>` flags to `netcheck scan`.
- **Pure-Python Banner Grabbing & Service Detection (`-sV`)**:
  - [x] Create `netcheck/utils/banners.py` with safe protocol probes for HTTP, SSH, FTP, SMTP, MySQL, Redis, and Postgres.
  - [x] Add `--banner` / `-sV` flag to CLI and include `detected_service`, `version`, and `banner` in scan metadata.
- **Timing & Rate Limiting**:
  - [x] Add `--delay` to prevent socket starvation or target overload.
- **Gate**: High test coverage across banner probes (mocked sockets), clean CLI text/JSON output, zero external dependencies preserved.

### Phase 3: Subnet Discovery & Deep Diagnostics (Target: v2.7.0)
- **Host Discovery Sweep (`netcheck discover <CIDR>`)**:
  - [x] Concurrent multi-probe sweep: fast ICMP ping + TCP connect probe to 80, 443, 22.
  - [x] Return active hosts, latency, and resolved hostnames.
- **HTTP Waterfall Timing**:
  - [x] Enhance `netcheck http` to measure DNS resolution, TCP connect, TLS handshake, and TTFB using `http.client` and `ssl`.
- **DNS Expansion**:
  - [x] `netcheck dns-propagation <domain>`: query Google (8.8.8.8), Cloudflare (1.1.1.1), Quad9 (9.9.9.9), and OpenDNS (208.67.222.222).
  - [x] `netcheck dns --reverse <ip>` (PTR records).
- **MCP Tool Coverage**:
  - [x] Implement MCP tools for `udp` and `mtr`.
- **Gate**: Parity test updated, all new tools return standard envelope JSON, CLI subcommands complete.

### Phase 4: Agent & MCP Parity, Release (Target: v3.0.0)
- **Unified Schema & Batch Tool**:
  - [x] Unify result schema across CLI and MCP (`latency_ms`, `ips`, `metadata`).
  - [x] Add `diagnose_host` batch MCP tool (and `netcheck diagnose` CLI subcommand).
- **Agent Skill & Doc Parity**:
  - [x] Add captures for new tools to `mcp-reference.md` and `cli-reference.md`.
  - [x] Update `SKILL.md` and `README.md` with new tools, schema notes, and AI agent setup.
  - [x] Add `netcheck skill install --agent [claude|cursor|copilot|antigravity]` convenience installer.
- **Release**:
  - [x] Sync version to `3.0.0`, update `CHANGELOG.md`, `RELEASE_NOTES_V3.0.0.md`, `PRIVACY.md`, and WinGet `1.28.0` manifests.
  - [ ] Tag `v3.0.0`, publish packages to PyPI, Homebrew, Snap, Deb, Winget, and Chocolatey, and list the verified skill ZIP on Agensi.
- **Gate**: Full CI green, release workflow succeeds, agent passes all diagnostic evaluation scenarios.

---

### Phase 5: Nmap as an Execution Layer (Target: v3.1.0+)
*Positioning NetCheck as the top-level orchestration layer over specialized engines.*

- **Order of Execution**: Implemented strictly **after** Phases 1–4 are complete, ensuring NetCheck's native zero-dependency core is solid first.
- **Nmap Provider Adapter (`netcheck/providers/nmap.py`)**:
  - Detects local Nmap binary using `shutil.which("nmap")`.
  - Executes Nmap with XML output flag (`-oX -`), parsing the stream via Python's standard `xml.etree.ElementTree` (no external libraries needed).
  - Normalizes Nmap findings into NetCheck's standard JSON envelope.
- **Capability Router & Flags**:
  - Add `--engine [native|nmap|auto]` (default: `auto`).
  - Add `--deep` flag to `netcheck scan`: if Nmap is present and privileged, runs SYN stealth (`-sS`) + OS detection (`-O`) + NSE safe scripts (`-sC`).
- **Graceful Fallback**:
  - If `--deep` or `--engine nmap` is invoked on a system without Nmap (or in unprivileged containers), NetCheck issues a clean notice and gracefully executes the native pure-Python engine without erroring out.
- **AI Agent Power**:
  - Exposes deep scanning to AI agents via MCP with safety boundaries, so LLMs do not need to construct raw Nmap command-line strings.
- **Gate**: Nmap provider tests with mock XML fixtures, zero regression on zero-dependency native installations.

---

## Risks and Mitigation

- **Network Firewalls & Anti-Virus False Positives**:
  - *Risk*: Port scanning or banner grabbing can trigger Windows Defender or corporate EDR alerts.
  - *Mitigation*: NetCheck uses only standard unprivileged TCP connect sockets (no raw packet injections), which look identical to regular application connections. Safe default rate limits prevent alert floods.
- **Target Rate Limiting / Hangs**:
  - *Risk*: Probing services with banners could stall if a non-standard service accepts the socket but sends no data.
  - *Mitigation*: Hard 1.0-second timeouts on all banner grab operations with non-blocking reads.
- **MCP Tool Count & Schema Drift**:
  - *Risk*: Adding tools increases the prompt context overhead for AI agents.
  - *Mitigation*: Group granular operations into cohesive tools (e.g. keeping banner detection inside `scan_ports` via an optional flag, rather than creating separate fragmented tools).
