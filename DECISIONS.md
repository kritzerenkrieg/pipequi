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
| C | Phase C: Output follows the device |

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
| C1 | Where the EQ's output goes | Decided | The filter is a WirePlumber smart filter (`filter.smart`) in front of the default output; no device is pinned in the config. The system default is a real device, so the system volume applet picks the output too. Needs WirePlumber ≥ 0.5. |
| C2 | Switching to Bluetooth | Decided | A WirePlumber Lua script written by Set up (`~/.local/share/wireplumber/scripts/pipequi-bluetooth.lua`, loaded from `~/.config/wireplumber/wireplumber.conf.d/pipequi.conf`) makes any `bluez_output.*` sink that appears the default. On disconnect WirePlumber's own default history falls back. Works with the window closed; no new process. |
| C3 | Output dropdown | Decided | Shows the device playing now (`default.audio.sink`); checked every 2 s while the window is open. Picking one sets the system default. No Refresh button. |
| C4 | Set up / Remove / older setups | Decided | Set up also installs the C2 files; Remove deletes them. An older setup (not a smart filter, or C2 files missing) shows an Update bar. If the EQ itself is the default, it moves to a real device (old `target`, else the one in use). `target` is gone from `state.json`. |
| C5 | Script is `required` in the WirePlumber profile | Question | WirePlumber 0.5.8 never loads an `optional` component that nothing else wants, so the script is `required`. Downside: if the config stays and the script is deleted by hand, WirePlumber won't start (no sound) until the config is removed too. pipequi writes the script first and removes the config first. OK, or find another way? |
| C6 | Already-connected Bluetooth at login | Question | The C2 hook also runs for devices present when WirePlumber starts, so Bluetooth connected at login becomes the default. OK? |
