# Card sorter CAD

A small two-bin trading card sorter (Grand Archive first). Plan: see the "Card sorter MVP plan" doc in the Claude project.

## CAD workflow

The machine is modelled in code with [CadQuery](https://cadquery.readthedocs.io/). Each design version lives in its own folder here (`v0_1` is the original stop-and-shoot layout, kept unchanged for reference). Edit the PARAMETERS block at the top of a version's `card_sorter.py` and rebuild.

```bash
cd cad
make setup                 # once: install CadQuery + matplotlib
make cad                   # build v0_1: STEP, wireframe sheet, shaded renders, design checks
make cad MODEL=v0_2        # build another version
make check                 # design-rule checks only
```

Outputs go to `<version>/out/` (git-ignored):

- `card_sorter.step`: open in Fusion (free personal use), Onshape or FreeCAD to rotate and measure.
- `card_sorter_wireframe.png`: labelled drawing sheet.
- `shaded_*.png`: iso, back, side, top and end views.

`tools/check_design.py` checks the rules from the brief (roller pairs closer than a card is long, size target ~300 x 100 x 130 mm) so every change is measured the same way.

### Working with Claude

Describe the change in words ("move Bin B under the hopper", "image only the ID corner"), Claude edits the parameters, runs `make cad`, and shows the renders and checks. Review the renders, open the STEP when something looks off, and trust measurements from physical test rigs over the model.
