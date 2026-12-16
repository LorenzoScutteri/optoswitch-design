# De novo Design of Dynamic Multi-domain Proteins with Programmable Allosteric Communication

In these light-regulated proteins, the LOV2 photosensor controls a distant switchable element in a *de novo* designed responder. We independently tune the energy difference between responder conformations (**ΔE**) and the strength of sensor–responder coupling (**α**).

[Design guides](#design-guides) · [MI analysis](workflows/04-mutual-information/README.md) · [Construct index](docs/constructs.md) · [Citation](#citation)

[![Figure 1b. A single-state responder can proceed directly to sensor coupling or undergo multi-state design first. Linker design tunes communication between LOV2 and the switchable element.](docs/figures/figure-1b.webp)](docs/figures/figure-1b.webp)

*Figure 1b. The two routes to a light-regulated responder. Select the figure to view it at full resolution.*

> **Documentation preview.** The four guides describe the methods and results reported in the manuscript. This draft contains no executable scripts, simulation files or tested installation commands.

## Design guides

| Component | Scientific question | Result |
| --- | --- | --- |
| [1 · Responder domain](workflows/01-responder-domain/README.md) | Which part of the scaffold can move while the core stays folded? | A single-state reference structure |
| [2 · Multi-state responders](workflows/02-multistate-responders/README.md) | Which sequences accommodate both docked and undocked conformations? | Models of both states and their energy difference, ΔE |
| [3 · Sensor–responder coupling](workflows/03-sensor-responder-coupling/README.md) | How does the LOV2 junction connect the sensor to the switchable element? | Fusion models with alternative linkers |
| [Analysis · Mutual information](workflows/04-mutual-information/README.md) | How strongly are fluctuations at the two junction residues statistically linked? | An estimate of α for each replica and a summary across replicas |

**Choose a route.** For a single-state responder, proceed from Step 1 to Step 3. To tune intrinsic switchability first, include Step 2. Mutual information (MI) analysis of equilibrium molecular dynamics trajectories informs linker selection in Step 3.

## Follow a design through the paper

The [construct index](docs/constructs.md) connects the designs in Supplementary Tables S1–S5 to the two comparisons in Figure 3.

- **Hold the responder fixed.** Compare Closed-LOV2 without a linker and with linkers #1–#5. Figure 3d relates the calculated coupling to the measured dark-to-light fluorescence ratio.
- **Compare responders at matched coupling.** Figure 3e compares Closed, Open, Switch #1 and Switch #3 at α = 0.5. We estimated the fluorescence ratios from each linker series by regression.

The guides focus on the α/β responder with a switchable C-terminal helix. [The minibinder example](workflows/03-sensor-responder-coupling/README.md#joint-design) illustrates how the same framework can combine scaffold and junction design.

## Citation

L. Scutteri *et al.* **De Novo Design of Dynamic Multi-Domain Proteins with Programmable Allosteric Communication.** Submitted manuscript.

## Acknowledgements

L. Scutteri and S. Zhang developed the computational framework. L. Scutteri designed the switches and performed the molecular dynamics simulations and MI analysis. We thank the Barth and Rahi labs, the EPFL Protein Production and Structure Core Facility and the EPFL BioImaging & Optics Core Facility.

## License

This draft does not include a license. Third-party software and model parameters have separate terms of use.
