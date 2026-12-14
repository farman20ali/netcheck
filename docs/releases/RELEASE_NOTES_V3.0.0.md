# Release Notes — NetCheck v3.0.0

**Release Date:** 2026-12-14  
**Type:** Major Feature Release — Native Port Intelligence, Subnet Discovery, Unified CLI/MCP Schema & Agent Skill Parity

---

## Overview

NetCheck **v3.0.0** completes Phases 1–4 of the post-2.5.0 roadmap while preserving NetCheck's core identity: **100% pure Python 3.8+**, **zero external dependencies**, and **unprivileged user-mode execution**.

---

## What's New

### 1. Native Port Intelligence (`netcheck scan` & `scan_ports`)
- **Tri-State Port Classification:** Distinguishes `OPEN`, `CLOSED` (connection refused), and `FILTERED` (firewall timeout/drop).
- **Empirical Top-Ports:** Added `-F` (fast: top 100 ports) and `--top-ports <N>` (up to 1000 ports, prioritizing curated registered service ports).
- **Pure-Python Banner Grabbing (`-sV` / `--banner`):** Safe protocol probes for HTTP/HTTPS, SSH, FTP, SMTP, Redis, MySQL, and PostgreSQL (`SSLRequest`), plus `--delay <seconds>` rate-limiting.
- **MCP Parity:** `scan_ports` now supports `fast`, `top_ports`, `banner`, and `delay`.

### 2. Subnet Discovery & Deep Diagnostics
- **Host Discovery (`netcheck discover <CIDR|range>`):** Concurrent ICMP ping with TCP `22/80/443` fallback, capped at 1024 hosts, with full text/JSON/CSV/XML formatter support.
- **HTTP Timing Waterfall (`netcheck http` / `check_http_status`):** Measures `dns_ms`, `connect_ms`, `tls_ms`, and `ttfb_ms`.
- **DNS Expansion (`netcheck dns` / `dns_lookup`):** Added `--propagate` / `dns-propagation` (Google, Cloudflare, Quad9, OpenDNS) and `--reverse` / `-r` (PTR lookup), exposed in both CLI and MCP.
- **UDP & MTR in MCP:** Added `check_udp` and `run_mtr` MCP tools.

### 3. Unified CLI/MCP Schema & `diagnose_host`
- **`diagnose_host` / `netcheck diagnose <target>`:** Runs DNS (short-circuiting on DNS failure), ICMP ping, common port probes, HTTP, and SSL checks concurrently in a single call.
- **Unified JSON Schema:**
  - `ping` / `ping_host` sets `latency_ms` to parsed `avg_rtt_ms` (`command_time_ms` preserved in `metadata`).
  - Failed CLI JSON outputs include `latency_ms`.
  - `dns` / `dns_lookup` exposes top-level `ips` in both CLI JSON and MCP.
  - MCP sets `isError: true` on failed checks as well as invalid arguments or safety-limit violations.

### 4. Agent Skill Installer & Documentation Parity
- **`netcheck skill install`:** Added `netcheck skill install --agent <claude|cursor|copilot|antigravity> [--scope project|user] [--dry-run] [--force]` (and `skill list` / `skill path`), with wheel bundling via `setup.py`.
- **Live Loopback Captures:** Updated `SKILL.md`, `cli-reference.md`, and `mcp-reference.md` with verified captures across all 14 MCP tools and CLI subcommands.

### 5. Privacy Policy & Packaging Alignment
- Added [`PRIVACY.md`](../../PRIVACY.md) covering local config/keyring storage, `.netcheck.env` fallback, outbound alert/diagnostic transmissions, retention, and `netcheck config purge` deletion.
- Aligned publisher (`Alien Hub`) and copyright metadata across `LICENSE`, `packaging/windows/netcheck.nsi`, and WinGet manifests (upgraded to manifest schema `1.28.0` with `PrivacyUrl`).
