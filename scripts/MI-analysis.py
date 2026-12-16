#!/usr/bin/env python3
"""Calculate residue-pair mutual information for independent MD replicas.

Run from the directory containing file.pdb and run1/ through run5/. Each run
must contain trajectory.xtc with the same atom order as the shared topology.
Each run writes MI-matrix.csv for all pairs and MI-value.txt for the selected
pair, in nats. Repeating a run replaces its two output files.

For sensor–responder coupling, select the last residue of the LOV2 Jα helix
and the first residue of the switchable element in the responder.

Examples from examples/04-mutual-information/1-2191/
    python ../../../scripts/MI-analysis.py
    python ../../../scripts/MI-analysis.py --residues 178 179 run1 run3
"""

import argparse
import warnings
from pathlib import Path

import MDAnalysis as mda
import numpy as np
import pandas as pd
from sklearn.metrics import mutual_info_score
from tqdm import tqdm


def distance_traces(
    protein: mda.AtomGroup, ca_atoms: mda.AtomGroup, start_frame: int
) -> np.ndarray:
    """Measure each Cα distance to the instantaneous protein center of mass."""
    frames = protein.universe.trajectory[start_frame:]
    if len(frames) == 0:
        raise ValueError(f"No frames remain after skipping {start_frame} frames.")

    distances = np.empty((len(frames), len(ca_atoms)))
    for i, _ in enumerate(tqdm(frames, desc="Cα distances", unit="frame")):
        center = protein.center_of_mass()
        distances[i] = [np.linalg.norm(pos - center) for pos in ca_atoms.positions]

    if not np.isfinite(distances).all():
        raise ValueError("Non-finite distances. Check atom masses and coordinates.")
    return distances


def discretize(trace: np.ndarray, n_bins: int) -> np.ndarray:
    """Bin one residue's distances over its observed range in this replica."""
    edges = np.histogram_bin_edges(trace, bins=n_bins)
    # The original analysis included the upper edge in digitize, so the
    # maximum of a nonconstant trace receives a separate label (n_bins).
    return np.digitize(trace, edges) - 1


def mi_matrix(distances: np.ndarray, n_bins: int) -> np.ndarray:
    """Compute the symmetric MI matrix in nats, including the diagonal."""
    traces = [discretize(trace, n_bins) for trace in distances.T]
    n = len(traces)
    matrix = np.empty((n, n))
    for i in tqdm(range(n), desc="Mutual information", unit="residue"):
        for j in range(i, n):
            matrix[i, j] = matrix[j, i] = mutual_info_score(traces[i], traces[j])
    return matrix


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "runs",
        type=Path,
        nargs="*",
        default=[Path(f"run{i}") for i in range(1, 6)],
        help="Run directories to process (default: run1 through run5).",
    )
    parser.add_argument(
        "--residues",
        type=int,
        nargs=2,
        default=(178, 179),
        metavar=("I", "J"),
        help="PDB residue numbers for MI-value.txt (default for 1-2191: 178 179).",
    )
    parser.add_argument(
        "--start-frame",
        type=int,
        default=500,
        help="First frame to include, counting from zero (default: 500).",
    )
    parser.add_argument(
        "--bins",
        type=int,
        default=15,
        help="Histogram bins per residue (default: 15). The maximum has its own label.",
    )
    args = parser.parse_args()
    if args.start_frame < 0 or args.bins < 1:
        parser.error("--start-frame must be nonnegative and --bins must be positive.")

    return args


def main() -> None:
    args = parse_args()
    topology = Path("file.pdb")
    trajectories = [run / "trajectory.xtc" for run in args.runs]
    for path in [topology, *trajectories]:
        if not path.is_file():
            raise SystemExit(f"Missing input file: {path}")

    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            message="Element information is missing, elements attribute will not be populated",
            category=UserWarning,
            module=r"^MDAnalysis\.topology\.PDBParser$",
        )
        universe = mda.Universe(str(topology))

    protein = universe.select_atoms("protein")
    ca_atoms = protein.select_atoms("name CA")
    resids = ca_atoms.resids
    if len(resids) == 0:
        raise SystemExit("No protein Cα atoms found in file.pdb.")
    if len(np.unique(resids)) != len(resids):
        raise SystemExit(
            "Cα residue numbers must be unique. Check chains and alternate locations."
        )
    for resid in args.residues:
        if resid not in resids:
            raise SystemExit(
                f"No protein Cα atom found for residue {resid} in file.pdb."
            )

    first, second = args.residues
    for path in trajectories:
        run = path.parent
        print(f"Processing {path}", flush=True)
        try:
            universe.load_new(str(path))
            with universe.trajectory:
                distances = distance_traces(protein, ca_atoms, args.start_frame)
            scores = mi_matrix(distances, args.bins)
            table = pd.DataFrame(scores, index=resids, columns=resids)
            value = table.at[first, second]
            table.to_csv(run / "MI-matrix.csv")
            (run / "MI-value.txt").write_text(str(value), encoding="utf-8")
        except (OSError, ValueError) as exc:
            raise SystemExit(f"{run}: {exc}") from exc
        print(f"{run}: MI({first}, {second}) = {value} nats", flush=True)


if __name__ == "__main__":
    main()
