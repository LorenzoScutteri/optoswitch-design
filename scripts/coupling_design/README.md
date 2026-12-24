# coupling_design

Insert a domain into a binder while keeping its target present, design
sequences for it, and rank them by predicted complex structure. One PDB in,
designed sequences and predicted complexes out.

```
one PDB ──► RFD3 ──► ProteinMPNN ──► motif gate ──► Boltz-2/AF3 ──► filter ──► FASTA
          backbones    sequences     (hard fail)    predictions       │
                           ▲                                          │
                           └──────────────── refine ◄─────────────────┘
```

Built for making a **light-controlled CXCR4 minibinder** — grafting the
*Avena sativa* phototropin-1 LOV2 photoswitch into a CXCR4 minibinder — but
nothing about the construct is hardcoded. The worked example is
`configs/cxcr4_lov2.yaml`; swap the PDB and contigs for your own system.

Everything is driven by one YAML config. Prediction is optional: with
`predict.engine: none` the pipeline is complete and ends at sequences.

**New here?** Work through sections 1–5 in order. A first run should be the
pilot (`configs/pilot.yaml`): 12 backbones → 24 sequences → 24 predictions,
about 15 minutes on one L40S, before you commit real GPU hours.

---

# Setting up

## 1. Install the tools it drives

This repo contains **no models and no weights**. It drives three external
tools, which live in three *separate* conda environments:

| Environment | Provides | Used by |
|---|---|---|
| `rfd3` | `rfd3`, `mpnn` | generate, design |
| `boltz` | `boltz` | predict (boltz2) |
| `af3` | python + `run_af3.py` | predict (af3), optional |

`coupling` wraps each stage in `conda run -n <env>`, so one process drives
all three. The mapping lives in the config:

```yaml
environments:
  models: {conda: rfd3}
  boltz2: {conda: boltz}
  af3:    {conda: af3, cwd: /path/to/alphafold3}
```

Delete a block to use whatever environment `coupling` itself runs in.

Versions this was developed against: `rc-foundry` 0.1.11 (Python 3.12),
`boltz` 2.2.0 (Python 3.12), AlphaFold3 (Python 3.11).

### 1.1 `rfd3` — RFdiffusion3 and ProteinMPNN

