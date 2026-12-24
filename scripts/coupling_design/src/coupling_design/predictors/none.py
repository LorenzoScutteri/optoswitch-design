"""Pass-through predictor: writes the complex FASTA and stops.

This is what makes `PDB in -> sequences out` a complete pipeline today. With
predict.engine: none the run ends after sequence design, and the FASTA it
writes is exactly what Boltz-2 or AF3 would consume later.
"""
from __future__ import annotations

from pathlib import Path

from .base import ComplexRecord, Prediction


class NoPredictor:
    name = "none"

    def predict(self, records: list[ComplexRecord], out_dir: Path,
                options: dict) -> list[Prediction]:
        out_dir.mkdir(parents=True, exist_ok=True)
        fasta = out_dir / "complexes.fasta"
        fasta.write_text("".join(r.fasta for r in records))
        print(f"[none] wrote {len(records)} complex records -> {fasta}")
        print("       set predict.engine to boltz2/af3 to score them")
        return []
