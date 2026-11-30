"""Initialize the local verification result cache."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

DEFAULT_CACHE_DB = Path(__file__).resolve().parents[2] / ".harness" / "test-cache.db"
SCHEMA_VERSION = 1
SQLITE_TIMEOUT = 30


def initialize_cache_db(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=SQLITE_TIMEOUT)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version == SCHEMA_VERSION:
            return
        if version != 0:
            raise ValueError(f"Unsupported test cache database version: {version}")
        db.execute("""
            CREATE TABLE test_cache (
                test_id TEXT NOT NULL,
                source_hash TEXT NOT NULL,
                last_result TEXT NOT NULL CHECK (last_result IN ('passed', 'failed', 'skipped')),
                dependencies TEXT NOT NULL,
                profile TEXT NOT NULL,
                last_run_time TEXT NOT NULL,
                PRIMARY KEY (profile, test_id, source_hash)
            )
        """)
        db.execute("CREATE INDEX idx_profile ON test_cache(profile)")
        db.execute("CREATE INDEX idx_last_run ON test_cache(last_run_time)")
        db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-db", type=Path, default=DEFAULT_CACHE_DB)
    args = parser.parse_args()
    try:
        initialize_cache_db(args.cache_db)
    except (OSError, sqlite3.Error, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Database initialized at {args.cache_db}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
