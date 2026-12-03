# Decisions

Working list for deciding features, approach and technical details. This file overrules `ARCHITECTURE.md` and `ROADMAP.md` wherever they disagree.

Each item has a code: the letter is the `ROADMAP.md` phase, the number is its sequence within that phase. Codes are stable and never reused. A new feature takes the next unused letter.

Status:
- **Decided**: settled and binding. State the choice and the reason in a few words.
- **Inspect**: needs a look first (spike, library, benchmark, test). Research only.
- **TBD**: read, but not discussed yet. Ask, don't guess.
- **Question**: raised (usually by the agent) and not yet read by the human. Triage it by moving it to TBD, Inspect or Decided. Treat it like TBD until then.

A phase starts only when its rows are Decided.

| Letter | Roadmap phase |
|---|---|
| A | Phase A: Baseline (shipped in 0.1) |
| B | Phase B: Profiles |

| Code | Topic | Status | Decision / Question |
|---|---|---|---|
| A1 | Where the EQ runs | Decided | A PipeWire filter-chain from `~/.config/pipewire/pipewire.conf.d/pipequi.conf`. No background process. |
| A2 | Changing bands without restarts | Decided | Fixed pool of 12 peaking, 4 low-shelf, 4 high-shelf slots plus preamp; unused slots at 0 dB. Restarts drop Bluetooth. |
| A3 | Live updates | Decided | `pw-cli` sets the running filter's params; the config file is rewritten so it survives a reboot. |
| A4 | App state | Decided | `~/.config/pipequi/state.json`. |
| B1 | Profile storage | Decided | Saved locally: one JSON file per profile in `~/.config/pipequi/profiles/<name>.json`. |
| B2 | PipeWire side of profiles | Decided | Still one filter-chain and one config file. Applying a profile only changes that filter's values (A3), so no restart. |
| B3 | Profile contents | Decided | Bands and preamp only. Output device and Bypass stay outside profiles: they belong to the machine and the moment, not the curve. |
| B4 | Editing an active profile | Decided | Explicit Save. Edits apply live, the profile file changes only on Save; the name shows "•" while unsaved. Switching with unsaved changes asks Save / Discard / Cancel. Lets you try things and go back. |
| B5 | Profile UI | Decided | A Profile row under Preamp/Output: dropdown, Save, Save as…, Delete. |
| B10 | "New profile…" in the dropdown | Decided | Always the last entry. Asks Save/Discard/Cancel if unsaved, then a name, then starts that profile with the flat default curve. |
| B6 | Renaming a profile | Question | Not built. Save as + Delete covers it. Add a Rename button? |
| B7 | Import/export or shipped presets | Question | Not built. Share profile files, or ship a few presets (e.g. "Bass boost")? |
| B8 | Profile name rules | Question | Built as: trimmed, not empty, ≤100 chars, no "/", not starting with ".". Name = file name. OK? |
| B9 | Reset with a profile active | Question | Built as: Reset flattens the curve and keeps the profile selected (shown unsaved), consistent with B4. OK? |
