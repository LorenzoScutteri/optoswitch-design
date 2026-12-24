# Machine-specific paths for coupling_design. Copy to env.sh and edit:
#
#   cp scripts/env.example.sh env.sh && $EDITOR env.sh
#   source env.sh
#
# env.sh is gitignored, so your directory layout never reaches the repo.
# slurm/pilot.sbatch sources it automatically when it is present.
#
# `coupling doctor` reports an unset variable as a literal ${NAME}, so a
# missing one is obvious and costs you seconds rather than an allocation.

# SLURM partition to submit to. SLURM reads SBATCH_PARTITION natively, so
# the sbatch scripts carry no partition of their own. Source this file
# BEFORE submitting -- #SBATCH directives are read at submit time.
export SBATCH_PARTITION="gpu"

# RFdiffusion3 checkpoint (~2.7 GB), from: foundry install rfd3 -d <dir>
export COUPLING_RFD3_CKPT="/path/to/checkpoints/rfd3_latest.ckpt"

# Boltz-2 weight cache. Created on first run; needs ~6 GB.
export COUPLING_BOLTZ_CACHE="/path/to/boltz/cache"

# SolubleMPNN checkpoint. Only needed if it is NOT in the default
# ~/.foundry/checkpoints/solublempnn_v_48_020.pt
# export COUPLING_MPNN_CKPT="/path/to/solublempnn_v_48_020.pt"

# AlphaFold3 checkout. Only needed for predict.engine: af3.
# export COUPLING_AF3_DIR="/path/to/alphafold3"
