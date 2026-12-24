"""Preflight checks.

Everything this pipeline needs lives outside the repo: three conda
environments, two multi-gigabyte checkpoints, a Boltz cache, AF3 weights.
`coupling doctor` verifies all of it in seconds so a run does not fail an hour
into a GPU allocation.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from .config import Config
from .contigs import input_chains
from .io.pdbseq import motif_sequences

OK, WARN, FAIL = "PASS", "WARN", "FAIL"


class Report:
    def __init__(self):
        self.rows: list[tuple[str, str, str]] = []

    def add(self, status: str, what: str, detail: str = "") -> None:
        self.rows.append((status, what, detail))

    @property
    def failed(self) -> int:
        return sum(1 for s, _, _ in self.rows if s == FAIL)

    def render(self) -> str:
        width = max((len(w) for _, w, _ in self.rows), default=10)
        lines = []
        for status, what, detail in self.rows:
            mark = {OK: "ok  ", WARN: "warn", FAIL: "FAIL"}[status]
            lines.append(f"  [{mark}] {what.ljust(width)}  {detail}")
        return "\n".join(lines)


def _run(cmd: list[str], timeout: int = 120) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr).strip()
    except FileNotFoundError:
        return 127, "command not found"
    except subprocess.TimeoutExpired:
        return 124, "timed out"


def _check_tool(rep: Report, cfg: Config, env_name: str, tool: str) -> None:
    env = cfg.env(env_name)
    cmd = env.wrap(["which", tool])
    rc, out = _run(cmd)
    where = f"env={env.conda}" if env.conda else "current env"
    if rc == 0 and out:
        rep.add(OK, f"{tool} ({where})", out.splitlines()[-1])
    else:
        rep.add(FAIL, f"{tool} ({where})", out[:80] or "not found")


def check(cfg: Config, deep: bool = False) -> Report:
    rep = Report()

    # --- input structure -------------------------------------------------
    if cfg.input_pdb.exists():
        rep.add(OK, "input_pdb", str(cfg.input_pdb))
        motifs = motif_sequences(cfg.input_pdb, cfg.resolved_fixed_atoms())
        missing = [r for r in cfg.resolved_fixed_atoms() if r not in motifs]
        if missing:
            rep.add(FAIL, "motif residues", f"absent from PDB: {missing}")
        else:
            rep.add(OK, "motif residues",
                    ", ".join(f"{k}={len(v)}aa" for k, v in motifs.items()))
    else:
        rep.add(FAIL, "input_pdb", f"missing: {cfg.input_pdb}")

    for name, contig in cfg.topologies.items():
        chains = input_chains(contig)
        missing = [c for c in cfg.target_chains if c not in chains]
        rep.add(FAIL if missing else OK, f"contig {name}",
                f"target {missing} absent" if missing else f"chains {chains}")

    # --- model CLIs ------------------------------------------------------
    _check_tool(rep, cfg, "models", "rfd3")
    _check_tool(rep, cfg, "models", "mpnn")

    # --- checkpoints -----------------------------------------------------
    ck = cfg.generate.ckpt_path
    if ck:
        p = Path(ck).expanduser()
        rep.add(OK if p.exists() else FAIL, "rfd3 checkpoint",
                f"{p} ({p.stat().st_size // 2**30} GiB)" if p.exists() else f"missing: {p}")
    else:
        found = list(Path.home().glob(".foundry/checkpoints/rfd3*"))
        rep.add(OK if found else WARN, "rfd3 checkpoint",
                str(found[0]) if found else
                "generate.ckpt_path unset and none in ~/.foundry -- rfd3 must find it itself")

    mp = Path(cfg.design.checkpoint).expanduser()
    rep.add(OK if mp.exists() else FAIL, "mpnn checkpoint",
            str(mp) if mp.exists() else f"missing: {mp}")

    # --- predictor -------------------------------------------------------
    engine = cfg.predict.engine
    opts = cfg.predict.options or {}
    if engine == "none":
        rep.add(WARN, "predictor", "engine=none -- run stops after sequences")
    elif engine == "boltz2":
        _check_tool(rep, cfg, "boltz2", opts.get("binary", "boltz"))
        cache = opts.get("cache")
        if cache:
            c = Path(cache).expanduser()
            ckpts = list(c.glob("*.ckpt")) if c.is_dir() else []
            rep.add(OK if ckpts else FAIL, "boltz cache",
                    f"{c} ({len(ckpts)} ckpt)" if ckpts else f"no .ckpt in {c}")
        else:
            rep.add(WARN, "boltz cache", "predict.options.cache unset; boltz will download")
    elif engine == "af3":
        runner = opts.get("runner")
        if not runner:
            rep.add(FAIL, "af3 runner", "predict.options.runner unset")
        else:
            p = Path(runner).expanduser()
            rep.add(OK if p.exists() else FAIL, "af3 runner",
                    str(p) if p.exists() else f"missing: {p}")
        env = cfg.env("af3")
        rc, out = _run(env.wrap(["python", "-c", "import sys;print(sys.executable)"]))
        rep.add(OK if rc == 0 else FAIL, "af3 python",
                out.splitlines()[-1] if rc == 0 else out[:80])

    # --- compute ---------------------------------------------------------
    rc, out = _run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"])
    if rc == 0 and out:
        rep.add(OK, "gpu", out.splitlines()[0])
    else:
        rep.add(WARN, "gpu", "no GPU visible here -- submit to a GPU node")
    rep.add(OK if shutil.which("sbatch") else WARN, "slurm",
            "sbatch available" if shutil.which("sbatch") else "no sbatch; use --executor local")

    # --- workdir ---------------------------------------------------------
    try:
        cfg.run_dir.mkdir(parents=True, exist_ok=True)
        probe = cfg.run_dir / ".write_probe"
        probe.write_text("x"); probe.unlink()
        rep.add(OK, "workdir writable", str(cfg.run_dir))
    except Exception as exc:
        rep.add(FAIL, "workdir writable", f"{cfg.run_dir}: {exc}")

    return rep


def run(cfg: Config, deep: bool = False) -> int:
    print(f"coupling doctor -- {cfg.run_id}\n")
    rep = check(cfg, deep)
    print(rep.render())
    print()
    if rep.failed:
        print(f"{rep.failed} check(s) failed -- fix these before running")
        return 1
    print("all required checks passed")
    return 0
