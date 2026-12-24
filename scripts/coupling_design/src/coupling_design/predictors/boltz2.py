"""Boltz-2 predictor.

Input : one YAML per complex, plus a single-sequence a3m per chain.
Run   : `boltz predict <input_dir> --out_dir <out> --cache <cache>`
Output: <out>/**/predictions/<name>/confidence_<name>_model_0.json
                                   /<name>_model_0.cif

Single-sequence MSAs are the default: these are de novo designs, so a real
MSA is meaningless for the designed chain and costs a lot of time.

predict.options:
  cache        Boltz model cache directory (required for offline clusters)
  binary       executable name, default "boltz"
  templates    {chain_id: path-to-dir-of-cifs}, optional
  use_msa      false (default) -> single-sequence a3m
  devices/accelerator/extra_args passed through
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import yaml

from .base import CHAIN_IDS, ComplexRecord, Prediction

SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def _safe(name: str) -> str:
    return SAFE.sub("_", name)


class Boltz2Predictor:
    name = "boltz2"

    def write_inputs(self, records: list[ComplexRecord], in_dir: Path,
                     msa_dir: Path, options: dict) -> dict[str, str]:
        in_dir.mkdir(parents=True, exist_ok=True)
        msa_dir.mkdir(parents=True, exist_ok=True)
        templates = options.get("templates") or {}
        name_map: dict[str, str] = {}

        for rec in records:
            stem = _safe(rec.seq_id)
            name_map[stem] = rec.seq_id
            sequences = []
            for idx, seq in enumerate(rec.chains):
                cid = CHAIN_IDS[idx]
                entry = {"id": cid, "sequence": seq, "cyclic": False}
                if not options.get("use_msa", False):
                    a3m = msa_dir / f"{stem}_{cid}.a3m"
                    a3m.write_text(f">{cid}_self\n{seq}\n")
                    entry["msa"] = str(a3m)
                sequences.append({"protein": entry})

            doc: dict = {"sequences": sequences}
            tmpl = []
            for idx in range(len(rec.chains)):
                cid = CHAIN_IDS[idx]
                tdir = templates.get(cid)
                if tdir and Path(tdir).is_dir():
                    for cif in sorted(Path(tdir).glob("*.cif")):
                        tmpl.append({"cif": str(cif), "chains": [cid]})
            if tmpl:
                doc["templates"] = tmpl

            (in_dir / f"{stem}.yaml").write_text(yaml.dump(doc, sort_keys=False))
        return name_map

    def parse_outputs(self, out_dir: Path, name_map: dict[str, str]) -> list[Prediction]:
        preds: list[Prediction] = []
        for conf in sorted(Path(out_dir).rglob("predictions/*/confidence_*.json")):
            folder = conf.parent.name
            data = json.loads(conf.read_text())
            cif = next(iter(sorted(conf.parent.glob("*_model_0.cif"))), None)
            preds.append(Prediction(
                seq_id=name_map.get(folder, folder),
                structure=str(cif) if cif else None,
                plddt=data.get("complex_plddt"),
                iptm=data.get("iptm"),
                ptm=data.get("ptm"),
                extra={
                    "complex_iplddt": data.get("complex_iplddt"),
                    "confidence_score": data.get("confidence_score"),
                    "complex_ipde": data.get("complex_ipde"),
                },
            ))
        return preds

    def predict(self, records: list[ComplexRecord], out_dir: Path,
                options: dict) -> list[Prediction]:
        out_dir = Path(out_dir)
        in_dir, msa_dir = out_dir / "inputs", out_dir / "msa"
        name_map = self.write_inputs(records, in_dir, msa_dir, options)

        cmd = [options.get("binary", "boltz"), "predict", str(in_dir),
               "--out_dir", str(out_dir)]
        if options.get("cache"):
            cmd += ["--cache", str(Path(options["cache"]).expanduser())]
        if options.get("devices"):
            cmd += ["--devices", str(options["devices"])]
        if options.get("accelerator"):
            cmd += ["--accelerator", str(options["accelerator"])]
        cmd += list(options.get("extra_args") or [])

        print(f"[boltz2] {len(records)} complexes -> {in_dir}")
        print("[boltz2] " + " ".join(cmd))
        if options.get("conda"):
            cmd = ["conda", "run", "-n", options["conda"], "--no-capture-output", *cmd]
        workdir = options.get("cwd")

        log = out_dir / "boltz.log"
        with log.open("w") as fh:
            rc = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT,
                                cwd=workdir).returncode
        if rc != 0:
            tail = "\n".join(log.read_text().splitlines()[-25:])
            raise SystemExit(f"boltz failed (exit {rc}); tail of {log}:\n{tail}")

        preds = self.parse_outputs(out_dir, name_map)
        print(f"[boltz2] parsed {len(preds)} predictions")
        return preds
