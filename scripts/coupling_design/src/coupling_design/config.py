"""Run configuration, loaded from YAML."""
from __future__ import annotations

import dataclasses
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .contigs import fixed_atoms_from_contigs, input_chains

ENV_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def _expand(value: str) -> str:
    """Substitute ${VAR} and ${VAR:-default} from the environment.

    Machine-specific paths -- checkpoints, caches, the AF3 checkout -- live
    in environment variables rather than in the committed config, so the
    configs stay portable and nobody's directory layout ships with the
    repo. An unset variable with no default is left as written, so `doctor`
    reports the literal ${NAME} and it is obvious what to set.
    """
    def one(m: re.Match) -> str:
        val = os.environ.get(m.group(1))
        if val:
            return val
        return m.group(0) if m.group(2) is None else m.group(2)

    return ENV_RE.sub(one, value)


def _expand_tree(node):
    if isinstance(node, str):
        return _expand(node)
    if isinstance(node, dict):
        return {k: _expand_tree(v) for k, v in node.items()}
    if isinstance(node, list):
        return [_expand_tree(v) for v in node]
    return node


def _resolve(value: str, roots: list[Path]) -> Path:
    """Resolve a possibly-relative path against the first root where it
    exists; fall back to the first root so the error message is useful."""
    p = Path(str(value)).expanduser()
    if p.is_absolute():
        return p
    for root in roots:
        cand = (root / p).resolve()
        if cand.exists():
            return cand
    return (roots[0] / p).resolve()


@dataclass
class EnvCfg:
    """How to invoke a tool that lives in a different conda environment."""
    conda: str | None = None          # conda/mamba env name
    cwd: str | None = None            # run from here (AF3 needs its repo root)
    prefix: list = field(default_factory=list)   # or an explicit wrapper

    def wrap(self, cmd: list[str]) -> list[str]:
        if self.prefix:
            return [*self.prefix, *cmd]
        if self.conda:
            return ["conda", "run", "-n", self.conda, "--no-capture-output", *cmd]
        return list(cmd)


@dataclass
class GenerateCfg:
    n_designs: int = 100              # per topology
    diffusion_batch_size: int = 8
    ckpt_path: str | None = None
    extra: dict = field(default_factory=dict)   # raw rfd3 key=value overrides


@dataclass
class DesignCfg:
    checkpoint: str = "~/.foundry/checkpoints/solublempnn_v_48_020.pt"
    model_type: str = "protein_mpnn"
    is_legacy_weights: bool = True
    seqs_per_backbone: int = 4
    batch_size: int = 4
    temperature: float = 0.1
    chunk_size: int = 500
    seed: int = 1


@dataclass
class PredictCfg:
    engine: str = "none"              # none | boltz2 | af3
    options: dict = field(default_factory=dict)


@dataclass
class FilterCfg:
    keep_per_topology: int = 500
    # Defaults match boltz/screen.py (iptm >= 0.8, complex_iplddt >= 0.8).
    # AF3 screening in summarize_simple.py used iptm >= 0.7.
    min_iptm: float | None = None
    min_complex_iplddt: float | None = None
    min_plddt: float | None = None
    rank_by: str = "iptm"


@dataclass
class RefineCfg:
    rounds: int = 0


@dataclass
class Config:
    run_id: str
    input_pdb: Path
    topologies: dict[str, str]
    target_chains: list[str] = field(default_factory=list)
    fixed_atoms: list[str] | None = None
    workdir: Path = Path("runs")
    environments: dict = field(default_factory=dict)
    generate: GenerateCfg = field(default_factory=GenerateCfg)
    design: DesignCfg = field(default_factory=DesignCfg)
    predict: PredictCfg = field(default_factory=PredictCfg)
    filter: FilterCfg = field(default_factory=FilterCfg)
    refine: RefineCfg = field(default_factory=RefineCfg)

    # -- derived ----------------------------------------------------------
    @property
    def run_dir(self) -> Path:
        return self.workdir / self.run_id

    def env(self, name: str) -> "EnvCfg":
        """Environment for a stage; an empty one means 'use the current env'."""
        return self.environments.get(name) or EnvCfg()

    def resolved_fixed_atoms(self) -> list[str]:
        if self.fixed_atoms:
            return list(self.fixed_atoms)
        return fixed_atoms_from_contigs(self.topologies.values())

    # -- loading ----------------------------------------------------------
    @classmethod
    def load(cls, path: str | Path) -> "Config":
        path = Path(path).expanduser().resolve()
        raw = _expand_tree(yaml.safe_load(path.read_text()) or {})
        base = path.parent

        def sub(key, kls):
            return kls(**(raw.get(key) or {}))

        # Relative paths are resolved against the project root: the config
        # file's directory, or its parent when the config sits in configs/.
        root = base.parent if base.name == "configs" else base
        input_pdb = _resolve(raw["input_pdb"], [root, base, Path.cwd()])
        workdir = Path(str(raw.get("workdir", "runs"))).expanduser()
        if not workdir.is_absolute():
            workdir = (root / workdir).resolve()

        cfg = cls(
            run_id=raw["run_id"],
            input_pdb=input_pdb,
            topologies=dict(raw["topologies"]),
            target_chains=list(raw.get("target_chains") or []),
            fixed_atoms=raw.get("fixed_atoms"),
            workdir=workdir,
            environments={k: EnvCfg(**(v or {}))
                          for k, v in (raw.get("environments") or {}).items()},
            generate=sub("generate", GenerateCfg),
            design=sub("design", DesignCfg),
            predict=sub("predict", PredictCfg),
            filter=sub("filter", FilterCfg),
            refine=sub("refine", RefineCfg),
        )

        # Template directories ship with the repo, so they are written
        # relative to the project root in the configs. Resolve them the same
        # way as input_pdb, otherwise they would only work when the process
        # happened to be started from the root.
        tmpl = cfg.predict.options.get("templates")
        if isinstance(tmpl, dict):
            cfg.predict.options["templates"] = {
                chain: str(_resolve(p, [root, base, Path.cwd()]))
                for chain, p in tmpl.items()
            }

        cfg.validate()
        return cfg

    def validate(self) -> None:
        errs: list[str] = []
        if not self.input_pdb.exists():
            errs.append(f"input_pdb does not exist: {self.input_pdb}")
        if not self.topologies:
            errs.append("at least one topology is required")
        for name, contig in self.topologies.items():
            chains = input_chains(contig)
            if not chains:
                errs.append(f"topology {name!r}: contig names no input residues")
            for tc in self.target_chains:
                if tc not in chains:
                    errs.append(
                        f"topology {name!r}: target chain {tc!r} absent from contig; "
                        "the target must be present so binding mode is preserved"
                    )
        if self.predict.engine not in {"none", "boltz2", "af3"}:
            errs.append(f"unknown predict.engine: {self.predict.engine!r}")
        if errs:
            raise SystemExit("config errors:\n  - " + "\n  - ".join(errs))

    def to_dict(self) -> dict:
        d = dataclasses.asdict(self)
        d["input_pdb"] = str(self.input_pdb)
        d["workdir"] = str(self.workdir)
        return d
