# NetCheck Diagnostics Skill

## Overview
The `netcheck-diagnostics` skill provides instructions and references for an AI agent diagnosing network connectivity issues with NetCheck.

What the skill is:
- A structured guide for AI coding agents to select appropriate NetCheck subcommands or MCP tools and interpret output.

What the skill is not:
- It does not install NetCheck.
- It does not grant execution permissions or elevate privileges.
- It does not configure or manage MCP client settings.

## Prerequisites
- Python >= 3.8
- NetCheck installed via pip or pipx:
  - `pip install netcheckx` or `pipx install netcheckx`
- Verify installation:
  - `netcheck --version`

## Installation

### Automatic (CLI Installer)
```bash
netcheck skill install --agent claude        # or cursor, copilot, antigravity
netcheck skill install --agent claude --scope user
```
Run `netcheck skill list` to inspect all supported agents and target directories.

### Manual
Copy the `netcheck-diagnostics/` folder into your agent's skills directory:

| Agent | Project Skills Path | User Skills Path | Source |
|---|---|---|---|
| Antigravity | `.agents/skills/` | `~/.gemini/config/skills/` | Antigravity's built-in customization docs (no public link found) |
| Cursor | `.cursor/skills/` | `~/.cursor/skills/` | [Cursor skills documentation](https://cursor.com/docs/context/skills) |
| GitHub Copilot | `.github/skills/`<br>`.claude/skills/`<br>`.agents/skills/` | `~/.copilot/skills/`<br>`~/.claude/skills/`<br>`~/.agents/skills/` | [GitHub Copilot documentation](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills) |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` | [Claude Code skills documentation](https://code.claude.com/docs/en/skills) |

Claude Code's documentation lists `.claude/skills/` only; it does not list `.agents/skills/`.

## MCP Setup
- `netcheck mcp install` prints a sample configuration snippet (read-only; does not write client configs).
- `netcheck mcp status` spawns the MCP server and verifies the JSON-RPC `initialize` handshake.
- Server command: `python -m netcheck mcp` (or `netcheck --mcp`).
- MCP clients differ in configuration file format and location; refer to your client's documentation.
- The skill works with CLI only; MCP is optional.

## Verified On
- Loopback captures in the reference docs were taken on Windows using loopback endpoints (`127.0.0.1`, `::1`, `localhost`).
- Linux and macOS error strings and behaviors are expected based on platform sockets, but remain unverified in live reference captures.
- External-network-dependent subcommands (`ssl`, `whois`, `dns --propagate`) and `preset` have unit test coverage; live external captures are omitted to avoid external target dependencies in the skill package.

## Safety and Known Limitations
- Safety: review [SKILL.md §6](netcheck-diagnostics/SKILL.md#6-strict-safety-guardrails) before scanning or diagnosing external networks. Do not scan CIDR ranges or third-party targets without explicit authorization.
- Known limitations:
  - `check_tcp_connectivity` caps expanded targets at 256 checks; `scan` / `scan_ports` caps at 1000 ports; `diagnose` / `diagnose_host` caps at 100 ports; `discover` caps at 1024 hosts.
  - Windows short timeouts: a 1 s timeout was observed to report 'timed out' for a refused port on Windows; other values were not measured.
  - `discover` and `preset` are CLI subcommands; `diagnose_host`, `check_udp`, `run_mtr`, and `dns_lookup` (`reverse` / `propagate`) are exposed via MCP.

## Testing
Run the skill unit tests:
```bash
pytest tests/unit/test_agent_skill.py tests/unit/test_package_skill.py
```

## License
GPL-3.0-only, same as the repository.
