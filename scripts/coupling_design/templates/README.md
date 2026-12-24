# Prediction templates

Structure templates handed to the predictor, one directory per chain. The
chain labels they are keyed to in `predict.options.templates` are
**positional**: `A` is the designed chain, `B` the first target.

| Directory | Chain | Contents | Source |
|---|---|---|---|
| `lov2/` | A | `fold_lov2_template_hit_2_chains_a.cif`, 144 aa | **PDB [4WF0](https://www.rcsb.org/structure/4WF0)** — *Avena sativa* phototropin-1 LOV2. Public domain (PDB data is CC0), so it ships here. |

## Why there is no template for the target

The target chain is present in the input PDB by construction — carrying it
through the design is the premise of the pipeline — so its template is
written from `input_pdb` at predict time, into
`runs/<run_id>/round<n>/templates/`. Nothing to ship and nothing to keep in
sync, and it is correct for whatever system the config points at rather
than only for the worked example.

Setting a template for the target chain explicitly in the config overrides
that.

## Why the inserted domain is not derived the same way

It could not be: chain C of `structures/cxcr4_lov2_minibinder.pdb` is a
147-residue model of AsLOV2 carrying three duplicated residues
(`FVVITD` for `FVITD`, `ASDSSFLQ` for `ASDSFLQ`, `RNCCRFL` for `RNCRFL`).
4WF0 is the 144-residue crystal structure, which is what you want a
predictor to fold against.

## Using your own

One directory per chain, any number of CIFs in it; the predictor does its
own alignment, so a template need not match the chain's length.

```yaml
predict:
  options:
    templates:
      A: templates/my_domain     # relative to the project root
```
