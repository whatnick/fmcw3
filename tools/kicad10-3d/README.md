# KiCad 10 3D model population

Scripts that give every populated fmcw3 footprint a project-local STEP model.

1. `gen_models.py` (system Python with `cadquery`): writes the parametric
   models for parts without a KiCad stock model into `hardware/models/step/`.

       python -W ignore tools/kicad10-3d/gen_models.py

2. `assign_models.py` (KiCad's bundled Python, needs `pcbnew`): maps each
   footprint to a stock or generated model, solves the transform by fitting
   stock-footprint pads onto the fmcw3 pads, copies stock STEP files into
   `hardware/models/step/`, and rewrites the `(model ...)` blocks in both the
   project libraries and `fmcw3.kicad_pcb` (keeping `lib_footprint_mismatch`
   DRC clean).

       "C:\Program Files\KiCad\10.0\bin\python.exe" tools/kicad10-3d/assign_models.py [--dry-run]

   Edit `MAP`, `MODEL_OVERRIDE` and `NO_MODEL` at the top of the script to
   change assignments. The fit prints an RMS pad error per footprint; values
   above ~0.2 mm indicate a wrong substitute or rotation.

Coordinate convention: KiCad model offsets/rotations are footprint-local with
Y up (model Y = -footprint Y); rotation is applied before the offset.

Verify with:

    tools\kicad10-drc\drc.ps1 models
    kicad-cli pcb render --side top --quality basic -o top.png hardware/fmcw3.kicad_pcb
    kicad-cli pcb export step --subst-models -o fmcw3.step hardware/fmcw3.kicad_pcb

The full-board STEP export (~71 MB with tracks and zones) is not committed.

See `hardware/models/README.md` for sources, substitutions and licensing.
