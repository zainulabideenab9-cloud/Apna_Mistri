"""Initialize the Apna Mistri SQLite database."""

from __future__ import annotations

import argparse

from .. import config
from .connection import initialize_schema


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize Apna Mistri SQLite schema.")
    parser.add_argument("--db", default=str(config.DB_PATH), help="SQLite database file path.")
    args = parser.parse_args()

    initialize_schema(args.db)
    print(f"Database schema initialized: {args.db}")


if __name__ == "__main__":
    main()
