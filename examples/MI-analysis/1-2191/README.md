# Mutual information for LOV2 minibinder 1-2191

This example reproduces the sensor–minibinder coupling estimate for **1-2191** in Extended Data Figure 10. Figure 5f shows the structural model and Figure 6 reports the functional measurements. The example includes the shared topology, five equilibrium trajectories and the original per-replica results.

[Analysis script](../../../scripts/MI-analysis.py) · [Python dependencies](../../../scripts/requirements-mi.txt) · [Reference outputs](expected/)

## Run the example

Start at the repository root in a dedicated Python 3.12 environment. The requirements file lists the versions used to test this example. You can use the supplied trajectories directly.

```bash
python -m pip install -r scripts/requirements-mi.txt
cd examples/04-mutual-information/1-2191
python ../../../scripts/MI-analysis.py
```

To check a single replica first, run the following command from this example directory. The residue numbers shown are also the defaults for this design.

```bash
python ../../../scripts/MI-analysis.py --residues 178 179 run1
```

Each run writes `MI-matrix.csv` and `MI-value.txt` beside its trajectory. Repeating the command replaces those two files. The supplied results under [expected/](expected/) stay unchanged.

## Compare the results

Each matrix has 246 rows and 246 columns labeled by PDB residue number. The scalar in `MI-value.txt` is the entry at row **178**, column **179**. Compare values numerically because the last few decimal places can vary across environments.

| Replica | MI (nats) | Reference files |
| --- | ---: | --- |
| run1 | 1.101466 | [Value](expected/run1/MI-value.txt) · [Matrix](expected/run1/MI-matrix.csv) |
| run2 | 1.150624 | [Value](expected/run2/MI-value.txt) · [Matrix](expected/run2/MI-matrix.csv) |
| run3 | 1.081179 | [Value](expected/run3/MI-value.txt) · [Matrix](expected/run3/MI-matrix.csv) |
| run4 | 1.124650 | [Value](expected/run4/MI-value.txt) · [Matrix](expected/run4/MI-matrix.csv) |
| run5 | 1.114302 | [Value](expected/run5/MI-value.txt) · [Matrix](expected/run5/MI-matrix.csv) |

The five independent estimates give **α = 1.114444 ± 0.025924 nats** (mean ± sample SD, *n* = 5). The mean rounds to 1.11 as reported in the manuscript. The script processes each replica independently. To calculate this summary from the newly generated files, run the following from the example directory after all five runs finish.

```bash
python -c "from pathlib import Path; from statistics import mean, stdev; x = [float(Path(f'run{i}/MI-value.txt').read_text()) for i in range(1, 6)]; print(f'Mean {mean(x):.6f}, sample SD {stdev(x):.6f} nats')"
```

## Input conventions

- **Residues.** [file.pdb](file.pdb) contains 4,024 atoms and 246 residues. Its sequence matches positions 4–249 of the 1-2191 sequence in Supplementary Table S8. Glu178 and Ile179 in the PDB correspond to Glu181 and Ile182 in the table. The script uses the PDB numbering.
- **Frames.** Each `run*/trajectory.xtc` contains 5,001 saved frames, from 0 to 500 ns inclusive at 100 ps intervals. Skipping frames 0–499 leaves frames 500–5,000, or 4,501 samples spanning 50–500 ns. Both endpoints are included.
- **Distance and binning.** The analysis measures each Cα atom’s distance from the instantaneous protein center of mass. It uses 15 equal-width histogram bins per trace and passes all edges to `numpy.digitize`. This preserves the original calculation, including a separate label for values equal to a nonconstant trace’s maximum.
