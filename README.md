# *De novo* Design of Dynamic Multi-domain Proteins with Programmable Allosteric Communication

We set out to develop a general computational framework for designing multi-domain dynamic protein switches, in which a stimulus-sensing domain allosterically regulates a responder domain through long-range intramolecular conformational changes. Our design strategy was guided by three key goals. First, to enable functional regulation over long distances, we sought to quantitatively program the propagation of conformational changes between independently switchable sensor and responder domains. Second, to establish the generality of our approach, we aimed to de novo design responder scaffolds with diverse switchable elements and topologies. Third, to encode a broad range of stimulus-regulated protein functions, we sought to engineer conformational transitions that selectively expose, occlude or disrupt functional epitopes.

To achieve this versatility, our approach decomposes an allosteric sensor-responder protein switch into three independently engineerable components, corresponding to the three main design steps described below (**Fig. 1b**): the responder fold and its function, the energetic landscape governing transitions between functional states, and the interdomain region mediating allosteric communication between the sensor and responder domains. This modularity enables the design of multi-domain switches with diverse architectures, functions and mechanisms of allosteric regulation.

[Design guides](#design-guides) · [Citation](#citation)

[![Figure 1b. A single-state responder can proceed directly to sensor coupling or undergo multi-state design first. Linker design tunes communication between LOV2 and the switchable element.](/figure-1b.webp)](/figure-1b.webp)

*Figure 1b. Deep learning-guided de novo design of dynamic multi-domain protein switches.*

*1) De novo design of the responder domain single-state structure. 2) Starting from the single-state responder domain, de novo design of multi-state responders that undergo controlled conformational switching between distinct states. 3) De novo design of sensor-responder coupling to enable allosteric control of responder conformational switching, combining deep learning-guided junction design and Mutual Information (MI) analysis to select regions that precisely modulate coupling between sensor and responder domains. Together, the intrinsic conformational stability of the selected responder domain and the strength of sensor-responder allosteric coupling (α) jointly determine the magnitude of the stimulus-regulated activity.*


> **Documentation preview.** The four guides describe the methods and results reported in the manuscript.

## Design guides

| Component | Scientific question | Result |
| --- | --- | --- |
| [1 · Responder domain](workflows/01-responder-domain/README.md) | Which target protein do you want to engineer into a protein switch? | Explore sequence-structure space to generate globular scaffolds that stably adopt a defined conformation |
| [2 · Multi-state responders](workflows/02-multistate-responders/README.md) | Do you need intristinc conformational switchability in the responder domain? | Dynamic variants of the responder domain capable of undergoing conformational transitions |
| [3 · Sensor–responder coupling](workflows/03-sensor-responder-coupling/README.md) | How does stimulus-sensing trigger the intended switching dynamics? | *De novo* design of sensor-responder coupling to enable stimulus-dependent control of responder conformations |
| [Mutual information (MI) Analysis](workflows/04-mutual-information/README.md) | Can we tune the allosteric communication from sensor to responder? | The interdomain allosteric coupling can be tuned to control stimulus-dependent switching dynamics |

**Choose a design route.** These initial scaffolds provide the structural foundation for two subsequent design routes: engineering sensor coupling directly (**Step 3**), or first introducing intrinsic conformational switchability into the responder (**Step 2**) before establishing sensor coupling (**Step 3**). As described below, the choice between these routes depends on the topology and intrinsic conformational stability of the responder scaffold and its functional epitope, allowing programmable control of protein function across diverse responder domains.

Together, these three steps provide a modular strategy for designing multi-domain protein switches in which responder conformational dynamics and sensor-responder allosteric coupling can be independently engineered to achieve programmable control of protein function. When sequential design does not yield optimal control, Steps 1 and 3 can instead be merged to co-design the responder scaffold and sensor junction, maximizing allosteric communication between the domains.

## Citation

L. Scutteri *et al.* **De Novo Design of Dynamic Multi-Domain Proteins with Programmable Allosteric Communication.** Submitted manuscript.

## Acknowledgements

L. Scutteri and S. Zhang developed the computational framework. L. Scutteri designed the switches and performed the molecular dynamics simulations and MI analysis. We thank the Barth and Rahi labs, the EPFL Protein Production and Structure Core Facility and the EPFL BioImaging & Optics Core Facility.

## License

This draft does not include a license. Third-party software and model parameters have separate terms of use.
