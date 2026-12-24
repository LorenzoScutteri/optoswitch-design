"""Stage 5: refinement round.

Feed predicted complexes back into MPNN. The fixed-residue set is inherited
from the parent design row by `design_id` -- never re-derived from the
predicted file's name, which no longer resembles the RFD3 output.

Caveat: this assumes the predictor preserves residue order and numbers each
chain from 1, as the RFD3 design numbering does. The motif gate
(`coupling validate`) is what proves it held.
"""
from __future__ import annotations

from pathlib import Path

from ..config import Config
from ..manifest import Manifest


def run(cfg: Config, rnd: int) -> int:
    """Create round `rnd` design rows from round `rnd-1` predictions."""
    manifest = Manifest(cfg.run_dir)
    prev = rnd - 1
    seqs = {r["seq_id"]: r for r in manifest.sequences.rows(round=prev)}
    designs = {r["design_id"]: r for r in manifest.designs.rows(round=prev)}
    selected = manifest.selected.rows(round=prev) or list(manifest.selected)
    preds = {r["seq_id"]: r for r in manifest.predictions.rows(round=prev)}

    if not selected:
        raise SystemExit(
            f"nothing selected from round {prev}; run `coupling filter --round {prev}`"
        )

    rows = []
    for sel in selected:
        seq_id = sel["seq_id"]
        pred = preds.get(seq_id)
        structure = pred.get("structure") if pred else None
        if not structure or not Path(structure).exists():
            continue
        parent = designs.get(seqs.get(seq_id, {}).get("design_id"))
        if parent is None:
            continue
        rows.append({
            "design_id": f"r{rnd}-{seq_id}",
            "round": rnd,
            "topology": parent["topology"],
            "structure": structure,
            "rfd3_json": parent["rfd3_json"],
            # Inherited, not recomputed. This is the whole point.
            "fixed_ranges": parent["fixed_ranges"],
            "target_lengths": parent["target_lengths"],
            "contig": parent.get("contig"),
            "parent_design_id": parent["design_id"],
            "parent_seq_id": seq_id,
        })

    if not rows:
        raise SystemExit(
            "no predicted structures found for the selected sequences; "
            "a predictor must be wired up before refinement can run"
        )
    n = manifest.designs.append_new(rows)
    print(f"round {rnd}: seeded {n} designs from round {prev} predictions")
    return n
