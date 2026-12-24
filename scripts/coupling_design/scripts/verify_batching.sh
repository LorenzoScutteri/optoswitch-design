#!/bin/bash
# Verify the central performance claim: one MPNN process for N structures
# beats N processes. Run this on a GPU node.
#
#   sbatch --gres=gpu:1 --wrap "bash scripts/verify_batching.sh <dir-of-designs> 20"
#
# <dir-of-designs> is an RFD3 output directory containing *.cif.gz + *.json.
set -euo pipefail

DESIGNS="${1:?usage: verify_batching.sh <rfd3_output_dir> [n_structures]}"
N="${2:-20}"
CKPT="${CKPT:-$HOME/.foundry/checkpoints/solublempnn_v_48_020.pt}"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

python3 - "$DESIGNS" "$N" "$CKPT" "$WORK" <<'PY'
import json, glob, os, sys
designs, n, ckpt, work = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
cifs = sorted(glob.glob(os.path.join(designs, "*.cif.gz")))[:n]
if not cifs:
    raise SystemExit(f"no *.cif.gz in {designs}")
inputs = []
for c in cifs:
    d = json.load(open(c.replace(".cif.gz", ".json")))
    im, spec = d["diffused_index_map"], d["specification"]
    want = []
    for rng, mode in (spec.get("select_fixed_atoms") or {}).items():
        if mode == "ALL":
            ch, (a, b) = rng[0], rng[1:].split("-")
            want += [f"{ch}{i}" for i in range(int(a), int(b) + 1)]
    fixed = sorted({im[r] for r in want if r in im}, key=lambda x: (x[0], int(x[1:])))
    inputs.append({"structure_path": c, "name": os.path.basename(c)[:-7],
                   "seed": 1, "batch_size": 4, "number_of_batches": 1,
                   "fixed_residues": fixed, "temperature": 0.1})
base = {"model_type": "protein_mpnn", "checkpoint_path": ckpt,
        "is_legacy_weights": True, "write_fasta": True, "write_structures": False}
json.dump({**base, "out_directory": f"{work}/batched", "inputs": inputs},
          open(f"{work}/batched.json", "w"), indent=1)
json.dump([{**base, "out_directory": f"{work}/serial", "inputs": [i]} for i in inputs],
          open(f"{work}/serial.json", "w"), indent=1)
print(f"prepared {len(inputs)} structures, {len(inputs[0]['fixed_residues'])} fixed residues each")
PY

mkdir -p "$WORK/batched" "$WORK/serial"

echo "=== A: ONE process, $N structures ==="
t0=$(date +%s); mpnn --config_json "$WORK/batched.json" >"$WORK/batched.log" 2>&1; t1=$(date +%s)
BATCHED=$((t1 - t0)); echo "    ${BATCHED}s  ($(ls "$WORK/batched"/*.fa 2>/dev/null | wc -l) fasta files)"

echo "=== B: $N processes, one structure each ==="
t0=$(date +%s)
python3 - "$WORK" <<'PY'
import json, subprocess, sys
work = sys.argv[1]
for i, cfg in enumerate(json.load(open(f"{work}/serial.json"))):
    p = f"{work}/serial_{i}.json"
    json.dump(cfg, open(p, "w"))
    subprocess.run(["mpnn", "--config_json", p],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
PY
t1=$(date +%s); SERIAL=$((t1 - t0)); echo "    ${SERIAL}s  ($(ls "$WORK/serial"/*.fa 2>/dev/null | wc -l) fasta files)"

echo
echo "=== result ==="
echo "  batched: ${BATCHED}s    serial: ${SERIAL}s"
if [ "$BATCHED" -gt 0 ]; then
  echo "  speedup: $(python3 -c "print(f'{$SERIAL/$BATCHED:.1f}x')")"
fi
echo "  (identical sequence counts means batching changed nothing but speed)"
