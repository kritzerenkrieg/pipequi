# Roadmap

Planned work, in order. `DECISIONS.md` overrules this file wherever they disagree. Phases are lettered and match decision codes. A phase starts only when its decisions are Decided.

```mermaid
flowchart LR
    A["Phase A<br/>Baseline"] --> B["Phase B<br/>Profiles"] --> R
    subgraph R["Cycle"]
        direction LR
        F["Feature"] --> M["Maintenance"] --> F
    end
```

**Task format:** `- [ ] <task> (<codes>). Done when: <check>`

## Phase A: Baseline

Shipped in 0.1: filter-chain EQ, slot pool, live edits, Set up / Remove, `.deb` release.

## Phase B: Profiles

**Goal:** save the curve under a name, switch between saved curves, delete them, with one PipeWire filter.
**Exit:** `python3 -m unittest discover -s tests` passes, and in the real window: save two profiles, switch between them and hear the change without a restart.
**Out of scope:** rename, import/export, presets (B6, B7).

- [x] Profile files: list, load, save, delete, band validation (B1, B3). Done when: `tests/test_profiles.py` `Files` passes.
- [x] Profile row in the window with unsaved marker and switch prompt (B4, B5). Done when: `WindowFlow` passes.
- [x] Profiles never touch the PipeWire config (B2). Done when: `test_render_conf_unchanged_by_profiles` passes and `--print-conf` output is unchanged for existing state.
- [x] "New profile…" entry in the dropdown (B10). Done when: `test_new_profile` passes.
- [x] README describes profiles. Done when: the Use section covers Save / Save as / Delete and the profiles folder.
- [ ] Manual check in the real window (B2, B4). Done when: the user has switched profiles with sound playing and confirmed no dropout.

## Cycle: feature and maintenance

**Feature turn**
1. Add the idea as a Question row in `DECISIONS.md`. Triage it to TBD, Inspect or Decided.
2. When its rows are Decided, add tasks here under a new lettered phase.
3. Build, verify, and tick each task only when its check passes.

**Maintenance turn** (per release)
- [ ] Docs match reality. Done when: no Decided row contradicts the code, `ARCHITECTURE.md` or `README.md`.
- [ ] Stale rows closed or reopened. Done when: no Question, TBD or Inspect row older than one release.
- [ ] Still works on current PipeWire. Done when: Set up, edit, profile switch and Remove work on the latest Debian/Fedora/Arch PipeWire.
