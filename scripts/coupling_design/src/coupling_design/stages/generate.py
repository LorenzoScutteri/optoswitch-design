"""Stage 1: RFD3 motif scaffolding.

All topologies go into ONE inputs JSON as separate example keys. RFD3 names
outputs '<json_stem>_<key>_<idx>_model_<n>', so designs from different
topologies can never collide -- which is what made earlier runs ambiguous
when a later stage had to find a design's metadata again.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from ..config import Config
from ..contigs import motif_tokens
from ..executor import Executor
from ..manifest import Manifest
from ..residues import compact, expand_ranges


def build_inputs_json(cfg: Config, path: Path) -> Path:
    fixed = cfg.resolved_fixed_atoms()
    spec = {}
    for name, contig in cfg.topologies.items():
        # Only fix atoms this topology actually references.
        here = set(motif_tokens(contig))
        spec[name] = {
            "input": str(cfg.input_pdb),
            "contig": contig,
            "select_fixed_atoms": {t: "ALL" for t in fixed if t in here},
        }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(spec, indent=2))
    return path


def rfd3_command(cfg: Config, inputs_json: Path, out_dir: Path) -> list[str]:
    n_batches = math.ceil(cfg.generate.n_designs / max(1, cfg.generate.diffusion_batch_size))
    cmd = [
        "rfd3", "design",
        f"out_dir={out_dir}",
        f"inputs={inputs_json}",
        f"diffusion_batch_size={cfg.generate.diffusion_batch_size}",
        f"n_batches={n_batches}",
        "skip_existing=True",
    ]
    if cfg.generate.ckpt_path:
        cmd.append(f"ckpt_path={Path(cfg.generate.ckpt_path).expanduser()}")
    for k, v in (cfg.generate.extra or {}).items():
        cmd.append(f"{k}={v}")
    return cmd


def fixed_residues_for(rfd3_json: dict) -> list[str]:
    """Map this design's motif residues into ITS OWN output numbering.

    Expanding `select_fixed_atoms` and mapping each label through
    `diffused_index_map` is the authoritative route. The result is stored in
    the manifest and never recomputed downstream.
    """
    index_map = rfd3_json["diffused_index_map"]
    spec_fixed = rfd3_json["specification"].get("select_fixed_atoms") or {}
    wanted = [r for rng, mode in spec_fixed.items() if mode == "ALL"
              for r in expand_ranges([rng])]
    mapped = [index_map[r] for r in wanted if r in index_map]
    missing = [r for r in wanted if r not in index_map]
    if missing:
        raise ValueError(
            f"{len(missing)} fixed residues absent from diffused_index_map "
            f"(first: {missing[:5]}) -- motif would be designed over"
        )
    return mapped


def target_lengths_for(rfd3_json: dict, target_chains: list[str]) -> list[int]:
    """Output length of each target chain, in contig order."""
    index_map = rfd3_json["diffused_index_map"]
    per_chain: dict[str, set] = {}
    for src, dst in index_map.items():
        if src[0] in target_chains:
            per_chain.setdefault(dst[0], set()).add(dst)
    return [len(per_chain[c]) for c in sorted(per_chain)]


def harvest(cfg: Config, out_dir: Path, rnd: int, manifest: Manifest) -> int:
    """Turn RFD3 outputs into manifest rows."""
    rows = []
    for meta_path in sorted(Path(out_dir).glob("*.json")):
        stem = meta_path.stem
        structure = _structure_for(meta_path)
        if structure is None:
            continue
        data = json.loads(meta_path.read_text())
        topology = (data.get("specification", {}).get("extra", {})
                    .get("example") or _topology_from_stem(stem, cfg))
        rows.append({
            "design_id": f"r{rnd}-{stem}",
            "round": rnd,
            "topology": topology,
            "structure": str(structure),
            "rfd3_json": str(meta_path),
            "fixed_ranges": compact(fixed_residues_for(data)),
            "target_lengths": target_lengths_for(data, cfg.target_chains),
            "contig": data.get("specification", {}).get("contig"),
            "metrics": data.get("metrics", {}),
        })
    return manifest.designs.append_new(rows)


def _structure_for(meta_path: Path) -> Path | None:
    for suffix in (".cif.gz", ".cif", ".pdb"):
        cand = meta_path.with_suffix("")
        cand = cand.parent / (cand.name + suffix)
        if cand.exists():
            return cand
    return None


def _topology_from_stem(stem: str, cfg: Config) -> str:
    for name in cfg.topologies:
        if f"_{name}_" in stem or stem.startswith(f"{name}_"):
            return name
    return "unknown"


def run(cfg: Config, executor: Executor, rnd: int = 0) -> int:
    run_dir = cfg.run_dir
    out_dir = run_dir / f"round{rnd}" / "backbones"
    out_dir.mkdir(parents=True, exist_ok=True)
    inputs_json = build_inputs_json(cfg, run_dir / f"round{rnd}" / "rfd3_inputs.json")
    executor.run(rfd3_command(cfg, inputs_json, out_dir),
                 name=f"generate_r{rnd}", log_dir=run_dir / "logs",
                 env=cfg.env("models"))
    if executor.mode == "slurm":
        print("submitted; run `coupling harvest` once the job finishes")
        return 0
    n = harvest(cfg, out_dir, rnd, Manifest(run_dir))
    print(f"harvested {n} designs -> {run_dir / 'designs.jsonl'}")
    return n
