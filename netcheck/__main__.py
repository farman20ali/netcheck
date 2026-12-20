import os
import sys

# Ensure parent directory is in sys.path when run directly as `python3 netcheck`
if __name__ == "__main__" and not __package__:
    parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if parent_dir not in sys.path:
        sys.path.insert(0, parent_dir)
    __package__ = "netcheck"

def _run() -> None:
    try:
        from netcheck.cli import main

        main()
    except KeyboardInterrupt:
        try:
            from netcheck.utils.threads import cleanup_thread_queues

            cleanup_thread_queues()
        except Exception:
            pass
        try:
            sys.stderr.write("\nInterrupted.\n")
            sys.stderr.flush()
        except Exception:
            pass
        sys.exit(130)
    except BrokenPipeError:
        sys.exit(0)
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        try:
            sys.stderr.write(f"netcheck: unexpected error: {exc}\n")
            sys.stderr.flush()
        except Exception:
            pass
        sys.exit(3)


if __name__ == "__main__":
    _run()
