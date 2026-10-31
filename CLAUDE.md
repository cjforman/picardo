# DigitalSynth: rules for sessions

- Read `PLAN.md` first. Work proceeds one phase per turn with a review gate
  between phases; wait for "proceed" before starting the next phase, and
  append to the gate log rather than rewriting it.
- Code here; parts in `D:\OneDrive\work\Org\Forman\3DParts\<name>\`, made
  with the `/part` skill from `D:\Source\Edwin` with the `printagent` env.
  Never put code in the parts folder, never put STL or G-code here, never
  edit Edwin.
- Python: run with the env's folders prepended to PATH inline (a bare
  `python` exits 127 on this machine). numpy-only unless a `digitalsynth`
  env has been created.
- Never start a print without the user's explicit yes in the conversation,
  never without `--timelapse`; report every command sent to the printer.
- Commit only when the user asks.
