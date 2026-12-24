"""Write selected chains of a structure out as mmCIF.

Used to build a prediction template for the target from the run's own input
PDB. The target is present in that PDB by construction -- keeping it there
is the premise of the pipeline -- so templating it needs no extra file and
works for whatever system the config points at.
"""
from __future__ import annotations

from pathlib import Path


def write_chains_as_cif(pdb_path: str | Path, chains: list[str],
                        out_path: str | Path, name: str | None = None) -> Path:
    """Extract `chains` from `pdb_path` and write them as mmCIF.

    gemmi does the conversion: predictors parse templates with gemmi too, so
    the entity records they need come out right. Chains are renamed to the
    labels the predictor uses, which are positional (the designed chain is
    A, targets follow), not the input PDB's own chain letters.
    """
    import gemmi

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    st = gemmi.read_structure(str(pdb_path))
    st.setup_entities()
    if len(st) > 1:
        for i in range(len(st) - 1, 0, -1):
            del st[i]

    model = st[0]
    keep = list(chains)
    missing = [c for c in keep if c not in {ch.name for ch in model}]
    if missing:
        raise SystemExit(
            f"{pdb_path}: no chain {', '.join(missing)} to build a template from"
        )
    for ch in [c.name for c in model]:
        if ch not in keep:
            model.remove_chain(ch)

    # Produce the numbering and sequence records a deposited mmCIF has.
    # Without this a predictor cannot read the file: setup_entities leaves
    # label_seq_id unset, and an input PDB with no SEQRES leaves every
    # entity's full_sequence empty, so no _entity_poly_seq is written and
    # aligning the sequence to the polymer fails.
    st.setup_entities()
    st.assign_subchains(force=True)
    st.assign_label_seq_id(force=True)
    for ch in model:
        poly = ch.get_polymer()
        ent = st.get_entity_of(poly)
        if ent is not None and not ent.full_sequence:
            ent.full_sequence = [r.name for r in poly]

    st.name = name or out_path.stem
    doc = st.make_mmcif_document()
    doc.write_file(str(out_path))
    return out_path


def target_template_dir(pdb_path: str | Path, pdb_chain: str,
                        label: str, out_dir: str | Path) -> Path:
    """Write one target chain as a one-CIF directory, ready to hand to a
    predictor as `templates: {<label>: <dir>}`. Returns the directory."""
    out_dir = Path(out_dir) / f"target_{label}"
    cif = out_dir / f"target_{label}.cif"
    if not cif.exists():
        write_chains_as_cif(pdb_path, [pdb_chain], cif, name=f"target_{label}")
    return out_dir
