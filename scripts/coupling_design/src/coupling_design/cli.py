"""coupling -- command line interface."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import Config
from .executor import Executor
from .io.fasta import dedup, split_chains, write_fasta
from .manifest import Manifest
from .stages import design as design_stage
from .stages import filter as filter_stage
from .stages import generate as generate_stage
from .stages import predict as predict_stage
from .stages import refine as refine_stage
from .stages import validate as validate_stage
from . import doctor as doctor_mod


def _executor(args) -> Executor:
    return Executor(args.executor, slurm_opts=args.slurm_opts, env_setup=args.env_setup)


def cmd_generate(cfg, args):
    generate_stage.run(cfg, _executor(args), args.round)


def cmd_design(cfg, args):
    design_stage.run(cfg, _executor(args), args.round)


def cmd_validate(cfg, args):
    validate_stage.check(cfg, args.round, strict=not args.no_strict)


def cmd_predict(cfg, args):
    predict_stage.run(cfg, args.round)


def cmd_filter(cfg, args):
    filter_stage.run(cfg, args.round)


def cmd_refine(cfg, args):
    refine_stage.run(cfg, args.round)


def cmd_harvest(cfg, args):
    manifest = Manifest(cfg.run_dir)
    rnd = args.round
    if args.stage in ("generate", "all"):
        out = cfg.run_dir / f"round{rnd}" / "backbones"
        print(f"generate: +{generate_stage.harvest(cfg, out, rnd, manifest)} designs")
    if args.stage in ("design", "all"):
        out = cfg.run_dir / f"round{rnd}" / "sequences"
        rows = manifest.designs.rows(round=rnd)
        print(f"design: +{design_stage.harvest(cfg, out, rows, manifest)} sequences")


def cmd_doctor(cfg, args):
    raise SystemExit(doctor_mod.run(cfg, deep=args.deep))


def cmd_status(cfg, args):
    manifest = Manifest(cfg.run_dir)
    print(f"run : {cfg.run_id}  ({cfg.run_dir})")
    print(f"rows: {manifest.summary()}")
    rounds = sorted({r.get("round", 0) for r in manifest.designs})
    for rnd in rounds:
        d = len(manifest.designs.rows(round=rnd))
        s = len(manifest.sequences.rows(round=rnd))
        p = len(manifest.predictions.rows(round=rnd))
        print(f"  round {rnd}: designs={d} sequences={s} predictions={p}")


def cmd_export(cfg, args):
    manifest = Manifest(cfg.run_dir)
    rows = manifest.selected.rows(round=args.round) or manifest.sequences.rows(round=args.round)
    if not rows:
        raise SystemExit("nothing to export")
    records = []
    for r in rows:
        chains = split_chains(r["sequence"], r.get("target_lengths") or [])
        seq = ":".join(chains) if args.complex else chains[0]
        records.append((r["seq_id"], seq))
    if args.unique:
        records = dedup(records)
    out = Path(args.out or (cfg.run_dir / "designs.fasta"))
    n = write_fasta(out, records)
    print(f"wrote {n} sequences -> {out}")


def cmd_run(cfg, args):
    ex = _executor(args)
    generate_stage.run(cfg, ex, 0)
    design_stage.run(cfg, ex, 0)
    validate_stage.check(cfg, 0, strict=True)
    if cfg.predict.engine != "none":
        predict_stage.run(cfg, 0)
        filter_stage.run(cfg, 0)
        for rnd in range(1, cfg.refine.rounds + 1):
            refine_stage.run(cfg, rnd)
            design_stage.run(cfg, ex, rnd)
            validate_stage.check(cfg, rnd, strict=True)
            predict_stage.run(cfg, rnd)
            filter_stage.run(cfg, rnd)
    else:
        predict_stage.run(cfg, 0)   # NoPredictor writes complexes.fasta
    cmd_export(cfg, argparse.Namespace(round=None, out=None, complex=False, unique=True))


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="coupling", description=__doc__)
    p.add_argument("-c", "--config", required=True, help="path to run config YAML")
    p.add_argument("--executor", default="local", choices=["local", "slurm", "dry"])
    p.add_argument("--slurm-opts", dest="slurm_opts", default=
                   "#SBATCH --time 1-00:00:00\n#SBATCH --gres=gpu:1\n"
                   "#SBATCH --cpus-per-task 8\n#SBATCH --mem=46000")
    # Environments are handled per stage via config `environments:`; this is
    # only for extra setup a site needs (module loads, exports).
    p.add_argument("--env-setup", dest="env_setup", default="")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, *, rounds=True, **kw):
        sp = sub.add_parser(name, **kw)
        sp.set_defaults(fn=fn)
        if rounds:
            sp.add_argument("--round", type=int, default=0)
        return sp

    add("generate", cmd_generate, help="RFD3 motif scaffolding")
    add("design", cmd_design, help="ProteinMPNN sequence design")
    sp = add("validate", cmd_validate, help="check motifs survived")
    sp.add_argument("--no-strict", action="store_true")
    add("predict", cmd_predict, help="structure prediction")
    add("filter", cmd_filter, help="rank and select")
    sp = add("refine", cmd_refine, help="seed a refinement round")
    sp.set_defaults(round=1)
    sp = add("harvest", cmd_harvest, help="re-scan outputs into the manifest")
    sp.add_argument("--stage", default="all", choices=["generate", "design", "all"])
    sp = add("doctor", cmd_doctor, rounds=False,
             help="preflight: envs, checkpoints, weights, GPU")
    sp.add_argument("--deep", action="store_true")
    add("status", cmd_status, rounds=False, help="manifest summary")
    sp = add("export", cmd_export, help="write FASTA")
    sp.set_defaults(round=None)
    sp.add_argument("--out")
    sp.add_argument("--complex", action="store_true", help="include target chain")
    sp.add_argument("--unique", action="store_true", default=True)
    add("run", cmd_run, rounds=False, help="generate -> design -> validate -> ...")

    args = p.parse_args(argv)
    cfg = Config.load(args.config)
    args.fn(cfg, args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
