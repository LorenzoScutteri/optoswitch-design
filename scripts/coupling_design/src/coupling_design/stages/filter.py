"""Stage 4: rank and select.

Thresholds mirror the screening used in the original campaign:
Boltz-2 iptm >= 0.8 and complex_iplddt >= 0.8; AF3 iptm >= 0.7.
"""
from __future__ import annotations

from ..config import Config
from ..manifest import Manifest


def _passes(pred: dict, cfg: Config) -> bool:
    f = cfg.filter
    if f.min_iptm is not None and (pred.get("iptm") or 0) < f.min_iptm:
        return False
    if f.min_complex_iplddt is not None and (pred.get("complex_iplddt") or 0) < f.min_complex_iplddt:
        return False
    if f.min_plddt is not None and (pred.get("plddt") or 0) < f.min_plddt:
        return False
    return True


def _score(pred: dict, cfg: Config) -> float:
    for key in (cfg.filter.rank_by, "iptm", "ranking_score", "plddt"):
        v = pred.get(key)
        if v is not None:
            return float(v)
    return 0.0


def run(cfg: Config, rnd: int = 0) -> int:
    manifest = Manifest(cfg.run_dir)
    seqs = {r["seq_id"]: r for r in manifest.sequences.rows(round=rnd)}
    preds = {r["seq_id"]: r for r in manifest.predictions.rows(round=rnd)}

    scored: list[tuple[float, dict]] = []
    if not preds:
        print("no predictions -- falling back to MPNN sequence recovery")
        print("  (set predict.engine to boltz2/af3 for confidence-based selection)")
        scored = [((r.get("recovery") or 0.0), r) for r in seqs.values()]
    else:
        rejected = 0
        for seq_id, pred in preds.items():
            row = seqs.get(seq_id)
            if row is None:
                continue
            if not _passes(pred, cfg):
                rejected += 1
                continue
            score = _score(pred, cfg)
            scored.append((score, row | {"score": score,
                                         "iptm": pred.get("iptm"),
                                         "plddt": pred.get("plddt"),
                                         "structure": pred.get("structure")}))
        print(f"{len(scored)} passed thresholds, {rejected} rejected")

    by_topology: dict[str, list] = {}
    for score, row in scored:
        by_topology.setdefault(row.get("topology", "unknown"), []).append((score, row))

    selected = []
    for topology, items in sorted(by_topology.items()):
        items.sort(key=lambda x: x[0], reverse=True)
        keep = items[: cfg.filter.keep_per_topology]
        selected.extend(r for _, r in keep)
        print(f"  {topology}: kept {len(keep)}/{len(items)}")

    n = manifest.selected.append_new(selected)
    print(f"selected {n} sequences -> {cfg.run_dir / 'selected.jsonl'}")
    return n
