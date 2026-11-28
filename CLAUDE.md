# Picardo: rules for sessions

Picardo (first called DigitalSynth) is a hobby project, not peer-reviewed
work. Everything belonging to it lives in two places, plus its printed
parts:

- **Code, notes and the website: this repository**, `D:\Source\Picardo`
  (origin `github.com/cjforman/picardo`, whose `gh-pages` branch is the
  public site; `master` is local).
- **Data: `D:\OneDrive\work\Org\Forman\projects\Active\Picardo\`**:
  `recordings/` (the owner's videos, their WAVs, spectrograms),
  `model_tunes/` (simulator renderings and tabs for listening), `renders/`
  (an archive of rendered WAVs), `timelapses/` (print timelapse frames and
  movies, by job). Large files, movies and anything that is not code go
  there, never into the repository and never into the parts folder.
- **Printed parts only: `D:\OneDrive\work\Org\Forman\3DParts\picardo\<name>\`**
  (`recorder_baseline`, `voice_sections`, `reed_head`, `recorder_set`,
  `testprint_1`, `fit_test`), one folder per job, made with the `/part`
  skill from `D:\Source\Edwin` with the `printagent` env. Never put code,
  recordings or analysis in the parts folder, never put STL or G-code
  here, never edit Edwin. After a print, move its timelapse to the data
  folder.
- The parts were regrouped and the data moved on 2026-11-28 without
  fixing what depends on the old paths: read `notes/moves_2026-11-28.md`
  before designing or printing anything.

Rules:

- Read `PLAN.md` first. Work proceeds one phase per turn with a review gate
  between phases; wait for "proceed" before starting the next phase, and
  append to the gate log rather than rewriting it.
- Python: run with the env's folders prepended to PATH inline (a bare
  `python` exits 127 on this machine). numpy-only unless a `digitalsynth`
  env has been created.
- Never start a print without the user's explicit yes in the conversation,
  never without `--timelapse`; report every command sent to the printer.
- Commit only when the user asks.
- Keep the owner's recordings and renderings of copyrighted tunes off the
  public site (`web/publish.md`).
