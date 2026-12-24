"""AlphaFold3 predictor.

Input : one JSON per complex (name, sequences, modelSeeds)
Run   : `python <af3_repo>/run/run_af3.py --input_dir <in> --output_dir <out>`
Output: <out>/<name>/<name>_summary_confidences.json
                    /<name>_model.cif

predict.options:
  runner       path to run_af3.py (required)
  python       interpreter, default "python"
  templates    {chain_id: path} passed through to AF3's per-chain templates
  seeds        model seeds, default [42]
  use_msa      false (default) -> unpairedMsa is the sequence itself
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from .base import CHAIN_IDS, ComplexRecord, Prediction

SAFE = re.compile(r"[^A-Za-z0-9._-]+")
SAMPLE_DIR = re.compile(r"^seed-\d+_sample-\d+$")


def _safe(name: str) -> str:
    return SAFE.sub("_", name)


class AF3Predictor:
    name = "af3"

    def write_inputs(self, records: list[ComplexRecord], in_dir: Path,
                     options: dict) -> dict[str, str]:
        in_dir.mkdir(parents=True, exist_ok=True)
        templates = options.get("templates") or {}
        seeds = list(options.get("seeds") or [42])
        name_map: dict[str, str] = {}

        for rec in records:
            stem = _safe(rec.seq_id)
            name_map[stem] = rec.seq_id
            sequences = []
            for idx, seq in enumerate(rec.chains):
                cid = CHAIN_IDS[idx]
                protein: dict = {"id": [cid], "sequence": seq}
                if not options.get("use_msa", False):
                    protein["unpairedMsa"] = f">101\n{seq}"
                if templates.get(cid):
                    protein["templates"] = str(templates[cid])
                sequences.append({"protein": protein})
            doc = {"name": stem, "sequences": sequences, "modelSeeds": seeds}
            (in_dir / f"{stem}.json").write_text(json.dumps(doc, indent=2))
        return name_map

    def parse_outputs(self, out_dir: Path, name_map: dict[str, str]) -> list[Prediction]:
        preds: list[Prediction] = []
        for summary in sorted(Path(out_dir).rglob("*_summary_confidences.json")):
            folder = summary.parent.name
            # AF3 also writes a summary inside each seed-N_sample-M/ directory.
            # Those are the individual samples; the top-level file is the
            # ranked best, and counting both would duplicate every complex.
            if SAMPLE_DIR.match(folder):
                continue
            data = json.loads(summary.read_text())
            cif = next(iter(sorted(summary.parent.glob("*_model.cif"))), None)
            preds.append(Prediction(
                seq_id=name_map.get(folder, folder),
                structure=str(cif) if cif else None,
                plddt=None,                      # AF3 pLDDT lives in the CIF B-factors
                iptm=data.get("iptm"),
                ptm=data.get("ptm"),
                extra={
                    "ranking_score": data.get("ranking_score"),
                    "actifptm": data.get("actifptm"),
                    "has_clash": data.get("has_clash"),
                    "fraction_disordered": data.get("fraction_disordered"),
                },
            ))
        return preds

    def predict(self, records: list[ComplexRecord], out_dir: Path,
                options: dict) -> list[Prediction]:
        out_dir = Path(out_dir)
        in_dir = out_dir / "inputs"
        name_map = self.write_inputs(records, in_dir, options)

        runner = options.get("runner")
        if not runner:
            raise SystemExit(
                "predict.options.runner must point at run_af3.py, e.g. "
                "/path/to/alphafold3/run/run_af3.py"
            )
        cmd = [options.get("python", "python"), str(Path(runner).expanduser()),
               "--input_dir", str(in_dir), "--output_dir", str(out_dir)]
        cmd += list(options.get("extra_args") or [])

        print(f"[af3] {len(records)} complexes -> {in_dir}")
        print("[af3] " + " ".join(cmd))
        if options.get("conda"):
            cmd = ["conda", "run", "-n", options["conda"], "--no-capture-output", *cmd]
        workdir = options.get("cwd")

        log = out_dir / "af3.log"
        with log.open("w") as fh:
            rc = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT,
                                cwd=workdir).returncode
        if rc != 0:
            tail = "\n".join(log.read_text().splitlines()[-25:])
            raise SystemExit(f"AF3 failed (exit {rc}); tail of {log}:\n{tail}")

        preds = self.parse_outputs(out_dir, name_map)
        print(f"[af3] parsed {len(preds)} predictions")
        return preds
