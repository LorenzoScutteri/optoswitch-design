"""Minimal PDB/CIF sequence reader (no biopython dependency)."""
from __future__ import annotations

import gzip
from pathlib import Path

THREE_TO_ONE = {
    "ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C", "GLN": "Q",
    "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I", "LEU": "L", "LYS": "K",
    "MET": "M", "PHE": "F", "PRO": "P", "SER": "S", "THR": "T", "TRP": "W",
    "TYR": "Y", "VAL": "V", "MSE": "M", "SEC": "U", "PYL": "O",
}


def _open(path: Path):
    return gzip.open(path, "rt") if str(path).endswith(".gz") else open(path)


def residue_map(pdb_path: str | Path) -> dict[str, str]:
    """{'A17': 'M', ...} from CA atoms of a PDB file."""
    out: dict[str, str] = {}
    with _open(Path(pdb_path)) as fh:
        for line in fh:
            if not line.startswith(("ATOM", "HETATM")):
                continue
            if line[12:16].strip() != "CA":
                continue
            chain = line[21].strip()
            resnum = line[22:26].strip()
            resname = line[17:20].strip()
            if not chain or not resnum:
                continue
            out.setdefault(f"{chain}{resnum}", THREE_TO_ONE.get(resname, "X"))
    return out


def motif_sequences(pdb_path: str | Path, ranges: list[str]) -> dict[str, str]:
    """{'A1-19': 'MVLKAVSMPTGIYSKLKKE', ...} -- the literal sequence of each
    fixed range, used to prove MPNN did not overwrite the motifs."""
    from ..residues import expand_range

    rmap = residue_map(pdb_path)
    out: dict[str, str] = {}
    for rng in ranges:
        labels = expand_range(rng)
        seq = "".join(rmap.get(lab, "") for lab in labels)
        if seq:
            out[rng] = seq
    return out
