"""Unit tests that need no GPU and no model weights."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from coupling_design.contigs import fixed_atoms_from_contigs, motif_tokens, segments
from coupling_design.io.fasta import parse_mpnn_fasta, split_chains
from coupling_design.manifest import Table
from coupling_design.residues import compact, expand_ranges
from coupling_design.stages.generate import fixed_residues_for, target_lengths_for


class Skip(Exception):
    """Reference data for this test is not on this machine."""


def _data(env_var: str, *parts: str) -> Path:
    """A path under a reference-data root given by an environment variable.

    These are large private campaign outputs, not something the repo can
    ship, so the tests that use them are SKIPPED rather than silently
    passed when the data is absent -- a green run must not mean "did
    nothing". Point the variables at your own copies to enable them; see
    scripts/env.example.sh.
    """
    root = os.environ.get(env_var)
    if not root:
        raise Skip(f"{env_var} not set")
    p = Path(root).joinpath(*parts)
    if not p.exists():
        raise Skip(f"{p} not found")
    return p

CONTIG = "A1-19,5-30,C406-545,1-10,A33-51,4-20,A62-74,/0,B75-250"


def test_contig_motifs():
    assert motif_tokens(CONTIG) == ["A1-19", "C406-545", "A33-51", "A62-74", "B75-250"]
    assert len(segments(CONTIG)) == 2          # binder+LOV2, then target


def test_contig_alt_break_syntax():
    # 'A62-74/0 B75-250' must not drop the target chain
    assert "B75-250" in motif_tokens("A1-19,5-30,A62-74/0 B75-250")


def test_fixed_atoms_autoderive():
    got = fixed_atoms_from_contigs([CONTIG])
    assert got == ["A1-19", "C406-545", "A33-51", "A62-74", "B75-250"]


def test_range_roundtrip():
    labels = expand_ranges(["A1-19", "B1-176"])
    assert len(labels) == 195
    assert expand_ranges(compact(labels)) == labels


def test_split_chains():
    seq = "M" * 278 + "K" * 176
    chains = split_chains(seq, [176])
    assert [len(c) for c in chains] == [278, 176]


def test_table_append_is_idempotent(tmp_path):
    t = Table(tmp_path / "t.jsonl", "id")
    rows = [{"id": "a"}, {"id": "b"}]
    assert t.append_new(rows) == 2
    assert t.append_new(rows) == 0             # re-running a stage is safe
    assert len(list(t)) == 2


def test_fixed_residues_against_real_rfd3_output():
    """Guards the mapping that every downstream stage depends on."""
    p = _data("COUPLING_TEST_DATA_FOUNDRY", "scale1_2",
              "input1_quick_test_input1_1096_model_0.json")
    data = json.loads(p.read_text())
    fixed = fixed_residues_for(data)
    assert len(fixed) == 367                   # 191 motif + 176 target
    assert target_lengths_for(data, ["B"]) == [176]


def test_parse_real_mpnn_fasta():
    p = _data("COUPLING_TEST_DATA_FOUNDRY", "mpnn_results_scale1",
              "input1_quick_test_input1_0_model_0.cif.fa")
    recs = parse_mpnn_fasta(p)
    assert len(recs) == 8
    assert len(recs[0]["sequence"]) == 454
    assert recs[0]["recovery"] == 0.3563




def test_boltz_parser_on_real_output():
    root = _data("COUPLING_TEST_DATA_BOLTZ",
                 "boltz_results_post_1refinement_batch1_multimer")
    from coupling_design.predictors.boltz2 import Boltz2Predictor
    preds = Boltz2Predictor().parse_outputs(root, {})
    assert len(preds) == 463                      # matches the input FASTA
    assert all(p.structure and Path(p.structure).exists() for p in preds)
    assert all(p.iptm is not None for p in preds)


def test_af3_parser_skips_per_sample_dirs():
    """AF3 writes a summary inside every seed-N_sample-M/ too; counting those
    would duplicate each complex six times."""
    root = _data("COUPLING_TEST_DATA_AF3",
                 "post_2refinement_batch1_multimer_output")
    from coupling_design.predictors.af3 import AF3Predictor
    preds = AF3Predictor().parse_outputs(root, {})
    assert len(preds) == 462
    assert len({p.seq_id for p in preds}) == len(preds)
    assert all(p.structure and Path(p.structure).exists() for p in preds)


def test_boltz_writes_valid_inputs(tmp_path):
    import yaml as _yaml
    from coupling_design.predictors.base import ComplexRecord
    from coupling_design.predictors.boltz2 import Boltz2Predictor
    rec = ComplexRecord(seq_id="d1/odd:name", chains=["MKV", "AAA"])
    Boltz2Predictor().write_inputs([rec], tmp_path / "in", tmp_path / "msa", {})
    files = list((tmp_path / "in").glob("*.yaml"))
    assert len(files) == 1                        # unsafe chars sanitised
    doc = _yaml.safe_load(files[0].read_text())
    assert [s["protein"]["id"] for s in doc["sequences"]] == ["A", "B"]
    assert len(list((tmp_path / "msa").glob("*.a3m"))) == 2


def test_af3_writes_valid_inputs(tmp_path):
    from coupling_design.predictors.af3 import AF3Predictor
    from coupling_design.predictors.base import ComplexRecord
    rec = ComplexRecord(seq_id="d1", chains=["MKV", "AAA"])
    AF3Predictor().write_inputs([rec], tmp_path, {"seeds": [42]})
    doc = json.loads((tmp_path / "d1.json").read_text())
    assert doc["modelSeeds"] == [42]
    assert doc["sequences"][0]["protein"]["unpairedMsa"].startswith(">101")


def test_template_paths_resolve_from_any_cwd():
    """Templates ship in the repo and the configs name them relative to the
    project root, so they must not depend on the process's cwd."""
    import os
    from coupling_design.config import Config

    root = Path(__file__).resolve().parents[1]
    cwd = os.getcwd()
    try:
        os.chdir(root.parent)                     # anywhere but the root
        cfg = Config.load(root / "configs" / "pilot.yaml")
    finally:
        os.chdir(cwd)

    tmpl = cfg.predict.options["templates"]
    # only the inserted domain ships; the target's is derived at predict time
    assert set(tmpl) == {"A"}, tmpl
    for chain, path in tmpl.items():
        p = Path(path)
        assert p.is_absolute(), f"chain {chain} not resolved: {path}"
        assert p.is_dir(), f"chain {chain} missing: {path}"
        assert list(p.glob("*.cif")), f"chain {chain} has no CIF: {path}"


