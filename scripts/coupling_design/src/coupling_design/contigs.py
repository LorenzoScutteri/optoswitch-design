"""RFD3 contig parsing.

A contig is a comma-separated list of tokens:
  "A1-19,5-30,C406-545,1-10,A33-51,4-20,A62-74,/0,B75-250"

  A1-19      a motif: residues taken from the input structure
  5-30       a gap: a linker of sampled length, generated de novo
  /0         a chain break

We only need two things out of it: which tokens name input residues (so they
can be fixed), and where the chain breaks fall.
"""
from __future__ import annotations

import re

from .residues import RANGE_RE, expand_range

MOTIF = "motif"
GAP = "gap"
BREAK = "break"


def tokenize(contig: str) -> list[tuple[str, str | None]]:
    """Yield (kind, token) pairs.

    Accepts both separator styles RFD3 permits: "A62-74,/0,B75-250" and
    "A62-74/0 B75-250". Chain breaks are normalised to standalone tokens
    before splitting, so nothing after a break is lost.
    """
    norm = contig.replace("/0", " /0 ")
    out: list[tuple[str, str | None]] = []
    for raw in re.split(r"[,\s]+", norm):
        raw = raw.strip()
        if not raw:
            continue
        if raw.startswith("/"):
            out.append((BREAK, None))
            continue
        out.append(_classify(raw))
    return out


def _classify(token: str) -> tuple[str, str]:
    return (MOTIF, token) if RANGE_RE.match(token) else (GAP, token)


def motif_tokens(contig: str) -> list[str]:
    """Tokens naming input residues, in contig order."""
    return [tok for kind, tok in tokenize(contig) if kind == MOTIF]


def segments(contig: str) -> list[list[tuple[str, str | None]]]:
    """Split into chain segments on BREAK."""
    segs: list[list[tuple[str, str | None]]] = [[]]
    for kind, tok in tokenize(contig):
        if kind == BREAK:
            segs.append([])
        else:
            segs[-1].append((kind, tok))
    return [s for s in segs if s]


def input_chains(contig: str) -> list[str]:
    seen: list[str] = []
    for tok in motif_tokens(contig):
        ch = RANGE_RE.match(tok).group(1)
        if ch not in seen:
            seen.append(ch)
    return seen


def fixed_atoms_from_contigs(contigs) -> list[str]:
    """Union of every motif token across topologies, as a select_fixed_atoms
    specification. This is the default when the config omits `fixed_atoms`."""
    seen: list[str] = []
    for contig in contigs:
        for tok in motif_tokens(contig):
            if tok not in seen:
                seen.append(tok)
    return seen


def motif_length(contig: str) -> int:
    return sum(len(expand_range(t)) for t in motif_tokens(contig))
