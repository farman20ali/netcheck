"""
Tests for netcheck.__main__ top-level exception handling.
"""
import builtins
import sys
from unittest.mock import patch

import pytest

import netcheck.__main__ as entrypoint


class TestMainEntrypoint:
    def test_keyboard_interrupt_during_import_exits_130(self, capsys):
        real_import = builtins.__import__

        def _interrupt_cli(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "netcheck.cli":
                raise KeyboardInterrupt()
            return real_import(name, globals, locals, fromlist, level)

        with patch.dict(sys.modules):
            sys.modules.pop("netcheck.cli", None)
            with patch("builtins.__import__", side_effect=_interrupt_cli):
                with pytest.raises(SystemExit) as exc:
                    entrypoint._run()
        assert exc.value.code == 130
        captured = capsys.readouterr()
        assert "Interrupted." in captured.err

    def test_unexpected_exception_during_import_exits_3(self, capsys):
        real_import = builtins.__import__

        def _fail_cli(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "netcheck.cli":
                raise ImportError("missing dependency")
            return real_import(name, globals, locals, fromlist, level)

        with patch.dict(sys.modules):
            sys.modules.pop("netcheck.cli", None)
            with patch("builtins.__import__", side_effect=_fail_cli):
                with pytest.raises(SystemExit) as exc:
                    entrypoint._run()
        assert exc.value.code == 3
        captured = capsys.readouterr()
        assert "missing dependency" in captured.err

    def test_broken_pipe_during_import_exits_0(self):
        real_import = builtins.__import__

        def _pipe_cli(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "netcheck.cli":
                raise BrokenPipeError()
            return real_import(name, globals, locals, fromlist, level)

        with patch.dict(sys.modules):
            sys.modules.pop("netcheck.cli", None)
            with patch("builtins.__import__", side_effect=_pipe_cli):
                with pytest.raises(SystemExit) as exc:
                    entrypoint._run()
        assert exc.value.code == 0
