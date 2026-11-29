"""Run backend tests with the worker count requested by the harness."""
from __future__ import annotations

import os
import sys

import pytest


def main() -> int:
    workers = os.environ.get("PYTEST_WORKERS", "0")
    if workers != "auto" and (not workers.isascii() or not workers.isdecimal()):
        raise ValueError("PYTEST_WORKERS must be auto or a non-negative integer")
    args = sys.argv[1:]
    if workers != "0":
        args = ["-n", workers, "--dist", "loadfile", *args]
    return pytest.main(args)


if __name__ == "__main__":
    raise SystemExit(main())
