#!/bin/bash
# Pilot: a screen end to end -> ranked Boltz-2 predictions.
#   sbatch slurm/pilot.sbatch
#
# No --partition here: set SBATCH_PARTITION in env.sh and `source env.sh`
# before submitting, so your cluster's partition names stay out of the repo.
#
# --cpus-per-task 8 is not cosmetic. Where a cluster caps memory per CPU
# (MaxMemPerCPU), --mem is validated against cpus x cap, so a large --mem
# on one CPU is rejected at SUBMIT time. 8 CPUs covers --mem=46000 under a
# ~5900 MB/CPU cap; adjust both together for your site.
#SBATCH -J coupling-pilot
#SBATCH --output=logs/pilot-%j.out
#SBATCH --time 1:00:00
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task 8
#SBATCH --mem=46000
#SBATCH --gres=gpu:1

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/..}"
mkdir -p logs

CONFIG="${1:-configs/pilot.yaml}"

# Machine-specific paths (checkpoints, caches) live here, not in the
# committed configs. See scripts/env.example.sh.
if [ -f env.sh ]; then
  set -a; . ./env.sh; set +a
fi

# coupling runs in the rfd3 env and shells into `boltz` via `conda run`.
CONDA_BIN="$(dirname "$(command -v conda)")"
eval "$("$CONDA_BIN/conda" shell.bash hook)"
conda activate rfd3

if ! command -v coupling >/dev/null; then
  echo "coupling not installed in env 'rfd3'. Run:  conda run -n rfd3 pip install -e ." >&2
  exit 1
fi

echo "=== doctor ==="
coupling -c "$CONFIG" doctor

echo "=== run (generate -> design -> validate -> predict -> filter) ==="
coupling -c "$CONFIG" --executor local run

echo "=== export ==="
NAME="$(basename "$CONFIG" .yaml)"
# binder only -- the sequences you would actually order
coupling -c "$CONFIG" export --out "designs_${NAME}.fasta"
# binder:target -- paired form, what gets fed to a predictor
coupling -c "$CONFIG" export --out "designs_${NAME}_complex.fasta" --complex

echo "=== status ==="
coupling -c "$CONFIG" status