def test_boltz_writes_a_template_per_chain(tmp_path):
    """A template directory per chain must reach the Boltz YAML, or the
    target is folded from sequence alone and iptm is meaningless."""
    import yaml as _yaml
    from coupling_design.predictors.boltz2 import Boltz2Predictor
    from coupling_design.predictors.base import ComplexRecord

    root = Path(__file__).resolve().parents[1]
    a_dir = root / "templates" / "lov2"
    b_dir = tmp_path / "target_B"
    b_dir.mkdir()
    (b_dir / "target_B.cif").write_text("data_x\n")

    rec = ComplexRecord(seq_id="d1", chains=["MKV", "AAA"])
    Boltz2Predictor().write_inputs([rec], tmp_path / "in", tmp_path / "msa",
                                   {"templates": {"A": str(a_dir),
                                                  "B": str(b_dir)}})
    doc = _yaml.safe_load((tmp_path / "in" / "d1.yaml").read_text())

    chains = [t["chains"][0] for t in doc["templates"]]
    assert chains == ["A", "B"], chains
    assert all(Path(t["cif"]).exists() for t in doc["templates"])


def test_target_template_is_written_from_the_input_pdb(tmp_path):
    """The target template is derived, not shipped: it must come out with
    the target's own sequence, so it works for any system."""
    from coupling_design.io.cif import target_template_dir
    from coupling_design.io.pdbseq import residue_map

    root = Path(__file__).resolve().parents[1]
    pdb = root / "structures" / "cxcr4_lov2_minibinder.pdb"

    d = target_template_dir(pdb, "B", "B", tmp_path)
    cifs = list(Path(d).glob("*.cif"))
    assert len(cifs) == 1, cifs
    text = cifs[0].read_text()

    # the records a predictor needs: without these it cannot align
    assert "_entity_poly_seq" in text, "no full sequence written"
    assert "_atom_site." in text

    # same residues as chain B of the input, and nothing from A or C
    want = [v for k, v in residue_map(pdb).items() if k.startswith("B")]
    n_ca = sum(1 for ln in text.splitlines()
               if ln.startswith("ATOM") and ln.split()[3] == "CA")
    assert n_ca == len(want) == 176, (n_ca, len(want))


def test_target_template_is_added_only_when_not_configured(tmp_path):
    """An explicit template in the config must win over the derived one."""
    from coupling_design.config import Config
    from coupling_design.stages import predict as predict_stage

    root = Path(__file__).resolve().parents[1]
    cfg = Config.load(root / "configs" / "pilot.yaml")
    cfg.workdir = tmp_path

    opts = predict_stage.options_with_target_templates(cfg, 0)
    assert "lov2" in opts["templates"]["A"], "shipped domain template lost"
    assert Path(opts["templates"]["B"]).is_dir(), "target template not derived"

    cfg.predict.options["templates"] = {"B": "/somewhere/mine"}
    opts = predict_stage.options_with_target_templates(cfg, 0)
    assert opts["templates"]["B"] == "/somewhere/mine"


if __name__ == "__main__":
    # Runnable without pytest: `python tests/test_pipeline.py`
    import inspect
    import tempfile
    import traceback

    fns = [(n, f) for n, f in sorted(globals().items())
           if n.startswith("test_") and callable(f)]
    failed = skipped = 0
    with tempfile.TemporaryDirectory() as td:
        for name, fn in fns:
            try:
                if "tmp_path" in inspect.signature(fn).parameters:
                    sub = Path(td) / name
                    sub.mkdir(parents=True, exist_ok=True)
                    fn(sub)
                else:
                    fn()
                print(f"  PASS  {name}")
            except Skip as e:
                skipped += 1
                print(f"  SKIP  {name}  ({e})")
            except Exception:
                failed += 1
                print(f"  FAIL  {name}")
                traceback.print_exc()
    passed = len(fns) - failed - skipped
    tail = f", {skipped} skipped (reference data not present)" if skipped else ""
    print(f"\n{passed}/{len(fns) - skipped} passed{tail}")
    raise SystemExit(1 if failed else 0)
