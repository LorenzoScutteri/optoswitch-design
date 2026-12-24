"""Run a command locally, or submit it to SLURM."""
from __future__ import annotations

import shlex
import subprocess
import sys
from pathlib import Path


class Executor:
    def __init__(self, mode: str = "local", slurm_opts: str = "", env_setup: str = ""):
        if mode not in {"local", "slurm", "dry"}:
            raise SystemExit(f"unknown executor: {mode!r}")
        self.mode = mode
        self.slurm_opts = slurm_opts
        self.env_setup = env_setup

    def run(self, cmd: list[str], *, name: str, log_dir: Path,
            cwd: Path | None = None, env=None) -> None:
        if env is not None:
            cmd = env.wrap(cmd)
            cwd = Path(env.cwd) if env.cwd else cwd
        log_dir = Path(log_dir)
        log_dir.mkdir(parents=True, exist_ok=True)
        pretty = " ".join(shlex.quote(c) for c in cmd)

        if self.mode == "dry":
            print(f"[dry] {name}: {pretty}")
            return

        if self.mode == "local":
            print(f"[run] {name}: {pretty}", flush=True)
            log = log_dir / f"{name}.log"
            with log.open("w") as fh:
                proc = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, cwd=cwd)
            if proc.returncode != 0:
                tail = "\n".join(log.read_text().splitlines()[-25:])
                raise SystemExit(
                    f"{name} failed (exit {proc.returncode}); last lines of {log}:\n{tail}"
                )
            return

        script = log_dir / f"{name}.sbatch"
        script.write_text(
            "#!/bin/bash\n"
            f"#SBATCH -J {name}\n"
            f"#SBATCH --output={log_dir / (name + '.out')}\n"
            f"{self.slurm_opts}\n\n"
            f"{self.env_setup}\n"
            + (f"cd {cwd}\n" if cwd else "")
            + f"{pretty}\n"
        )
        print(f"[slurm] submitting {script}")
        try:
            out = subprocess.run(
                ["sbatch", str(script)], capture_output=True, text=True
            )
        except FileNotFoundError:
            raise SystemExit(
                "sbatch not found on this node. Submit from a login node, or "
                f"use --executor local. The job script is ready at {script}"
            )
        if out.returncode != 0:
            raise SystemExit(f"sbatch failed: {out.stderr.strip()}")
        print(out.stdout.strip(), file=sys.stderr)
