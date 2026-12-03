# Roadmap

Planned work, in order. `DECISIONS.md` overrules this file wherever they disagree. Phases are lettered and match decision codes. A phase starts only when its decisions are Decided.

```mermaid
flowchart LR
    A["Phase A<br/>Baseline"] --> B["Phase B<br/>Profiles"] --> C["Phase C<br/>Output follows the device"] --> R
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

## Phase C: Output follows the device

**Goal:** the EQ plays into whatever the output is, switches to Bluetooth headphones when they connect and falls back when they leave, without the window open.
**Exit:** tests pass, and on the real machine: a Bluetooth output appearing becomes the default with the EQ in front of it, and its removal falls back on both channels.

- [x] Smart filter config, no pinned device (C1). Done when: `Config.test_smart_filter_without_pinned_device` passes and `--print-conf` has `filter.smart = true`.
- [x] WirePlumber script and config, installed by Set up and removed by Remove (C2, C4). Done when: `test_wireplumber_files` and `test_set_up_and_remove` pass, `luac -p` accepts the script.
- [x] Output dropdown follows the default, 2 s check (C3). Done when: `test_output_shows_what_plays` and `test_picking_sets_default` pass.
- [x] Update bar and moving the default off the EQ for older setups (C4). Done when: `test_update_old_setup` passes.
- [x] Real-machine check (C1, C2). Done when: a fake `bluez_output.*` sink became the default with the EQ linked to it, and removing it fell back to the speaker on both channels. Checked 2026-12-03 with a null sink.
- [ ] Check with real Bluetooth headphones (C2). Done when: the user connects and disconnects headphones with sound playing and hears the EQ follow.
- [x] README and ARCHITECTURE describe the new output handling.

## Cycle: feature and maintenance

**Feature turn**
1. Add the idea as a Question row in `DECISIONS.md`. Triage it to TBD, Inspect or Decided.
2. When its rows are Decided, add tasks here under a new lettered phase.
3. Build, verify, and tick each task only when its check passes.

**Maintenance turn** (per release)
- [ ] Docs match reality. Done when: no Decided row contradicts the code, `ARCHITECTURE.md` or `README.md`.
- [ ] Stale rows closed or reopened. Done when: no Question, TBD or Inspect row older than one release.
- [ ] Still works on current PipeWire. Done when: Set up, edit, profile switch and Remove work on the latest Debian/Fedora/Arch PipeWire.
