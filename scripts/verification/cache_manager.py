"""Content fingerprints and result storage for incremental verification."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess


class SourceHashes:
    """Reuse file hashes within one verification input snapshot."""

    def __init__(self, root: Path):
        self.root = root.resolve()
        self._hashes: dict[str, bytes] = {}
        try:
            tracked = subprocess.check_output(
                ["git", "ls-files", "-z"], cwd=self.root, stderr=subprocess.DEVNULL
            )
        except (OSError, subprocess.CalledProcessError):
            tracked = b""
        self._tracked = {os.fsdecode(path) for path in tracked.split(b"\0") if path}

    def _refs(self, files) -> tuple[str, ...]:
        return tuple(sorted({
            (self.root / path).absolute().relative_to(self.root).as_posix() for path in files
        }))

    def preload(self, files) -> None:
        refs = [ref for ref in self._refs(files) if ref not in self._hashes]
        tracked = [ref for ref in refs if ref in self._tracked and "\n" not in ref and "\r" not in ref]
        if tracked:
            try:
                result = subprocess.check_output(
                    ["git", "hash-object", "--no-filters", "--stdin-paths"],
                    input="".join(f"{ref}\n" for ref in tracked).encode("utf-8"),
                    cwd=self.root,
                    stderr=subprocess.DEVNULL,
                )
            except (OSError, subprocess.CalledProcessError):
                pass
            else:
                self._hashes.update((ref, b"git:" + value) for ref, value in
                                    zip(tracked, result.splitlines(), strict=True))
        for ref in refs:
            if ref not in self._hashes:
                self._hashes[ref] = b"sha256:" + hashlib.sha256((self.root / ref).read_bytes()).hexdigest().encode()

    def fingerprint(self, files) -> str:
        refs = self._refs(files)
        self.preload(refs)
        digest = hashlib.sha256()
        for ref in refs:
            digest.update(ref.encode("utf-8") + b"\0" + self._hashes[ref] + b"\0")
        return digest.hexdigest()[:16]


def compute_source_hash(files, repo_root: Path) -> str:
    return SourceHashes(repo_root).fingerprint(files)
