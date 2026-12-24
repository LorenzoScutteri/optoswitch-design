#!/bin/bash
# Set SBATCH_PARTITION in env.sh and source it before submitting.
#SBATCH -J coupling-generate
#SBATCH --output=logs/generate-%j.out
#SBATCH --time 2-00:00:00
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task 8
#SBATCH --mem=32000
#SBATCH --gres=gpu:1

eval "$(mamba shell hook --shell bash)"
mamba activate rfd3

coupling -c "${1:-configs/cxcr4_lov2.yaml}" generate --round "${2:-0}"
