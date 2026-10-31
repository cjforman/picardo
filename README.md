# DigitalSynth

A 3D-printed fipple flute whose timbre, as well as its pitch, is chosen by
the fingers: a recorder-style head and pitch pipe with a *voice block* of
tuned resonator branches between them, and a selector that puts one branch
at a time into the air path. Simulation designs the branches, the E3D
ToolChanger prints them, a phone measures them.

`PLAN.md` is the plan, with the physics and the phases; its gate log at the
bottom records what has been reviewed.

- Code is here. Printed parts live in the parts folder,
  `D:\OneDrive\work\Org\Forman\3DParts\<name>\`, one folder per job, and
  are made with Edwin (`D:\Source\Edwin`) through the `/part` skill.
- `sim/` holds the acoustic models (1D transfer matrix first),
  `analysis/` the recording analysis, `design/` the numbers the models emit
  for the OpenSCAD files, `notes/` the measurement logs.
- Python runs with a conda env's folders prepended to PATH inline (see the
  user-level CLAUDE.md). Until a `digitalsynth` env exists, the numpy-only
  scripts run in Edwin's `printagent` env.
