"""Append-only JSONL tables that carry provenance between stages.

This is the heart of the pipeline. Every downstream stage looks facts up by
`design_id` instead of re-deriving them from filenames. In particular the
resolved fixed-residue set is written once, at generation time, and never
recomputed -- structure prediction renames files and loses the link back to
the RFD3 metadata, which is exactly how earlier versions of this pipeline
silently designed over motif residues.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Iterator


class Table:
    """A JSONL table keyed by one column."""

    def __init__(self, path: str | Path, key: str):
        self.path = Path(path)
        self.key = key

    def exists(self) -> bool:
        return self.path.exists()

    def __iter__(self) -> Iterator[dict]:
        if not self.path.exists():
            return
        with self.path.open() as fh:
            for line in fh:
                line = line.strip()
                if line:
                    yield json.loads(line)

    def rows(self, **where: Any) -> list[dict]:
        """Rows matching every filter. A filter whose value is None is not
        applied -- `rows(round=None)` means 'every round', which is what the
        export command passes to mean 'the whole run'."""
        active = {k: v for k, v in where.items() if v is not None}
        out = []
        for row in self:
            if all(row.get(k) == v for k, v in active.items()):
                out.append(row)
        return out

    def keys(self) -> set:
        return {r[self.key] for r in self}

    def append(self, rows: Iterable[dict]) -> int:
        rows = list(rows)
        if not rows:
            return 0
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as fh:
            for row in rows:
                fh.write(json.dumps(row, separators=(",", ":")) + "\n")
        return len(rows)

    def append_new(self, rows: Iterable[dict]) -> int:
        """Append only rows whose key is not already present (idempotent
        re-runs, so a crashed stage can simply be run again)."""
        have = self.keys()
        fresh = [r for r in rows if r[self.key] not in have]
        return self.append(fresh)

    def index(self) -> dict:
        return {r[self.key]: r for r in self}


class Manifest:
    def __init__(self, run_dir: str | Path):
        self.run_dir = Path(run_dir)
        self.designs = Table(self.run_dir / "designs.jsonl", "design_id")
        self.sequences = Table(self.run_dir / "sequences.jsonl", "seq_id")
        self.predictions = Table(self.run_dir / "predictions.jsonl", "seq_id")
        self.selected = Table(self.run_dir / "selected.jsonl", "seq_id")

    def summary(self) -> str:
        return (
            f"designs={len(list(self.designs))} "
            f"sequences={len(list(self.sequences))} "
            f"predictions={len(list(self.predictions))} "
            f"selected={len(list(self.selected))}"
        )
