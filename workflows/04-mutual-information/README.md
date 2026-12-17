[Overview](../../README.md) / Analysis supporting design step 3

# Mutual information analysis of sensor–responder allosteric coupling (α)

...adjust and avoid redundancy...
**Step 3: Design of the allosterically coupled sensor-responder assembly**. Finally, we design the connection between the sensor and responder domains to enable stimulus-dependent control of responder conformations. To this end, we de novo design junctions connecting the sensor to the switchable elements of the responder scaffold. These junctions, which can range from a few residues to folded mini-domains, are generated through iterative cycles of deep learning-based backbone and sequence design.

Their properties, including length and structural rigidity, are tuned to modulate the strength of interdomain allosteric coupling: greater rigidity generally promotes stronger coupling, whereas increased flexibility can attenuate it. We evaluate the resulting coupling using mutual information (MI) analyses of physics-based simulations (Methods) and use these insights to guide iterative optimization. Ultimately, sensor-responder coupling determines how effectively a stimulus shifts the population of molecules between functional conformational states, thereby controlling the magnitude of stimulus-induced changes in responder activity.

For each equilibrium molecular dynamics (MD) replica, the study estimates **α from one entry of a residue-by-residue mutual information matrix**. The selected residues are the last residue of the LOV2 Jα helix and the first residue of the responder’s switchable element. This pair provides a proxy for interdomain coupling.

## Inputs and software

The analysis uses an equilibrium trajectory with matching topology and a construct-specific residue map. Steered MD trajectories serve a different purpose in [open-state modeling](../02-multistate-responders/README.md).

| Task | Tools and conditions reported in Methods |
| --- | --- |
| Prepare and simulate the system | CHARMM-GUI, GROMACS 2020.5, CHARMM36m for proteins, TIP3P water, 298 K, 1 bar and a 2 fs integration step |
| Sample the dynamics | Five independent 500 ns production runs per system |
| Extract residue time series | MDAnalysis |
| Estimate pairwise MI | scikit-learn, using `mutual_info_score` |

The simulation software describes how the authors generated trajectories. The analysis script will establish the environment needed to process existing trajectories.

## From a trajectory to α

1. **Select frames per replica.** Discard the first 50 ns (500 frames) of each 500 ns run. The analysis covers the remaining 450 ns (4,500 frames) at the study’s sampling interval.
2. **Measure fluctuations.** For each residue and retained frame, measure the Euclidean distance between its Cα atom and the instantaneous center of mass of the protein.
3. **Discretize each series.** Divide that residue’s observed distance range into 15 equal-width bins.
4. **Compute pairwise MI.** Use the resulting bin assignments for each residue pair to obtain a symmetric matrix for that replica.
5. **Read the junction pair.** Extract the entry for the two residues defined above. Report the mean and standard deviation of these values across independent replicas.

Resolve both residues for each construct. Linker length and topology numbering can change their indices. The study’s frame counts also depend on the sampling interval and on whether the trajectory has already been trimmed.

## Read the output

| Level | Scientific result | Check |
| --- | --- | --- |
| One trajectory | A symmetric MI matrix | Its row and column labels follow the same residue order. |
| One replica | One estimate of α | It equals the matrix entry for the documented Jα and responder residues. |
| One construct | Mean α ± SD across replicas | Each independent replica contributes one value. |

The matrix describes statistical dependence. The MI value alone does not identify a directional signaling path. Figure S13 describes a separate structural distance estimate.

## Proposed example

**Closed-LOV2 with linker #5** is identifiable in [Table S2](../../docs/constructs.md#lov2-fusions) and Figure 3d. A short trajectory excerpt could test the calculation against a reference result for those exact frames. Reproducing the reported construct-level estimate requires the full analyzed windows across replicas. Figure S7 shows root mean square fluctuations (RMSF), a different observable.

The script, file formats, residue indices, treatment of trimmed inputs, standard-deviation convention and reference output still need verification. No numerical benchmark has been inferred from the figure.

**Manuscript guide** · Figure 3c–e, Extended Data Figure 3 and Tables S2–S5. See Methods, *Equilibrium molecular dynamics (MD) simulations* and *Mutual information (MI) analysis of sensor-responder allosteric coupling (α)*.

[Return to junction design](../03-sensor-responder-coupling/README.md) · [Browse the construct index](../../docs/constructs.md)
