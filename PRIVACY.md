# Privacy Policy — NetCheck

**Effective Date:** 2026-12-14  
**Publisher:** Alien Hub (maintained by Farman Ali, `@farman20ali`)  
**Repository:** https://github.com/farman20ali/netcheck  
**Contact:** alienhub.dev@gmail.com / https://github.com/farman20ali/netcheck/issues

---

## 1. Overview & Zero Telemetry

NetCheck (`netcheck` / `netcheckx`) is a local, zero-dependency network diagnostic CLI and MCP server. **Alien Hub does not collect, receive, track, or sell any telemetry, usage analytics, crash reports, or diagnostic outputs.** All network checks run locally on your machine.

---

## 2. Data Stored Locally

### Configuration (`config.yaml`)
Non-secret configuration values (such as default `timeout`, `max_workers`, `retry` settings, `smtp.host`, `smtp.port`, `smtp.use_tls`, and `prometheus` exporter settings) are stored locally in:
- **Windows:** `%APPDATA%\netcheck\config.yaml`
- **Linux / macOS:** `~/.config/netcheck/config.yaml` (or `$XDG_CONFIG_HOME/netcheck/config.yaml`)

### Credentials & Alerting Secrets
When you configure alerting via `netcheck config init` or `netcheck config set-password <service>`, NetCheck stores the following sensitive values under the service name `netcheck` in your operating system's native credential store:
- `email`: SMTP password / app password
- `smtp_user`: SMTP sender username / email address
- `smtp_to`: SMTP recipient email address(es)
- `slack`: Slack incoming webhook URL
- `webhook`: Generic HTTP webhook Bearer token

Native backends used:
- **Windows:** Windows Credential Manager (via `keyring`)
- **macOS:** macOS Keychain (`/usr/bin/security`)
- **Linux:** Secret Service / GNOME Keyring / KWallet (`secret-tool`)

---

## 3. Configuration Fallback Behavior

NetCheck resolves secrets in the following order:
1. **Environment variables** (`NETCHECK_SMTP_PASSWORD`, `NETCHECK_SMTP_USER`, `NETCHECK_SMTP_TO`, `NETCHECK_SLACK_WEBHOOK`, `NETCHECK_WEBHOOK_TOKEN`).
2. **OS credential store** (Windows Credential Manager, macOS Keychain, or Linux `secret-tool`).
3. **Local `.netcheck.env` fallback (`EnvFileBackend`)**: If no native keyring backend is available (for example, headless Linux containers without D-Bus), secrets set via `netcheck config` are stored in `.netcheck.env` inside your local NetCheck config directory (`chmod 600` on Unix). If neither keyring nor a writable env file is available, `NullBackend` prints a stderr warning and requires environment variables.
4. **Legacy `config.yaml` fallback**: For `smtp_user` and `smtp_to` only, if neither an environment variable nor a keyring/env entry is set, NetCheck falls back to `smtp.user` and `smtp.to` in `config.yaml`.

---

## 4. Data Transmission & Third-Party Processors

NetCheck never transmits stored configuration or credentials to Alien Hub. Outbound network transmission occurs **only** when you explicitly invoke a feature that sends traffic to a target or third-party service you configured:
- **Alerting (`--alert`, `serve`, `config test-alert`):** Sends alert notifications (target host/port, UP/DOWN transition state, timestamp, and check error summary) directly from your machine to:
  - Your configured **SMTP mail server** (using STARTTLS/TLS and your configured credentials),
  - Your configured **Slack Incoming Webhook** endpoint (`hooks.slack.com`), or
  - Your configured **HTTP Webhook** URL (using your optional Bearer token).
- **Explicit Outbound Diagnostic Commands:**
  - `interfaces --public` / `get_public_ip`: Queries public IP lookup services (`ipify.org`, `checkip.amazonaws.com`, `icanhazip.com`, `ifconfig.me`).
  - `whois` / `whois_lookup`: Queries public RDAP (`rdap.org`, `rdap.db.ripenet.net`) or WHOIS port 43 registrars.
  - `dns --propagate` / `dns-propagation`: Queries Google (`8.8.8.8`), Cloudflare (`1.1.1.1`), Quad9 (`9.9.9.9`), and OpenDNS (`208.67.222.222`).
  - `http` / `check_http_status`: Sends HTTP(S) requests to the URL you specify.

Third-party services you choose to send alerts or queries to are governed by their own respective privacy policies.

---

## 5. Data Retention

All configuration files, fallback `.netcheck.env` files, and OS credential entries remain strictly on your local machine for as long as you keep them. NetCheck has no remote backend and retains no data off-device.

---

## 6. Data Deletion

You can delete stored data at any time:
- **Delete a single credential:** `netcheck config clear-password <email|smtp_user|smtp_to|slack|webhook>`
- **Delete all configuration and credentials:** `netcheck config purge` (deletes `config.yaml` and removes all five NetCheck entries from the active secret backend)
- **Manual removal:** Delete `%APPDATA%\netcheck\` (Windows) or `~/.config/netcheck/` (Linux/macOS) and remove `netcheck` entries from Windows Credential Manager / macOS Keychain / Linux Keyring.
- **Uninstalling the application:** Uninstalling via `winget uninstall AlienHub.NetCheck`, the Windows uninstaller, `choco uninstall netcheck`, `pipx uninstall netcheckx`, or `pip uninstall netcheckx` removes the NetCheck binaries.
