[Overview](../../README.md) / Design step 2

# De novo design of multi-state responders

**Step 2: Engineering conformational switchability**. In this step, we fine-tune interactions between the switchable structural elements and the responder core to convert initially stable scaffolds into dynamic systems capable of undergoing conformational transitions. The goal is to establish an energetic balance that allows the switchable elements to rearrange while preserving the overall integrity of the responder scaffold. To identify sequences capable of adopting alternative conformations, we first computationally generate ensembles of structural states in which the functional epitope is exposed, occluded or disrupted. This is achieved by combining steered molecular dynamics (MD) simulations with deep learning-based backbone generation. We then identify sequences compatible with both conformations through a combination of deep learning-based and physics-based multi-state sequence design. By tuning the strength of interactions between the switchable elements and the responder core, we modulate the energetic landscape of the transition and thereby control the intrinsic switchability of the responder.

## Open state design

We first investigated whether a *de novo* designed responder domain with an α/β topology could be engineered to support two distinct conformational states of its C-terminal helix: a closed state (state 1) and an open state (state 2).

1. **Generating a structural model in the open state.** To generate an open state from the closed state conformation, we employed steered molecular dynamics (MD) simulations, applying a pulling force along a reaction coordinate perpendicular to the C-terminal helix, while fixing the protein core as an anchor. Representative frames in which the C-terminal helix was displaced, yet the scaffold remained folded, were extracted from the simulation trajectory.
2. **Preserving the integrity of the responder core.** To preserve the integrity of the core structure from any disruptions potentially introduced by the pulling force, we aligned the open and closed state structures, and grafted the C-terminal helix (residues 112-130) from the open conformation back onto the closed state core structure (residues 1-109). The region linking the helix to the core (residues 110-111) was redesigned using RosettaRemodel.
3. **Sequence design in the open state.** To generate structural diversity around the open state conformation and ensure designability, we generated 10 structures using the partial diffusion mode of RFdiffusion3 and performed subsequent sequence design using ProteinMPNN, yielding 1000 sequences in total which were refolded with ColabFold in single sequence mode and ranked based on the AlphaFold2 confidence metric (pLDDT), and the top-scoring design representing the open state was selected for experimental characterization and for multi-state design calculations.

## Multi-state design

Exploring sequences spanning a broad range of helix-core interaction strengths, quantified by the conformational energy difference between the two states (ΔE), would increase the likelihood of identifying dynamic switches. This strategy would also allow us to establish whether the conformational equilibrium of the responder domain could be rationally tuned before coupling it to the light-driven sensor, which would subsequently control the transition between closed and open states.

To generate sequences switching between closed and open states, we focused on residues at the interface between the scaffold core and the switchable element in the closed state to identify mutations aimed at minimizing the energy difference (∆E) and enable reversible switching between the two states. To this end, we applied a Rosetta-based multi-state design protocol, combining atomistic modeling with a genetic algorithm to optimize amino acid sequences across multiple conformations. The following fitness function was employed, where M1 represents the initial energy of the model in the open state and M2 represents the initial energy of the model in the closed state: 
 
<img width="948" height="72" alt="image" src="https://github.com/user-attachments/assets/ffbb1ce3-a4a6-4b26-9ecf-6dd07f179387" />

## Evaluate sequences in both states

Firstly, the propensity of the designed sequences to fold into the closed or open state can be evaluated through deep-learning guided structure prediction methods, such as AlphaFold 3.

To compute the energy difference (∆E) between the two states, we threaded the designed sequences back onto both closed and open state structures using Rosetta CoupledMoves, followed by model relaxation.

| Quantity | Interpretation |
| --- | --- |
| Multi-state fitness | Objective used during sequence search, defined in the multi-state design Methods |
| ΔE | Energy difference between the relaxed state models, reported in Rosetta energy units (REU) |
| sfCherry2 complementation | Experimental readout of relative state populations, shown alongside ΔE in Figure 2i |

## Example and interpretation

[Table S1](../../docs/constructs.md#responders) lists Closed, Open and Switch #1–#9. **Switch #1 and Switch #3** also appear in the LOV2 linker series. For either switch, a complete computational comparison would include both state models, each state’s energy and the reported ΔE. Figure 3b depicts the magnitude of ΔE. The original scoring code is needed to confirm the subtraction order for signed values.

## What a reproducible example needs

The starting coordinates, steered MD inputs and selected frame, grafting and remodeling files, model and sequence design settings, both state templates and the original scoring protocol. The study totals above describe the full search. Example sizes and settings remain to be verified with the original scripts.

**Manuscript guide** · Figures 1b and 2, Extended Data Figures 1a–c and 2, Figures S1–S3 and Table S1. See Methods on open-state scaffold design, steered MD and multi-state design.

[Previous · Responder domain](../01-responder-domain/README.md) · [Next · Sensor–responder coupling](../03-sensor-responder-coupling/README.md)
