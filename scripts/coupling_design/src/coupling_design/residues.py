"""Residue-label helpers.

Labels are chain letter + residue number, e.g. "A17". Lists of them are stored
in the manifest in compact range form ("A1-170") to keep it small: a single
design carries ~370 fixed residues, and a run carries tens of thousands of
designs.
"""
from __future__ import annotations

import re

LABEL_RE = re.compile(r"^([A-Za-z]+)(-?\d+)$")
RANGE_RE = re.compile(r"^([A-Za-z]+)(-?\d+)(?:-(-?\d+))?$")


def parse_label(label: str) -> tuple[str, int]:
    m = LABEL_RE.match(label.strip())
    if not m:
        raise ValueError(f"not a residue label: {label!r}")
    return m.group(1), int(m.group(2))


def expand_range(token: str) -> list[str]:
    """'A1-19' -> ['A1', ..., 'A19']; 'A17' -> ['A17']."""
    m = RANGE_RE.match(token.strip())
    if not m:
        raise ValueError(f"not a residue range: {token!r}")
    chain, start, end = m.group(1), int(m.group(2)), m.group(3)
    if end is None:
        return [f"{chain}{start}"]
    return [f"{chain}{i}" for i in range(start, int(end) + 1)]


def expand_ranges(tokens: list[str]) -> list[str]:
    out: list[str] = []
    for t in tokens:
        out.extend(expand_range(t))
    return out


def sort_labels(labels) -> list[str]:
    return sorted(set(labels), key=lambda x: (parse_label(x)[0], parse_label(x)[1]))


def compact(labels) -> list[str]:
    """['A1','A2','A4'] -> ['A1-2', 'A4']. Inverse of expand_ranges()."""
    out: list[str] = []
    run_chain: str | None = None
    run_start = run_prev = 0
    for lab in sort_labels(labels):
        chain, num = parse_label(lab)
        if chain == run_chain and num == run_prev + 1:
            run_prev = num
            continue
        if run_chain is not None:
            out.append(_fmt(run_chain, run_start, run_prev))
        run_chain, run_start, run_prev = chain, num, num
    if run_chain is not None:
        out.append(_fmt(run_chain, run_start, run_prev))
    return out


def _fmt(chain: str, start: int, end: int) -> str:
    return f"{chain}{start}" if start == end else f"{chain}{start}-{end}"
