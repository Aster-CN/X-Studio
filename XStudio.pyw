"""Double-click launcher for X Studio (source or bundled runtime).

In the self-contained Windows build the same executable also serves as the
borrowed Python work-mode host for its own child processes.
"""
from __future__ import annotations

import sys

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--xstudio-python-host":
        from xlang.frozen_host import run_host

        raise SystemExit(run_host(sys.argv[2:]))
    from xlang.gui import main

    raise SystemExit(main())
