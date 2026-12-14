"""
Skill installation CLI commands for NetCheck.

Implements `netcheck skill install --agent <name> [--scope project|user] [--dry-run] [--force]`,
`netcheck skill path`, and `netcheck skill list`.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Optional

from netcheck.cli.exitcodes import EXIT_BAD_ARGS, EXIT_FAIL, EXIT_OK

SKILL_NAME = "netcheck-diagnostics"

# Maps agent identifier -> {"project": relative path, "user": home-relative path}
AGENT_SKILL_PATHS: Dict[str, Dict[str, str]] = {
    "claude": {
        "project": f".claude/skills/{SKILL_NAME}",
        "user": f"~/.claude/skills/{SKILL_NAME}",
    },
    "cursor": {
        "project": f".cursor/skills/{SKILL_NAME}",
        "user": f"~/.cursor/skills/{SKILL_NAME}",
    },
    "copilot": {
        "project": f".github/skills/{SKILL_NAME}",
        "user": f"~/.copilot/skills/{SKILL_NAME}",
    },
    "antigravity": {
        "project": f".agents/skills/{SKILL_NAME}",
        "user": f"~/.gemini/config/skills/{SKILL_NAME}",
    },
}


def find_skill_source() -> Optional[Path]:
    """Locate the canonical netcheck-diagnostics skill folder."""
    pkg_dir = Path(__file__).resolve().parent.parent  # netcheck/
    repo_root = pkg_dir.parent

    candidates = [
        repo_root / "skills" / SKILL_NAME,
        pkg_dir / "data" / "skill" / SKILL_NAME,
    ]
    for path in candidates:
        if path.is_dir() and (path / "SKILL.md").is_file():
            return path
    return None


def resolve_target_path(agent: str, scope: str = "project", cwd: Optional[Path] = None) -> Path:
    """Resolve the destination directory for installing the skill for *agent*."""
    key = agent.lower().strip()
    if key not in AGENT_SKILL_PATHS:
        supported = ", ".join(sorted(AGENT_SKILL_PATHS.keys()))
        raise ValueError(f"Unsupported agent '{agent}'. Supported: {supported}")

    if scope not in ("project", "user"):
        raise ValueError(f"Unsupported scope '{scope}'. Use 'project' or 'user'.")

    raw_path = AGENT_SKILL_PATHS[key][scope]
    if scope == "user":
        return Path(raw_path).expanduser().resolve()

    base = cwd if cwd is not None else Path.cwd()
    return (base / raw_path).resolve()


def install_skill(
    agent: str,
    scope: str = "project",
    force: bool = False,
    dry_run: bool = False,
    cwd: Optional[Path] = None,
    source_dir: Optional[Path] = None,
) -> Path:
    """
    Copy the netcheck-diagnostics skill into the target agent's skills directory.

    Returns the resolved destination Path.
    Raises FileNotFoundError if the source skill directory cannot be located,
    FileExistsError if destination exists and force=False, or ValueError on bad args.
    """
    src = source_dir if source_dir is not None else find_skill_source()
    if src is None or not (src / "SKILL.md").is_file():
        raise FileNotFoundError(
            "Could not locate canonical 'netcheck-diagnostics' skill directory."
        )

    dest = resolve_target_path(agent, scope=scope, cwd=cwd)
    if dest.exists() and not force and not dry_run:
        raise FileExistsError(
            f"Destination already exists: {dest}. Pass --force to overwrite."
        )

    if dry_run:
        return dest

    if dest.exists() and force:
        shutil.rmtree(dest)

    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        src,
        dest,
        ignore=shutil.ignore_patterns("__pycache__", ".DS_Store", "*.pyc"),
    )

    # Also copy LICENSE from repo root if available and not already present
    repo_license = src.parent.parent / "LICENSE"
    dest_license = dest / "LICENSE"
    if not dest_license.exists() and repo_license.is_file():
        shutil.copy2(repo_license, dest_license)

    return dest


def run_skill_command(sub_args: List[str]) -> None:
    """CLI handler for `netcheck skill ...`."""
    parser = argparse.ArgumentParser(
        prog="netcheck skill",
        description="Install or inspect the NetCheck AI agent skill.",
    )
    sub = parser.add_subparsers(dest="action")

    p_install = sub.add_parser("install", help="Install skill for an AI coding agent")
    p_install.add_argument(
        "--agent", "-a", required=True,
        choices=sorted(AGENT_SKILL_PATHS.keys()),
        help="Target AI agent",
    )
    p_install.add_argument(
        "--scope", "-s", default="project",
        choices=["project", "user"],
        help="Install in current project or user home directory (default: project)",
    )
    p_install.add_argument("--force", "-f", action="store_true", help="Overwrite existing installation")
    p_install.add_argument("--dry-run", action="store_true", help="Show target path without writing files")

    p_path = sub.add_parser("path", help="Print target skill installation path")
    p_path.add_argument(
        "--agent", "-a", required=True,
        choices=sorted(AGENT_SKILL_PATHS.keys()),
        help="Target AI agent",
    )
    p_path.add_argument("--scope", "-s", default="project", choices=["project", "user"])

    sub.add_parser("list", help="List supported AI agents and skill paths")

    try:
        args = parser.parse_args(sub_args)
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else EXIT_BAD_ARGS
        sys.exit(EXIT_BAD_ARGS if code != 0 else EXIT_OK)

    if not args.action or args.action == "list":
        print("Supported AI Agents for `netcheck skill install`:")
        for agent_name in sorted(AGENT_SKILL_PATHS.keys()):
            paths = AGENT_SKILL_PATHS[agent_name]
            print(f"  {agent_name:<12} project: {paths['project']}  |  user: {paths['user']}")
        sys.exit(EXIT_OK)

    if args.action == "path":
        dest = resolve_target_path(args.agent, scope=args.scope)
        print(dest)
        sys.exit(EXIT_OK)

    if args.action == "install":
        try:
            dest = install_skill(
                agent=args.agent,
                scope=args.scope,
                force=args.force,
                dry_run=args.dry_run,
            )
        except FileExistsError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            sys.exit(EXIT_FAIL)
        except (FileNotFoundError, ValueError, OSError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            sys.exit(EXIT_FAIL)

        if args.dry_run:
            print(f"[dry-run] Would install '{SKILL_NAME}' for {args.agent} ({args.scope}) -> {dest}")
        else:
            print(f"✅ Installed '{SKILL_NAME}' for {args.agent} ({args.scope}) at:\n  {dest}")
        sys.exit(EXIT_OK)