Both CLIs come from [foundry](https://github.com/RosettaCommons/foundry),
published as `rc-foundry`. It needs **Python ≥ 3.12**:

```bash
conda create -n rfd3 python=3.12 -y
conda activate rfd3
pip install "rc-foundry[all]"      # provides the rfd3, mpnn and foundry CLIs
```

Then fetch the checkpoints with foundry's own installer. `foundry
list-available` shows all of them; this pipeline needs two:

```bash
# SolubleMPNN, ~7 MB -> ~/.foundry/checkpoints/solublempnn_v_48_020.pt
foundry install solublempnn

# RFdiffusion3, ~2.7 GB. Put it on scratch/work, not in $HOME:
foundry install rfd3 --checkpoint-dir /path/to/checkpoints

foundry list-installed             # verify
```

The default search path is `~/.foundry/checkpoints`, plus anything listed
in `$FOUNDRY_CHECKPOINT_DIRS`.

### 1.2 `boltz` — Boltz-2

```bash
conda create -n boltz python=3.12 -y
conda activate boltz
pip install boltz
boltz predict --help               # confirms the install
```

Boltz **downloads its own weights on first use** into whatever cache
directory it is given — about 6 GB (`boltz2_conf.ckpt`, `boltz2_aff.ckpt`,
`mols.tar`). Its own default is `~/.boltz` (or `$BOLTZ_CACHE`); `coupling`
passes `predict.options.cache` through as `--cache` instead, so point that
at a directory with space and let the first run populate it.

On a cluster whose compute nodes have no outbound network, do that first
download from a login node.

### 1.3 `af3` — AlphaFold3 (optional)

Only needed for `predict.engine: af3`. Boltz-2 is the default and needs
none of this.

```bash
git clone https://github.com/google-deepmind/alphafold3
```

Follow that repository's own installation instructions for its
environment; `run/run_af3.py` is the entry point `coupling` calls.

> **AF3 model weights are not freely redistributable.** They must be
> requested from Google, under their terms, and placed in the AF3 repo
> yourself. `doctor` checks that the runner is reachable but cannot obtain
> weights for you.

## 2. Install coupling_design itself

`coupling` runs inside the **`rfd3`** environment, because that is where
the `rfd3` and `mpnn` binaries live. It shells out to the other
environments itself, so you only install into this one.

```bash
git clone <this repo> && cd coupling_design
conda run -n rfd3 pip install -e .
```

Adds one package; its only dependencies are `pyyaml` and `gemmi` (used to
write the target's prediction template).

> **CLI shape:** `-c <config>` is a **global** option and goes *before* the
> subcommand. `coupling -c configs/pilot.yaml doctor` works;
> `coupling doctor -c ...` does not.

## 3. Point it at your paths

The committed configs carry **no machine-specific paths** — they read them
from environment variables, so nobody's directory layout ships with the
repo. Copy the example and fill it in once:

```bash
cp scripts/env.example.sh env.sh
$EDITOR env.sh
source env.sh
```

`env.sh` is gitignored, and `slurm/pilot.sbatch` sources it automatically
when it is present.

| Variable | Points at | Needed |
|---|---|---|
| `COUPLING_RFD3_CKPT` | `rfd3_latest.ckpt` from 1.1 | always |
| `COUPLING_BOLTZ_CACHE` | the Boltz cache directory from 1.2 | always |
| `COUPLING_MPNN_CKPT` | `solublempnn_v_48_020.pt` from 1.1 | only if not in `~/.foundry/checkpoints/` |
| `COUPLING_AF3_DIR` | the AlphaFold3 checkout from 1.3 | AF3 only |
| `SBATCH_PARTITION` | your cluster's GPU partition | SLURM |

An unset variable is left in place as a literal, so `doctor` names it:

```
  [FAIL] rfd3 checkpoint    missing: ${COUPLING_RFD3_CKPT}
```

Environment **names** (`rfd3`, `boltz`, `af3`) are still written in the
config under `environments:` — edit those if yours differ. Prediction
templates need no paths of yours; see [Templates](#templates).

---

# Running it

## 4. Preflight — always do this first

```bash
conda activate rfd3
source env.sh
coupling -c configs/pilot.yaml doctor
```

Takes seconds. **Exits non-zero if anything required is missing**, so it is
safe to branch on in a script. It checks the input PDB, that every motif
named in the contigs actually exists in that PDB, all three conda
environments, both checkpoints, the Boltz cache, SLURM and write
permissions.

Expected on a login node — this is a **pass**:

```
  [ok  ] rfd3 (env=rfd3)    .../envs/rfd3/bin/rfd3
  [ok  ] mpnn (env=rfd3)    .../envs/rfd3/bin/mpnn
  [ok  ] rfd3 checkpoint    .../checkpoints/rfd3_latest.ckpt (2 GiB)
  [ok  ] mpnn checkpoint    ~/.foundry/checkpoints/solublempnn_v_48_020.pt
  [ok  ] boltz (env=boltz)  .../envs/boltz/bin/boltz
  [ok  ] boltz cache        /path/to/boltz/cache (2 ckpt)
  [warn] gpu                no GPU visible here -- submit to a GPU node
  [ok  ] slurm              sbatch available

all required checks passed
```

The `gpu` line is a **warning, not an error**. Login nodes have no GPU;
that is what the job submission below is for.

## 5. Run the pilot

```bash
sbatch slurm/pilot.sbatch
```

That script runs `doctor`, then every stage, then exports a FASTA, then
prints status. Watch it:

```bash
squeue -u "$USER" -n coupling-pilot
tail -f logs/pilot-<jobid>.out
```

Or run stages by hand, resuming at any point — every stage is idempotent:

```bash
coupling -c configs/pilot.yaml generate    # RFD3 backbones
coupling -c configs/pilot.yaml design      # MPNN sequences
coupling -c configs/pilot.yaml validate    # motif gate (hard fail)
coupling -c configs/pilot.yaml predict     # Boltz-2 / AF3
coupling -c configs/pilot.yaml filter      # rank and select
coupling -c configs/pilot.yaml export --out designs.fasta
coupling -c configs/pilot.yaml status
```

On SLURM add `--executor slurm`, or use the templates in `slurm/`.

### Adapting the sbatch flags to your cluster

The scripts in `slurm/` request one GPU; the resource requests in them are
defaults to edit for your site. Two things commonly differ, and both
reject a job *at submit time* rather than at run time, so you find out in
seconds:

- **Partition.** The scripts name none. Set `SBATCH_PARTITION` in `env.sh`
  and source it before submitting. Many clusters have no default partition
  and reject a job that does not name one. This pipeline is not
  compute-bound, so the fastest card available is usually a waste of
  budget.
- **Wall time.** Defaults can be as short as a few minutes, so `--time` is
  always explicit here. Raise it for the production config.

Check your site's limits with `scontrol show partition` and
`sacctmgr show qos`.

## 6. Read the output

```bash
coupling -c configs/pilot.yaml status
```

| Path | What it is |
|---|---|
| `runs/pilot/round0/backbones/` | RFD3 backbones |
| `runs/pilot/designs.jsonl` | one row per backbone, with fixed-residue ranges |
| `runs/pilot/sequences.jsonl` | one row per MPNN sequence |
| `runs/pilot/predictions.jsonl` | **every** prediction + iptm / plddt scores |
| `runs/pilot/selected.jsonl` | what survived the filter, ranked |
| `designs_pilot.fasta` | **final designed sequences** (binder only) |
| `designs_pilot_complex.fasta` | same, paired as `binder:target` |

The manifests are append-only JSONL keyed by `design_id`, so re-running a
stage is idempotent and resumes rather than redoing or overwriting work.

```bash
python3 -c "
import json
r=[json.loads(l) for l in open('runs/pilot/predictions.jsonl')]
s=sorted((x.get('iptm') or 0) for x in r)
print('n       ', len(s))
print('iptm min', round(s[0],3), 'median', round(s[len(s)//2],3), 'max', round(s[-1],3))
print('>= 0.8  ', sum(v>=0.8 for v in s))
"
```

`configs/pilot.yaml` sets `min_iptm: 0.0` on purpose, so the pilot ranks
instead of gating and you always get output. Real thresholds live in
`configs/cxcr4_lov2.yaml`.

## 7. Scale up

Once the pilot produces a FASTA, switch config — nothing else changes:

```bash
sbatch slurm/pilot.sbatch configs/cxcr4_lov2.yaml
```

`configs/cxcr4_lov2.yaml` is the real thing: 4000 designs × 3 topologies
and real thresholds (`iptm >= 0.8`, `complex_iplddt >= 0.8`). **Raise
`--time` well past 1 hour** and consider splitting stages across jobs
(`slurm/generate.sbatch`, `slurm/design.sbatch`) rather than one long
allocation.

Measured rates on L40S:

| Stage | Rate |
|---|---|
| RFD3 | ~21 s / design at `diffusion_batch_size=1` |
| Boltz-2 | ~5–9 s / prediction |

`configs/cxcr4_lov2.yaml` uses `diffusion_batch_size: 8`, which should beat
21 s/design substantially; `scripts/verify_batching.sh` measures it.

---

# Reference

## Configuring your own system

```yaml
run_id: my_run
input_pdb: structures/complex.pdb

target_chains: [B]        # held fixed and carried through; sets the ':' break

topologies:               # one contig per insertion point you want to try
  ins1: "A1-19,5-30,C406-545,1-10,A33-51,4-20,A62-74,/0,B75-250"

generate: {n_designs: 4000, diffusion_batch_size: 8}
design:   {seqs_per_backbone: 4, temperature: 0.1}
predict:  {engine: boltz2}   # none | boltz2 | af3
```

`fixed_atoms` is derived from the contigs automatically — every token
naming input residues is fixed. Override it only to fix less.

Config errors are caught before any GPU time is spent, including the easy
mistake of leaving the target out of a contig.

## Templates

Prediction templates are **required for meaningful scores**, not an
optimisation. Without one the target folds from sequence alone, and since
`iptm` scores the interface between two chains, a misfolded target makes
every score meaningless.

```yaml
predict:
  options:
    templates:
      A: templates/lov2     # the inserted domain
```

One directory of CIFs per chain, relative to the project root. The
target's own template is written from `input_pdb` automatically, so only
the inserted domain needs configuring. See
[`templates/README.md`](templates/README.md) for what ships and where it
came from.

## Structure prediction

Both predictors are implemented and their output parsers are tested
against real campaign results.

```yaml
predict:
  engine: boltz2
  options:
    cache: "${COUPLING_BOLTZ_CACHE}"
    templates: {A: templates/lov2}
    use_msa: false        # de novo designs: a real MSA buys nothing
```

| | Boltz-2 | AlphaFold3 |
|---|---|---|
| Input written | one YAML + a3m per complex | one JSON per complex |
| Invoked as | `boltz predict <in> --out_dir <out> --cache <cache>` | `python run_af3.py --input_dir <in> --output_dir <out>` |
| Metrics read | `iptm`, `ptm`, `complex_plddt`, `complex_iplddt`, `confidence_score` | `iptm`, `ptm`, `ranking_score`, `actifptm` |
| Structure | `predictions/<name>/<name>_model_0.cif` | `<name>/<name>_model.cif` |
| Screening default | `iptm >= 0.8`, `complex_iplddt >= 0.8` | `iptm >= 0.7` |

AF3 needs `options.runner` pointing at `run_af3.py`.

Two details worth knowing, both learned from real output:

- **AF3 writes a `_summary_confidences.json` inside every
  `seed-N_sample-M/` subdirectory as well as at the top level.** Collecting
  all of them duplicates each complex six times. The parser skips sample
  directories and keeps only the ranked top-level result.
- Sequence IDs become filenames, so characters like `:` and `/` are
  sanitised; the manifest keeps the mapping back to the real `seq_id`.

Adding a third predictor means one class with a `predict()` method — see
`predictors/base.py`.

## How it is laid out

| Path | What |
|---|---|
| `src/coupling_design/config.py` | YAML config + validation |
| `src/coupling_design/contigs.py` | contig parsing, motif extraction |
| `src/coupling_design/manifest.py` | JSONL provenance tables |
| `src/coupling_design/stages/` | generate, design, validate, predict, filter, refine |
| `src/coupling_design/predictors/` | pluggable structure predictors |
| `runs/<run_id>/` | all outputs; `designs.jsonl`, `sequences.jsonl` |

## Two design decisions worth knowing

**Nothing is looked up by filename.** Every stage reads facts from the
manifest by `design_id`. The resolved fixed-residue set is written once, at
generation time, and inherited through refinement.

This matters because RFD3 names outputs from the input JSON's key, so two
sweeps of the same topology produce byte-identical filenames with
*different* contigs. Any later stage that recovered a design's metadata by
parsing its name could silently pick the wrong index map, fix the wrong
residues, and design over the motif. The motif gate (`coupling validate`)
is the backstop: it reads the motif sequences out of the input PDB and
fails the run if any designed sequence lost them. It is a hard gate, not a
report — if it fails, the fixed-residue mapping is wrong and every sequence
downstream is worthless.

**MPNN runs one process for thousands of structures.** Its CLI takes a
single structure, but the JSON config underneath carries an `inputs` list
and the engine loads the checkpoint once, then iterates. Measured on the
original run, one process per structure cost **9.8 s/structure — 10.4 h for
3832 structures**, nearly all of it interpreter start-up and checkpoint
loading. `design.chunk_size` controls how many structures go into each
process.

> Measure the speedup on your own hardware with:
>
> ```bash
> sbatch --gres=gpu:1 --time 1:00:00 \
>        --wrap "bash scripts/verify_batching.sh <rfd3_out_dir> 20"
> ```

Similarly `generate.diffusion_batch_size` defaults to 8, not 1; RFD3
batches diffusion on the GPU, and `diffusion_batch_size=1` gives that up.

## Tests

No GPU and no weights needed:

```bash
python3 tests/test_pipeline.py     # or: pytest tests/
```

Tests that check the parsers against real campaign outputs are skipped
unless `COUPLING_TEST_DATA_*` point at them, and the runner reports those
skips rather than counting them as passes.
