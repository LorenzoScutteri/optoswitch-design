[Overview](../../README.md) / Design step 3

# De novo design sensor–responder coupling

**Step 3: Design of the allosterically coupled sensor-responder assembly**. Finally, we design the connection between the sensor and responder domains to enable stimulus-dependent control of responder conformations. To this end, we de novo design junctions connecting the sensor to the switchable elements of the responder scaffold. These junctions, which can range from a few residues to folded mini-domains, are generated through iterative cycles of deep learning-based backbone and sequence design.

## *De novo* design of junction regions for LOV2 sensor-responder fusion α/β proteins with switchable C-terminal helix (step 1 or step 2 --> step 3)

Light-responsive protein switches can be designed by coupling the LOV2 sensor domain with either a [single-state](../01-responder-domain/README.md) or a [multi-state](../02-multistate-responders/README.md) responder.

1. **LOV2 grafting.** To LOV2 sensor domain is grafted into the responder domain at the junction connecting the scaffold core (residues 1-110) and the switchable element (residues 111-130).
2. **Junction design.** Series of linker variants were designed to enhance signal transmission from the LOV2 Jα helix to the switchable element, while preserving the integrity of the responder’s initial conformation. The strength of allosteric regulation depends on the structural coupling between sensor and responder domains, which can be modulated by adjusting linker length, rigidity, and secondary structure. To optimize coupling, we explored multiple strategies by varying linker lengths and/or de novo designing residues within positions −2 to +2 at the sensor-responder junction.
3. **Ranking.** Sequence design was performed with ProteinMPNN, generating 1000 variants that were ranked according to amino acid frequency distributions and the predicted helical propensity of the linker region computed using HHpred85. Structural models of the LOV2 sensor-responder fusions were then predicted using AlphaFold 3, and linker confidence (pLDDT) values were used to evaluate structural reliability. To estimate linker rigidity, we analyzed the structural similarity among the top five AlphaFold models as an indirect measure of conformational variability. Increased linker rigidity was inferred to promote stronger domain coupling, whereas higher flexibility indicated weaker coupling.
4. **Evaluate allosteric coupling (α).** To quantify the strength of allosteric coupling (α) between the sensor and the responder domains, we computed the [mutual information (MI)](../04-mutual-information/README.md) between per-residue Cα fluctuation time series extracted from the equilibrium MD trajectories.

## *De novo design* of light-switchable miniprotein antagonists targeting CXCR4 (merge step 1 + step 3)

The *de novo* design of light-switchable miniprotein antagonists targeting CXCR4 illustrates another route through merged Steps 1 & 3 of the design framework. To overcome the constraints of relying exclusively on pre-existing loops for sensor insertion, we extended our framework to enable de novo design of the entire sensor-responder junction. Specifically, we sought to rebuild the minibinder scaffold around LOV2, integrating the photosensor directly with the binding motifs to establish light-dependent regulation. This approach enabled the geometry of the sensor-responder coupling to be encoded from first principles and allowed us to explore alternative structural solutions to identify favorable modes of allosteric coupling.

1. **Preserving binding hotspots at the interface.** Structural analysis of the dCX1_001-CXCR4 interface identified key contacts mediating antagonism. Accordingly, we preserved the minibinder binding interface (residues M1-E19, V33-K51, V62-N74), while truncating non-essential regions to enable *de novo* redesign.
2. ***De novo* LOV2-dCX1 junction design.** To further increase conformational diversity and explore novel coupling modes, we pursued three independent design modalities: (Class 1) LOV2 insertion in the first gap; (Class 2) LOV2 insertion in the second gap; and (Class 3) topology re-shuffling of the minibinder, in which V33 becomes the new N-terminus and LOV2 is inserted in the gap between E19 and V62. For each class, the position and orientation of LOV2 relative to the minibinder hotspots were optimized through extensive exploration of alternative sensor placements and junction geometries during initial design iterations. This optimization aimed to balance two competing requirements: sufficient conformational freedom to explore diverse sensor-responder geometries, and sufficient structural rigidity at the junction to avoid excessive flexibility and weak interdomain coupling.For each input specification, 4000 backbone designs were generated using RFdiffusion3 motif scaffolding. Sequence design was performed using ProteinMPNN. All sequences were predicted using Boltz-2, and cross-validated using AlphaFold 3 in multimer mode with CXCR4.
3. **Ranking**. Designs were filtered and ranked using predicted confidence (pLDDT), interface RMSD (CXCR4-aligned, computed on minibinder binding residues), monomer RMSD (to assess fold stability in the absence of CXCR4), and secondary structure content of the de novo junction regions to exclude excessive disorder or structural plasticity.
4. **Iterative refinement**. The top 200 designs were then manually inspected to remove structures with potential membrane clashes or redundant architectures. Finally, iterative refinement was performed over three rounds of ProteinMPNN redesign (8 sequences per model) followed by structure prediction with AlphaFold 3 and Boltz-2. In each round, scores improved and models increasingly satisfied the selection criteria. A priori in silico thresholds were defined as pLDDT > 90, interface RMSD < 1 Å, monomer RMSD < 1 Å, and disordered secondary structure content in de novo junctions < 20%.

[Design pipeline](../../scripts/coupling_design/README.md) · [Worked configuration](../../scripts/coupling_design/configs/cxcr4_lov2.yaml)

Steps 1-4 above are implemented by `coupling_design`, which drives
RFdiffusion3, ProteinMPNN and Boltz-2/AlphaFold 3 from a single
configuration file and records every design in append-only manifests keyed
by design ID. The preserved hotspots (M1-E19, V33-K51, V62-N74) and the
three insertion classes are written as motif-scaffolding contigs, one line
each, as `ins1`, `ins2` and `ins3` in the configuration. After sequence
design a motif gate re-reads the hotspot sequences from the input
structure and fails the run if any was overwritten.

[Previous · Multi-state responders](../02-multistate-responders/README.md) · [Analysis · Mutual information](../04-mutual-information/README.md)
