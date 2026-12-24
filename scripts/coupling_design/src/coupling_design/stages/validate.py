"""Gate: prove MPNN did not overwrite the motifs.

Promoted from an after-the-fact check to a hard failure. If the fixed-residue
mapping is ever wrong, every sequence downstream is worthless, and the only
cheap signal is that the motif's literal sequence is missing.
"""
from __future__ import annotations

from ..config import Config
from ..io.pdbseq import motif_sequences
from ..manifest import Manifest


def expected_motifs(cfg: Config) -> dict[str, str]:
    """Motif sequences read from the input PDB -- not a hardcoded list."""
    return motif_sequences(cfg.input_pdb, cfg.resolved_fixed_atoms())


def check(cfg: Config, rnd: int | None = None, strict: bool = True) -> dict:
    manifest = Manifest(cfg.run_dir)
    motifs = expected_motifs(cfg)
    # The target chain is reproduced verbatim too, but it is a separate chain;
    # check only motifs belonging to designed chains plus the target.
    rows = manifest.sequences.rows(round=rnd) if rnd is not None else list(manifest.sequences)
    if not rows:
        raise SystemExit("no sequences to validate; run `coupling design` first")

    failures: list[dict] = []
    for row in rows:
        seq = row["sequence"]
        missing = [name for name, sub in motifs.items() if sub and sub not in seq]
        if missing:
            failures.append({"seq_id": row["seq_id"], "missing": missing})

    report = {
        "checked": len(rows),
        "passed": len(rows) - len(failures),
        "failed": len(failures),
        "motifs": {k: len(v) for k, v in motifs.items()},
        "examples": failures[:5],
    }
    print(f"motif check: {report['passed']}/{report['checked']} sequences retain all "
          f"{len(motifs)} motifs")
    if failures:
        for f in failures[:5]:
            print(f"  FAIL {f['seq_id']}: missing {f['missing']}")
        if strict:
            raise SystemExit(
                f"{len(failures)} sequences lost motif residues -- the fixed-residue "
                "mapping is wrong; do not use these designs"
            )
    return report
