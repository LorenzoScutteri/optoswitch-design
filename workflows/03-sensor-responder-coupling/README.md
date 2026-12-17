[Overview](../../README.md) / Design step 3

# De novo design sensor–responder coupling

**Step 3: Design of the allosterically coupled sensor-responder assembly**. Finally, we design the connection between the sensor and responder domains to enable stimulus-dependent control of responder conformations. To this end, we de novo design junctions connecting the sensor to the switchable elements of the responder scaffold. These junctions, which can range from a few residues to folded mini-domains, are generated through iterative cycles of deep learning-based backbone and sequence design.

## Design and evaluate the junction

The starting models combine LOV2 with either a [single-state](../01-responder-domain/README.md) or a [multi-state](../02-multistate-responders/README.md) responder. The authors evaluated both the placement of the sensor and the junction leading from Jα to the switchable element.

1. **Vary the junction.** The study varied linker length, redesigned positions −2 to +2 at the junction, or combined both changes. ProteinMPNN generated 1,000 variants in the reported design calculation.
2. **Rank sequences.** The authors considered amino acid frequency distributions and the helical propensity predicted by HHpred.
3. **Compare fusion models.** AlphaFold 3 provided structural predictions. Linker pLDDT indicated model confidence. Structural similarity across the five leading models served as an indirect measure of rigidity. The authors excluded designs that substantially perturbed the intended responder conformation in the dark.
4. **Evaluate coupling.** The authors estimated α for representative constructs using [mutual information from equilibrium MD](../04-mutual-information/README.md). That estimate informed further junction design.

Extended Data Figure 1e illustrates one helical-linker design. The four-alanine intermediate belongs to that example. The other junctions vary in length and sequence.

## Compare the linker series

| Responder | Fusion designs | Sequence source | Coupling comparison |
| --- | --- | --- | --- |
| Closed | No linker and linkers #1–#5 | Table S2 | Figure 3c–d |
| Open | No linker and linkers #1–#4 | Table S3 | Extended Data Figure 3a |
| Switch #1 | No linker and linkers #1–#3 | Table S4 | Extended Data Figure 3b |
| Switch #3 | No linker and linkers #1–#3 | Table S5 | Extended Data Figure 3c |

For a first comparison, follow **Closed-LOV2 with linker #5** from [Table S2](../../docs/constructs.md#lov2-fusions) to Figure 3d. The x-axis reports coupling from MI. The y-axis reports the experimentally measured dark-to-light fluorescence ratio. Structural confidence, estimated rigidity and MI each answer a different question.

## Joint design

The CXCR4 minibinder illustrates another route. In Strategy 2, the authors combined Steps 1 and 3 by rebuilding the scaffold around LOV2 while preserving the binding motifs. This case bypasses multi-state design. It is described separately in Figure 5, Extended Data Figures 9–10, Figures S11–S12 and Table S8. The α/β workflow above describes the C-terminal helix system only.

## What a reproducible example needs

A starting fusion model, the residue map at each junction, designable positions, configuration files, selected sequences, structural predictions and a record of ranking and manual decisions. A selected fusion must be prepared for equilibrium MD before its coupling can be estimated.

**Manuscript guide** · Figure 3, Extended Data Figures 1d–e and 3, Figures S4–S7 and Tables S2–S5. See Methods on junction design for LOV2 sensor–responder fusions.

[Previous · Multi-state responders](../02-multistate-responders/README.md) · [Analysis · Mutual information](../04-mutual-information/README.md)
