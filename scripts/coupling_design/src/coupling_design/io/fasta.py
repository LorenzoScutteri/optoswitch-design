"""Reading MPNN FASTA output and writing complex FASTA for predictors."""
from __future__ import annotations

import re
from pathlib import Path

RECOVERY_RE = re.compile(r"sequence_recovery=([0-9.]+)")


def parse_mpnn_fasta(path: str | Path) -> list[dict]:
    """MPNN writes '>NAME_b0_d0, sequence_recovery=0.3563' then one sequence
    line, with every chain concatenated and NO separator."""
    records: list[dict] = []
    header: str | None = None
    seq_parts: list[str] = []

    def flush():
        if header is None:
            return
        seq = "".join(seq_parts)
        if not seq:
            return
        name = header.split(",")[0].strip()
        m = RECOVERY_RE.search(header)
        records.append({
            "header": header,
            "name": name,
            "sequence": seq,
            "recovery": float(m.group(1)) if m else None,
        })

    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if line.startswith(">"):
                flush()
                header, seq_parts = line[1:], []
            elif line:
                seq_parts.append(line)
    flush()
    return records


def split_chains(sequence: str, target_lengths: list[int]) -> list[str]:
    """Split a concatenated MPNN sequence into [designed, *targets].

    Target chains come last (they follow the '/0' chain break in the contig),
    and their lengths are known exactly from the RFD3 index map -- so the
    designed chain is whatever remains. Nothing is hardcoded.
    """
    total_target = sum(target_lengths)
    if total_target > len(sequence):
        raise ValueError(
            f"target chains ({total_target} aa) exceed sequence ({len(sequence)} aa)"
        )
    chains = [sequence[: len(sequence) - total_target]]
    pos = len(sequence) - total_target
    for n in target_lengths:
        chains.append(sequence[pos: pos + n])
        pos += n
    return [c for c in chains if c]


def complex_fasta_record(name: str, sequence: str, target_lengths: list[int]) -> str:
    chains = split_chains(sequence, target_lengths)
    return f">{name}\n{':'.join(chains)}\n"


def write_fasta(path: str | Path, records: list[tuple[str, str]]) -> int:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as fh:
        for name, seq in records:
            fh.write(f">{name}\n{seq}\n")
    return len(records)


def dedup(records: list[tuple[str, str]]) -> list[tuple[str, str]]:
    seen: set[str] = set()
    out = []
    for name, seq in records:
        if seq in seen:
            continue
        seen.add(seq)
        out.append((name, seq))
    return out
