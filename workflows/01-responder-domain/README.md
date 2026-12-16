[Overview](../../README.md) / Design step 1

# De novo design of the responder domain

Our approach comprises three main design steps (**Fig. 1b**).

**Step 1: De novo design of the responder domain.** We first explore sequence-structure space to generate globular scaffolds that stably adopt a defined conformation, in which the functional epitope is either occluded (a closed, inactive state, as in the caged systems) or exposed (an active state, as in the minibinder systems). To enable subsequent sensor-driven conformational switching, we focus on scaffolds containing at least one potentially switchable structural element with a solvent-exposed terminus, allowing its connection to the sensor domain.

## Starting structure

In the first case, the study selected a previously designed α/β scaffold (PDB **2MR6**), with a C-terminal helix packs against a β-sheet core in the closed state. Its position allows insertion of the sensor domain in the loop connecting the core and the helix of the scaffold. Responder domains bearing a C-terminal α-helical switchable element are ideally suited for caging functional linear epitopes.

In the second case, we sought to expand the functional repertoire of our platform by designing proteins whose binding activity is inhibited, rather than enhanced, with light. To this end, the study selected a *de novo* designed miniprotein binder targeting the G-protein-coupled receptor CXCR4 (Muratspahić, E., Feldman, D., Kim, D.E. et al. De novo design of miniproteins targeting GPCRs. Nature 656, 1044–1053 (2026)). Compared to the first case, the responder domain is now intrinsically functional, and the sensor-driven conformational change is expected to disrupt its structure, and therefore its activity.

| Stage | Procedure reported in the manuscript | Result |
| --- | --- | --- |
| Select the topology | Identify a folded core and a switchable element with an accessible terminus. | A scaffold with a docked C-terminal helix |
| Prepare the ensemble | Idealize and relax each conformer with Rosetta. | Energy-evaluated models of the closed state |
| Select the reference | Compare Rosetta energies across the ensemble. | Conformer 4, the lowest-energy relaxed model in the study |

## Example and interpretation

The **Closed** sequence in [Table S1](../../docs/constructs.md#responders) identifies the responder. The selected relaxed structure supplies the closed reference for modeling. Its conformer number is meaningful within the original NMR ensemble. A deposited coordinate file alone does not capture the Rosetta preparation.

The closed and open states refer to the position of the responder helix relative to its core. Dark and illuminated refer to the photosensor’s experimental conditions. The uncoupled responder can be studied on its own.

## What a reproducible example needs

The original ensemble or its accession and model order, the Rosetta preparation protocol and version, the score table and the selected relaxed structure. These files will allow a comparison of the selected model with the study reference.

**Manuscript guide** · Figure 1b, Figure 2a–g, Extended Data Figure 1a, Figures S1–S2 and Table S1. See Methods, *Design of responder α/β scaffold structures with an undocked C-terminal helix*.

## Choose the next step

- [Model the open state and design multi-state responders](../02-multistate-responders/README.md) to tune the intrinsic conformational equilibrium.
- [Design the sensor–responder junction](../03-sensor-responder-coupling/README.md) to couple a selected single-state responder directly to LOV2.
