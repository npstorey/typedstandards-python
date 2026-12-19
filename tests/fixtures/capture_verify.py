"""Re-capture what ``verify --json`` prints for the two committed record bundles.

Run from the repository root when a CLI upgrade changes ``verify --json``'s output:

    uv run python tests/fixtures/capture_verify.py

It reads ``record-active.bundle.json`` and ``record-withdrawn.bundle.json`` from this directory,
verifies each through the wrapper (so through the vendored CLI, offline), and writes
``record-*.verify.json`` as ``capture_records.py`` writes them. It signs nothing and needs no
seed, so the signed records, the withdrawal and the bundles stay as captured.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))

from fixtures.capture_records import write  # noqa: E402

import typedstandards  # noqa: E402


def main() -> None:
    for record in ("active", "withdrawn"):
        bundle = json.loads((HERE / f"record-{record}.bundle.json").read_text(encoding="utf-8"))
        write(f"record-{record}.verify.json", typedstandards.verify(bundle))


if __name__ == "__main__":
    main()
