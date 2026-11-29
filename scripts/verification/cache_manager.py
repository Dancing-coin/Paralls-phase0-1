"""Content fingerprints and result storage for incremental verification."""
from __future__ import annotations

from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess

if __package__:
    from .init_cache_db import SQLITE_TIMEOUT, initialize_cache_db
else:
    from init_cache_db import SQLITE_TIMEOUT, initialize_cache_db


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


@dataclass(frozen=True)
class CacheEntry:
    test_id: str
    source_hash: str
    last_result: str
    dependencies: tuple[Path, ...]
    profile: str
    last_run_time: str


class TestCacheManager:
    def __init__(self, path: Path):
        self.path = path
        self._checks: Counter = Counter()
        self._hits: Counter = Counter()
        initialize_cache_db(path)

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=SQLITE_TIMEOUT)
        db.row_factory = sqlite3.Row
        return closing(db)

    def get_cached_result(self, test_id: str, *, profile: str | None = None,
                          source_hash: str | None = None) -> CacheEntry | None:
        query = "SELECT * FROM test_cache WHERE test_id = ?"
        params = [test_id]
        if profile is not None:
            query += " AND profile = ?"
            params.append(profile)
        if source_hash is not None:
            query += " AND source_hash = ?"
            params.append(source_hash)
        with self._connect() as db:
            row = db.execute(query + " ORDER BY last_run_time DESC LIMIT 1", params).fetchone()
        if row is None:
            return None
        return CacheEntry(**{**dict(row), "dependencies": tuple(map(Path, json.loads(row["dependencies"])))})

    def should_skip_test(self, test_id: str, current_hash: str, *, profile: str | None = None) -> bool:
        entry = self.get_cached_result(test_id, profile=profile, source_hash=current_hash)
        scope = profile if profile is not None else entry.profile if entry else None
        hit = entry is not None and entry.last_result == "passed"
        self._checks[scope] += 1
        self._hits[scope] += int(hit)
        return hit

    def update_cache(self, test_id, result, source_hash, dependencies, profile):
        self.update_many(profile, [(test_id, result, source_hash, dependencies)])

    def update_many(self, profile, entries):
        stamp = datetime.now(timezone.utc).isoformat()
        rows = ((profile, node, fingerprint, result, json.dumps([str(p) for p in deps]), stamp)
                for node, result, fingerprint, deps in entries)
        with self._connect() as db, db:
            db.executemany("""
                INSERT INTO test_cache (profile, test_id, source_hash, last_result, dependencies, last_run_time)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(profile, test_id, source_hash) DO UPDATE SET
                    last_result=excluded.last_result, dependencies=excluded.dependencies,
                    last_run_time=excluded.last_run_time
                WHERE excluded.last_run_time >= test_cache.last_run_time
            """, rows)

    def passed_entries(self, profile: str) -> set[tuple[str, str]]:
        with self._connect() as db:
            return {tuple(row) for row in db.execute(
                "SELECT test_id, source_hash FROM test_cache WHERE profile = ? AND last_result = 'passed'",
                (profile,),
            )}

    def clear_old_entries(self, days: int) -> int:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        with self._connect() as db, db:
            return db.execute("DELETE FROM test_cache WHERE last_run_time < ?", (cutoff,)).rowcount

    def get_cache_stats(self, profile: str) -> dict[str, int | float]:
        with self._connect() as db:
            total, passed = db.execute("""
                SELECT count(*), count(CASE WHEN last_result = 'passed' THEN 1 END)
                FROM test_cache WHERE profile = ?
            """, (profile,)).fetchone()
        checks = self._checks[profile]
        return {"total_entries": total, "passed_entries": passed, "passed_rate": passed / total if total else 0.0,
                "hit_rate": self._hits[profile] / checks if checks else 0.0}
