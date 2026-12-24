"""Stage 3: structure prediction of the designed complexes."""
from __future__ import annotations

from ..config import Config
from ..io.cif import target_template_dir
from ..io.fasta import split_chains
from ..manifest import Manifest
from ..predictors.base import CHAIN_IDS, ComplexRecord, get_predictor


def records_for(manifest: Manifest, rnd: int | None = None,
                dedup: bool = True) -> list[ComplexRecord]:
    rows = manifest.sequences.rows(round=rnd) if rnd is not None else list(manifest.sequences)
    seen: set[str] = set()
    out: list[ComplexRecord] = []
    for row in rows:
        seq = row["sequence"]
        if dedup:
            if seq in seen:
                continue
            seen.add(seq)
        out.append(ComplexRecord(
            seq_id=row["seq_id"],
            chains=split_chains(seq, row.get("target_lengths") or []),
        ))
    return out


def options_with_target_templates(cfg: Config, rnd: int) -> dict:
    """Predictor options, with a template for every target chain.

    The target is in the input PDB by construction -- carrying it through is
    the point of the pipeline -- so its template is written from there
    rather than shipped as a file. That keeps it correct for whatever system
    the config points at, instead of only the worked example.

    A template set explicitly in the config always wins. Chain labels are
    positional (designed chain first, then targets in config order), which
    is how the predictors number them.
    """
    opts = dict(cfg.predict.options or {})
    if cfg.predict.engine != "boltz2" or not cfg.target_chains:
        return opts

    templates = dict(opts.get("templates") or {})
    tdir = cfg.run_dir / f"round{rnd}" / "templates"
    for idx, pdb_chain in enumerate(cfg.target_chains):
        label = CHAIN_IDS[1 + idx]
        if label in templates:
            continue
        templates[label] = str(
            target_template_dir(cfg.input_pdb, pdb_chain, label, tdir)
        )
        print(f"[templates] chain {label} <- {cfg.input_pdb.name} chain {pdb_chain}")
    opts["templates"] = templates
    return opts


def run(cfg: Config, rnd: int = 0) -> int:
    manifest = Manifest(cfg.run_dir)
    records = records_for(manifest, rnd)
    if not records:
        raise SystemExit("no sequences to predict; run `coupling design` first")
    print(f"round {rnd}: {len(records)} unique complexes")

    predictor = get_predictor(cfg.predict.engine)
    out_dir = cfg.run_dir / f"round{rnd}" / "predictions" / predictor.name
    preds = predictor.predict(records, out_dir,
                              options_with_target_templates(cfg, rnd))
    rows = [p.as_row(predictor.name) | {"round": rnd} for p in preds]
    return manifest.predictions.append_new(rows)
