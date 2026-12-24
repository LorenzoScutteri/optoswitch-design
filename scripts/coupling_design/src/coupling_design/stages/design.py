"""Stage 2: ProteinMPNN sequence design.

The MPNN CLI only accepts one structure per invocation, but the JSON config
it builds internally carries an `inputs` LIST, and the engine loads the
checkpoint once (MPNNInferenceEngine.__init__) then iterates (run()). So we
write the config ourselves and hand it thousands of structures per process.

Measured on the original run: one process per structure cost 9.8 s/structure
(3832 structures in 10.4 h), essentially all of it interpreter start-up and
checkpoint loading.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from ..config import Config
from ..executor import Executor
from ..io.fasta import parse_mpnn_fasta
from ..manifest import Manifest
from ..residues import expand_ranges


def build_config_json(cfg: Config, rows: list[dict], out_dir: Path, path: Path) -> Path:
    # Never request fewer sequences than asked for: a batch_size larger than
    # seqs_per_backbone would otherwise round the count up silently.
    want = max(1, cfg.design.seqs_per_backbone)
    batch = max(1, min(cfg.design.batch_size, want))
    n_batches = math.ceil(want / batch)

    inputs = []
    for i, row in enumerate(rows):
        inputs.append({
            "structure_path": str(row["structure"]),
            "name": row["design_id"],
            "seed": cfg.design.seed + i,
            "batch_size": batch,
            "number_of_batches": n_batches,
            # Expanded from the compact ranges stored at generation time.
            "fixed_residues": expand_ranges(row["fixed_ranges"]),
            "temperature": cfg.design.temperature,
        })
    config = {
        "model_type": cfg.design.model_type,
        "checkpoint_path": str(Path(cfg.design.checkpoint).expanduser()),
        "is_legacy_weights": bool(cfg.design.is_legacy_weights),
        "out_directory": str(out_dir),
        # Must be real JSON booleans: the engine type-checks these.
        "write_fasta": True,
        "write_structures": False,
        "inputs": inputs,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, indent=1))
    return path


def harvest(cfg: Config, out_dir: Path, rows: list[dict], manifest: Manifest) -> int:
    by_id = {r["design_id"]: r for r in rows}
    out_rows = []
    for fa in sorted(Path(out_dir).glob("*.fa")):
        design_id = _design_id_for(fa.name, by_id)
        if design_id is None:
            continue
        design = by_id[design_id]
        for rec in parse_mpnn_fasta(fa):
            out_rows.append({
                "seq_id": rec["name"],
                "design_id": design_id,
                "round": design["round"],
                "topology": design["topology"],
                "sequence": rec["sequence"],
                "recovery": rec["recovery"],
                "target_lengths": design["target_lengths"],
            })
    return manifest.sequences.append_new(out_rows)


def _design_id_for(filename: str, by_id: dict) -> str | None:
    stem = filename
    for suffix in (".fa", ".cif", ".cif.gz", ".pdb"):
        stem = stem.replace(suffix, "")
    if stem in by_id:
        return stem
    for did in by_id:
        if stem.startswith(did):
            return did
    return None


def run(cfg: Config, executor: Executor, rnd: int = 0) -> int:
    run_dir = cfg.run_dir
    manifest = Manifest(run_dir)
    designs = manifest.designs.rows(round=rnd)
    if not designs:
        raise SystemExit(f"no designs for round {rnd}; run `coupling generate` first")

    done = {r["design_id"] for r in manifest.sequences.rows(round=rnd)}
    todo = [d for d in designs if d["design_id"] not in done]
    print(f"round {rnd}: {len(designs)} designs, {len(todo)} still to design")
    if not todo:
        return 0

    out_dir = run_dir / f"round{rnd}" / "sequences"
    out_dir.mkdir(parents=True, exist_ok=True)
    chunk = max(1, cfg.design.chunk_size)
    total = 0
    for start in range(0, len(todo), chunk):
        part = todo[start: start + chunk]
        tag = f"design_r{rnd}_{start // chunk:04d}"
        cfg_json = build_config_json(
            cfg, part, out_dir, run_dir / f"round{rnd}" / "mpnn" / f"{tag}.json"
        )
        executor.run(["mpnn", "--config_json", str(cfg_json)],
                     name=tag, log_dir=run_dir / "logs",
                     env=cfg.env("models"))
        if executor.mode != "slurm":
            total += harvest(cfg, out_dir, part, manifest)
    if executor.mode == "slurm":
        print("submitted; run `coupling harvest --stage design` when jobs finish")
        return 0
    print(f"harvested {total} sequences -> {run_dir / 'sequences.jsonl'}")
    return total
