"""Python file-access audit guard for a dedicated algorithm worker.

Evaluation runs in a different process. This is a leakage regression guard, not
an OS security sandbox or a claim about arbitrary native-code filesystem access.
"""

import sys
from pathlib import Path


def install_recording_guard(root, identity):
    root = Path(root).resolve()
    owned = root / identity

    def guard(event, args):
        if event != "open" or not args or not isinstance(args[0], (str, bytes)):
            return
        path = Path(args[0].decode() if isinstance(args[0], bytes) else args[0]).resolve()
        if path.is_relative_to(root) and not path.is_relative_to(owned):
            raise PermissionError("Algorithm worker cannot open another research recording")

    sys.addaudithook(guard)
