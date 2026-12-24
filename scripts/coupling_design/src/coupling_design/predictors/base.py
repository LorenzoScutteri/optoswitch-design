"""Predictor plug-in interface.

Adding Boltz-2 or AF3 means writing one class here, not touching the pipeline.
A predictor receives complex records (binder:target, already chain-broken) and
returns one Prediction per record.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol, runtime_checkable

# Chain labels a predictor gives a complex, in order: the designed chain is
# A and the targets follow. Positional, so they need not match the input
# PDB's own chain letters.
CHAIN_IDS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


@dataclass
class ComplexRecord:
    seq_id: str
    chains: list[str]          # [designed, *targets]

    @property
    def fasta(self) -> str:
        return f">{self.seq_id}\n{':'.join(self.chains)}\n"


@dataclass
class Prediction:
    seq_id: str
    structure: str | None = None    # path to predicted complex
    plddt: float | None = None
    iptm: float | None = None
    ptm: float | None = None
    extra: dict = field(default_factory=dict)

    def as_row(self, engine: str) -> dict:
        return {
            "seq_id": self.seq_id, "engine": engine, "structure": self.structure,
            "plddt": self.plddt, "iptm": self.iptm, "ptm": self.ptm, **self.extra,
        }


@runtime_checkable
class Predictor(Protocol):
    name: str

    def predict(self, records: list[ComplexRecord], out_dir: Path,
                options: dict) -> list[Prediction]:
        ...


def get_predictor(engine: str) -> Predictor:
    if engine == "none":
        from .none import NoPredictor
        return NoPredictor()
    if engine == "boltz2":
        from .boltz2 import Boltz2Predictor
        return Boltz2Predictor()
    if engine == "af3":
        from .af3 import AF3Predictor
        return AF3Predictor()
    raise SystemExit(f"unknown predictor: {engine!r}")
