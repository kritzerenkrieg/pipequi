# pipequi

How the system is built. `DECISIONS.md` overrules this file wherever they disagree.

```mermaid
flowchart LR
    User --> Window["pipequi window (GTK 3)"]
    Window -- "pw-cli / pw-metadata" --> Filter["PipeWire filter-chain"]
    Window --> State[("state.json")]
    Window --> Profiles[("profiles/*.json")]
    Window --> Conf[("pipequi.conf")]
    Window --> WP[("WirePlumber script + conf")]
    Conf -- "read at PipeWire start" --> Filter
    WP -- "Bluetooth connects: set default" --> Default["Default output"]
    Filter -- "smart filter in front of" --> Default
```

## A. Purpose and scope

A parametric equalizer for PipeWire that runs inside PipeWire itself (A1); the window only edits it.

**Goals**
- Edit the EQ live without restarts or Bluetooth drops (A2, A3).
- Save and switch between curves (B1–B5).

**Non-goals**
- Per-app EQ, or more than one filter (B2).
- A background service.

## B. Context

| Actor / external system | Direction | Interface |
|---|---|---|
| User | both | GTK window |
| PipeWire / WirePlumber | out | `pw-cli`, `pw-dump`, `pw-metadata`, config file, WirePlumber Lua script + conf (C2), `systemctl --user restart` (Set up / Update / Remove only) |
| BlueZ | out | `bluetoothctl connect` after the one restart |

## C. Components

All in `pipequi.py`.

| Component | Responsibility | Owns |
|---|---|---|
| Filter maths | RBJ biquad response for drawing | – |
| State and config | `state.json`, rendering `pipequi.conf`, mapping bands onto slots | `state.json`, `pipequi.conf` |
| WirePlumber files | Lua hook: a `bluez_output.*` sink that appears becomes the default (C2) | `~/.config/wireplumber/wireplumber.conf.d/pipequi.conf`, `~/.local/share/wireplumber/scripts/pipequi-bluetooth.lua` |
| Profiles | list / load / save / delete profile files | `profiles/*.json` |
| PipeWire | find the node, push params, restart, read and set the default sink | – |
| `Graph` / `Window` | drawing, editing, profile UI | in-memory state |

## D. Key flows

**Edit a band**
1. Graph → Window: band changed; curve redrawn.
2. Window → PipeWire: params pushed within 30 ms.
3. Window → disk: `state.json` and `pipequi.conf` written 400 ms after the last change.

**Switch profile (B4)**
1. User picks a profile; if the curve has unsaved changes, Save / Discard / Cancel.
2. Profile file → state: bands and preamp replaced; output and bypass kept (B3).
3. Same as "Edit a band" from step 2. No restart (B2).

**Output changes (C1–C3)**
1. Bluetooth headphones connect: the C2 hook in WirePlumber sets them as the default. The EQ is a smart filter, so streams and the EQ's output follow the default.
2. They disconnect: WirePlumber picks the previous default from its own history.
3. Window open: every 2 s it reads the default and the list of outputs and updates the dropdown. Picking an output there sets the default (same as the system volume applet).

## E. Data

| Entity | Fields | Stored in |
|---|---|---|
| State | `preamp`, `bypass`, `profile` (active name or null), `bands` | `~/.config/pipequi/state.json` |
| Profile | `preamp`, `bands` | `~/.config/pipequi/profiles/<name>.json` |
| Band | `type` (peaking/lowshelf/highshelf), `freq` 20–20000, `q` 0.1–10, `gain` ±15 | inside the above |

Bands read from disk go through `clean_bands`, which drops unknown types and anything past the slot pool (A2) and clamps values.

"Unsaved" means the current bands + preamp differ from the active profile's file, or from the flat default when no profile is active.

## J. Repository layout

```
pipequi.py         the whole app
tests/             unittest; temp config dir, PipeWire stubbed
build-deb.sh       .deb packaging (used by .github/workflows/release.yml)
website/           pipequi.kuritzu.de (Cloudflare)
```
