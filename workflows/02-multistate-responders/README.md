[Overview](../../README.md) / Design step 2

# De novo design of multi-state responders

The Closed and Open reference sequences each favor a different conformation. Multi-state design seeks a **single sequence compatible with both**. The target is a tunable balance between helix docking and release while the responder core remains folded.

## Build an open-state reference

Start from the [relaxed closed-state scaffold](../01-responder-domain/README.md). Figure 1b places open-state modeling at the start of the multi-state route. Extended Data Figure 1a–b shows the same preparation alongside scaffold selection.

1. **Displace the helix.** In steered molecular dynamics, the authors anchored the core and pulled perpendicular to the helix axis. They selected frames with a displaced helix and a folded core. The reported simulations lasted 10 ns, with a pulling rate of 0.8 nm/ns and a spring constant of 1,000 kJ mol⁻¹ nm⁻².
2. **Restore the core.** After alignment, the authors grafted the displaced segment (112–130) onto the closed-state core (1–109) and rebuilt residues 110–111 with RosettaRemodel. These positions use the scaffold numbering in Methods.
3. **Diversify and evaluate.** RFdiffusion partial diffusion produced 10 backbone models. ProteinMPNN generated 1,000 sequences in total. The authors used ColabFold in single-sequence mode and ranked the AlphaFold2 predictions by pLDDT to select an open-state design.

The selected model is one representative of the flexible open-state ensemble. A high-confidence prediction alone does not establish switching between states.

## Evaluate sequences in both states

The authors used a Rosetta-based genetic algorithm to explore substitutions at the helix–core interface. They threaded each candidate onto both reference states with Rosetta CoupledMoves, relaxed the models and evaluated the energies.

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
