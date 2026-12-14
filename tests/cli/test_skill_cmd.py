"""
Unit tests for netcheck.cli.skill_cmd (`netcheck skill install|path|list`).
"""
from pathlib import Path

import pytest

from netcheck.cli.exitcodes import EXIT_BAD_ARGS, EXIT_FAIL, EXIT_OK
from netcheck.cli.skill_cmd import (
    AGENT_SKILL_PATHS,
    find_skill_source,
    install_skill,
    resolve_target_path,
    run_skill_command,
)


def test_find_skill_source_in_repo():
    src = find_skill_source()
    assert src is not None
    assert (src / "SKILL.md").is_file()


def test_resolve_target_path_agents(tmp_path: Path):
    for agent in AGENT_SKILL_PATHS:
        p = resolve_target_path(agent, scope="project", cwd=tmp_path)
        assert p.name == "netcheck-diagnostics"
        assert str(p).startswith(str(tmp_path.resolve()))

    with pytest.raises(ValueError, match="Unsupported agent"):
        resolve_target_path("unknown-agent", scope="project", cwd=tmp_path)


def test_install_skill_project_and_overwrite(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(tmp_path)

    # Dry-run should not create directory
    dry_dest = install_skill("claude", scope="project", dry_run=True, cwd=tmp_path)
    assert not dry_dest.exists()

    # Actual install
    dest = install_skill("claude", scope="project", cwd=tmp_path)
    assert (dest / "SKILL.md").is_file()
    assert (dest / "references" / "cli-reference.md").is_file()
    assert (dest / "references" / "mcp-reference.md").is_file()
    assert (dest / "LICENSE").is_file()

    # Second install without force raises FileExistsError
    with pytest.raises(FileExistsError):
        install_skill("claude", scope="project", cwd=tmp_path)

    # With force=True succeeds
    dest2 = install_skill("claude", scope="project", force=True, cwd=tmp_path)
    assert dest2 == dest
    assert (dest2 / "SKILL.md").is_file()


def test_run_skill_command_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys):
    monkeypatch.chdir(tmp_path)

    # list
    with pytest.raises(SystemExit) as exc:
        run_skill_command(["list"])
    assert exc.value.code == EXIT_OK
    assert "claude" in capsys.readouterr().out

    # path
    with pytest.raises(SystemExit) as exc:
        run_skill_command(["path", "--agent", "cursor"])
    assert exc.value.code == EXIT_OK
    assert "netcheck-diagnostics" in capsys.readouterr().out

    # install --dry-run
    with pytest.raises(SystemExit) as exc:
        run_skill_command(["install", "--agent", "copilot", "--dry-run"])
    assert exc.value.code == EXIT_OK
    assert "[dry-run]" in capsys.readouterr().out

    # install real
    with pytest.raises(SystemExit) as exc:
        run_skill_command(["install", "--agent", "antigravity"])
    assert exc.value.code == EXIT_OK
    assert (tmp_path / ".agents" / "skills" / "netcheck-diagnostics" / "SKILL.md").is_file()

    # install existing without --force -> EXIT_FAIL
    with pytest.raises(SystemExit) as exc:
        run_skill_command(["install", "--agent", "antigravity"])
    assert exc.value.code == EXIT_FAIL

    # invalid agent -> EXIT_BAD_ARGS
    with pytest.raises(SystemExit) as exc:
        run_skill_command(["install", "--agent", "nope"])
    assert exc.value.code == EXIT_BAD_ARGS
