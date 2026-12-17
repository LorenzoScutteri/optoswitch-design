[Overview](../../README.md) / Analysis supporting design step 3

# Mutual information analysis of sensor–responder allosteric coupling (α)

The strength of sensor-responder allosteric coupling (α) determines the magnitude of the stimulus-regulated activity of the responder domain. The *de novo* designed junctions connecting sensor and responder domains, which can range from a few residues to folded mini-domains, are generated through iterative cycles of deep learning-based backbone and sequence design. Their properties, including length and structural rigidity, are tuned to modulate the strength of interdomain allosteric coupling: greater rigidity generally promotes stronger coupling, whereas increased flexibility can attenuate it.

To quantify the strength of allosteric coupling (α) between the sensor and the responder domains, we computed the mutual information (MI) between per-residue Cα fluctuation time series extracted from the equilibrium MD trajectories, and use these insights to guide iterative optimization. Ultimately, sensor-responder coupling determines how effectively a stimulus shifts the population of molecules between functional conformational states, thereby controlling the magnitude of stimulus-induced changes in responder activity.

1. **Equilibrium molecular dynamics (MD) simulations**. Systems were prepared with CHARMM-GUI and simulations were performed with GROMACS 2020.5, using the CHARMM36m all-atom force field for proteins and the TIP3P water model. Following constrained equilibration, five independent 500 ns production runs were performed for each system, giving a cumulative sampling of 2.5 µs per construct.
2. **Select frames per replica.** Discard the first 50 ns (500 frames) of each 500 ns run. The analysis covers the remaining 450 ns (4,500 frames) at the study’s sampling interval.
3. **Measure fluctuations.** Trajectories were parsed with MDAnalysis, and for each residue i and frame t we defined a scalar observable d_i(t) as the Euclidean distance between its Cα atom and the instantaneous centre of mass of the protein.
4. **Compute pairwise MI.** Each time series was discretized into 15 equal-width bins spanning its observed range, and MI was calculated for each residue pair from the resulting joint and marginal bin frequencies using the mutual_info_score function of the scikit-learn Python package, yielding a symmetric residue-by-residue MI matrix per trajectory.
5. **Sensor-responder interdomain coupling (α).** The sensor-responder interdomain coupling (α) was then measured as the MI between the last residue of the Jα helix of the LOV2 sensor domain and the first residue of the switchable element of the responder domain, computed independently for each 500 ns replica; reported values are means across replicas ± SD.

## Proposed example

**LOV2-dCX1 strategy-2 design 1-2191**

[Return to junction design](../03-sensor-responder-coupling/README.md)
