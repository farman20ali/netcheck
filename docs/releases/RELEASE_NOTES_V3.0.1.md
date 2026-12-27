# Release Notes — NetCheck v3.0.1

**Release Date:** 2026-12-27  
**Type:** Hotfix Release — Windows Installer / Chocolatey `PATH` Protection & CLI Exception Handling

---

## Overview

NetCheck **v3.0.1** is a critical hotfix release resolving two issues reported after v3.0.0:

1. **Windows / Chocolatey Installer System `PATH` Deletion Fix:** Prevents the Windows NSIS installer (used by the Chocolatey package `netcheck`, WinGet `AlienHub.NetCheck`, and standalone `netcheck-*-setup.exe`) from truncating or wiping the Windows System `PATH` when existing `PATH` entries exceed NSIS's 1024-byte string limit.
2. **CLI Entrypoint & `discover` Exception Handling Hardening:** Eliminates raw Python tracebacks from `netcheck/__main__.py` during early import/interrupts, handles `BrokenPipeError` cleanly across subcommands, and improves `KeyboardInterrupt` cancellation in `netcheck discover`.

No breaking API or CLI syntax changes. All existing commands, flags, and configuration files remain fully backward-compatible.

---

## What's Fixed

### 1. Chocolatey & Windows NSIS Installer — Safe System `PATH` Handling

**Problem:**  
When installing `netcheck` via Chocolatey (`choco install netcheck`) or the standalone Windows NSIS setup executable on systems where the System `PATH` exceeded 1024 characters (common on Windows 11), NSIS's `ReadRegStr` hit its built-in 1024-byte `NSIS_MAX_STRLEN` limit, returned an empty string, and caused `WriteRegExpandStr` to overwrite `HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Environment\Path` with `";$INSTDIR"`. This deleted existing system entries such as `C:\WINDOWS\`, `C:\WINDOWS\system32\`, and `C:\ProgramData\Chocolatey\bin\`. Upgrades could also append duplicate `netcheck` entries, and uninstalling did not remove the `netcheck` entry from `PATH` or strip quotes from `UninstallString` in Chocolatey.

**Fix:**
- **Replaced NSIS `ReadRegStr`/`WriteRegExpandStr` with [`packaging/windows/update_path.ps1`](../../packaging/windows/update_path.ps1):**
  - Uses the .NET Registry API (`[Microsoft.Win32.Registry]::LocalMachine`) with `DoNotExpandEnvironmentNames` and `RegistryValueKind.ExpandString` so System `PATH` values of arbitrary length and unexpanded variables (e.g. `%SystemRoot%`) are preserved intact.
  - Aborts safely without modifying the registry if the existing `Path` value cannot be read as a string.
  - Performs case-insensitive, trailing-slash-normalized deduplication on install (`-Action add`) so repeated upgrades do not add duplicate `netcheck` entries.
  - Cleanly removes the installation directory from System `PATH` on uninstall (`-Action remove`).
- **Updated [`packaging/windows/netcheck.nsi`](../../packaging/windows/netcheck.nsi) & legacy template in [`build_packages.py`](../../build_packages.py):**
  - Bundles `update_path.ps1` into `$PLUGINSDIR`, passes `$INSTDIR` via `NETCHECK_INSTDIR`, executes it via `nsExec::ExecToLog` on both install and uninstall, and broadcasts `WM_SETTINGCHANGE`.
- **Updated Chocolatey package uninstall script ([`packaging/chocolatey/tools/chocolateyUninstall.ps1`](../../packaging/chocolatey/tools/chocolateyUninstall.ps1)):**
  - Trims surrounding quotes from the registry `UninstallString` before invoking `Start-Process`, ensuring `choco uninstall netcheck` runs the NSIS uninstaller cleanly.
  - Because the Chocolatey `netcheck` package downloads and silently runs `netcheck-{version}-setup.exe`, **upgrading to v3.0.1 via Chocolatey delivers the updated, safe installer and uninstaller behavior.**

> **Note for users affected by v3.0.0:** If your System `PATH` was previously cleared by v3.0.0, restore your Windows System `PATH` before or after upgrading; v3.0.1 preserves all existing `PATH` entries and will not overwrite them.

---

### 2. CLI Entrypoint (`__main__.py`), Subcommand `BrokenPipeError`, & `discover` Interrupt Handling

**Problem:**
- Pressing `Ctrl+C` or encountering a startup/import error while Python imported `netcheck.cli` inside [`netcheck/__main__.py`](../../netcheck/__main__.py) bypassed `main()`'s exception handlers, printing an unhandled traceback referencing `File "__main__.py", line 11, in <module>` and `<frozen importlib._bootstrap>`.
- `BrokenPipeError` inside subcommands (such as `netcheck discover ... | head`) fell through to `except Exception:` in [`netcheck/cli/subcommands.py`](../../netcheck/cli/subcommands.py) instead of exiting cleanly with code `0`.
- `netcheck discover` ([`netcheck/modules/discover.py`](../../netcheck/modules/discover.py)) iterated futures sequentially without cancelling pending worker futures on `KeyboardInterrupt`.

**Fix:**
- Wrapped the `netcheck.cli` import and `main()` invocation in `_run()` inside [`netcheck/__main__.py`](../../netcheck/__main__.py), catching `KeyboardInterrupt` (with thread-queue cleanup, `"Interrupted."` on `stderr`, and exit code `130`), `BrokenPipeError` (exit code `0`), `SystemExit`, and unexpected `Exception` (exit code `3`).
- Added `except BrokenPipeError: sys.exit(EXIT_OK)` before `except Exception:` in [`netcheck/cli/subcommands.py`](../../netcheck/cli/subcommands.py).
- Updated `discover_hosts` in [`netcheck/modules/discover.py`](../../netcheck/modules/discover.py) to consume futures with `as_completed(futs)` inside the `try...except KeyboardInterrupt` block and cancel pending futures before calling `cleanup_thread_queues()`.
- Added regression tests in [`tests/cli/test_entrypoint.py`](../../tests/cli/test_entrypoint.py), [`tests/cli/test_subcommands.py`](../../tests/cli/test_subcommands.py), and [`tests/unit/test_discover.py`](../../tests/unit/test_discover.py).

---

## Upgrade Guide

### Chocolatey (Windows)
```powershell
choco upgrade netcheck
```

### WinGet (Windows)
```powershell
winget upgrade AlienHub.NetCheck
```

### Pip / pipx
```bash
pip install --upgrade netcheckx
# or
pipx upgrade netcheckx
```

### Snap (Linux)
```bash
sudo snap refresh netcheck
```

---

## Release Artefacts

| Artefact | Platform |
|----------|----------|
| `netcheckx-3.0.1-py3-none-any.whl` | PyPI / All platforms |
| `netcheckx-3.0.1.tar.gz` | Source distribution (PyPI) |
| `netcheck-3.0.1-setup.exe` | Windows NSIS Installer |
| `netcheck.3.0.1.nupkg` | Windows Chocolatey (updated installer & uninstall script) |
| `netcheck-linux` | Linux standalone binary |
| `netcheck_3.0.1_amd64.deb` | Debian / Ubuntu |
| `netcheck-3.0.1-1.*.rpm` | Fedora / RHEL / RPM-based |
| `netcheck_3.0.1_amd64.snap` | All Linux (Snap Store) |
| `netcheck-macos` / `netcheck-3.0.1.pkg` | macOS |

---

## Full Changelog

See [CHANGELOG.md](../../CHANGELOG.md) for the complete history.
