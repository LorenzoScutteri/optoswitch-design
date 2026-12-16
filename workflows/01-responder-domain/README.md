[Overview](../../README.md) / Design step 1

# De novo design of the responder domain

A responder needs a structural element that can move while the rest of the protein stays folded. In the α/β example, a C-terminal helix packs against a β-sheet core in the closed state. Its position allows insertion of a photosensor between the core and the helix, while leaving the C-terminus available for functionalization.

## Starting structure

The study selected a previously designed α/β scaffold (reference 79). Figure S2a identifies the closed-state structure as PDB **2MR6**. The computational starting point was its ensemble of 20 NMR conformers.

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
