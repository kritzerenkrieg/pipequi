"""Profiles (B1-B5). Run: python3 -m unittest discover -s tests

Everything runs against a temporary config dir, and the window test stubs out PipeWire,
so nothing touches the real ~/.config or the running equalizer.
"""
import importlib.util
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"] = TMP.name  # must be set before pipequi reads it
os.environ["XDG_DATA_HOME"] = os.path.join(TMP.name, "data")

spec = importlib.util.spec_from_file_location("pipequi", os.path.join(ROOT, "pipequi.py"))
pq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pq)

assert pq.STATE_DIR.startswith(TMP.name), pq.STATE_DIR
assert pq.WP_SCRIPT.startswith(TMP.name), pq.WP_SCRIPT


def wipe():
    for d in (pq.PROFILES_DIR, pq.STATE_DIR):
        if os.path.isdir(d):
            for f in os.listdir(d):
                p = os.path.join(d, f)
                if os.path.isfile(p):
                    os.remove(p)


class Files(unittest.TestCase):
    def setUp(self):
        wipe()

    def test_round_trip(self):
        state = pq.default_state()
        state["preamp"] = -3.5
        state["bands"][1]["gain"] = 4.0
        state["target"] = "some.device"
        state["bypass"] = True
        pq.save_profile("Bass", state)
        self.assertEqual(pq.list_profiles(), ["Bass"])
        loaded = pq.load_profile("Bass")
        self.assertEqual(loaded, pq.profile_of(state))
        # B3: only bands and preamp are stored
        with open(pq.profile_path("Bass")) as f:
            self.assertEqual(set(json.load(f)), {"preamp", "bands"})

    def test_list_sorted_and_ignores_other_files(self):
        state = pq.default_state()
        for name in ("zeta", "Alpha", "beta"):
            pq.save_profile(name, state)
        open(os.path.join(pq.PROFILES_DIR, "notes.txt"), "w").close()
        open(os.path.join(pq.PROFILES_DIR, ".hidden.json"), "w").close()
        self.assertEqual(pq.list_profiles(), ["Alpha", "beta", "zeta"])

    def test_delete(self):
        pq.save_profile("x", pq.default_state())
        pq.delete_profile("x")
        pq.delete_profile("x")  # already gone: no error
        self.assertEqual(pq.list_profiles(), [])

    def test_bad_files(self):
        os.makedirs(pq.PROFILES_DIR, exist_ok=True)
        with open(pq.profile_path("broken"), "w") as f:
            f.write("{not json")
        self.assertIsNone(pq.load_profile("broken"))
        self.assertIsNone(pq.load_profile("missing"))
        with open(pq.profile_path("list"), "w") as f:
            f.write("[]")
        self.assertIsNone(pq.load_profile("list"))

    def test_clean_bands_limits(self):
        bands = [{"type": "lowshelf", "freq": 100, "q": 0.5, "gain": 1}] * 10
        bands += [{"type": "nope", "freq": 1, "q": 1, "gain": 1}, {"type": "peaking"},
                  {"type": "peaking", "freq": 5, "q": 50, "gain": 99}]
        out = pq.clean_bands(bands)
        self.assertEqual(sum(b["type"] == "lowshelf" for b in out), pq.POOL["lowshelf"])
        self.assertEqual(out[-1], {"type": "peaking", "freq": pq.FMIN, "q": pq.QMAX, "gain": pq.GMAX})

    def test_names(self):
        self.assertEqual(pq.profile_name("  Rock  "), "Rock")
        for bad in ("", "   ", ".x", "a/b", "x" * 101):
            self.assertIsNone(pq.profile_name(bad), bad)

    def test_render_conf_unchanged_by_profiles(self):
        """B2: still one filter; the profile name never reaches the PipeWire config."""
        state = pq.default_state()
        conf = pq.render_conf(state)
        state["profile"] = "Bass"
        self.assertEqual(pq.render_conf(state), conf)


@unittest.skipUnless(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"), "needs a display")
class WindowFlow(unittest.TestCase):
    def setUp(self):
        wipe()
        # keep the window away from the real PipeWire
        pq.pw_dump = lambda: []
        pq.find_node_id = lambda *a, **k: None
        pq.list_sinks = lambda *a, **k: []
        pq.push_params = lambda *a, **k: True
        self.answers = []
        pq.Window.ask_name = lambda w, text: self.answers.pop(0)
        pq.Window.ask_yes = lambda w, text, detail: self.answers.pop(0)
        pq.Window.flash = lambda w, text: None
        self.win = pq.Window()

    def tearDown(self):
        self.win.destroy()

    def labels(self):
        rows = [row[0] for row in self.win.profile.get_model()]
        self.assertEqual(rows[-1], "New profile\u2026")  # B10: always there
        return rows[:-1]

    def test_flow(self):
        w = self.win
        self.assertFalse(w.profile_dirty())  # flat, no profile
        w.state["bands"][0]["gain"] = 5.0
        w.changed()
        self.assertTrue(w.profile_dirty())

        self.answers = ["Bass"]
        self.assertTrue(w.save_as())
        self.assertEqual(w.state["profile"], "Bass")
        self.assertFalse(w.profile_dirty())
        self.assertEqual(self.labels(), ["Bass"])

        # B4: edits don't touch the file, the name gets a dot
        w.state["bands"][0]["gain"] = -2.0
        w.changed()
        self.assertEqual(pq.load_profile("Bass")["bands"][0]["gain"], 5.0)
        self.assertEqual(self.labels(), ["Bass •"])
        w.on_save_profile()
        self.assertEqual(pq.load_profile("Bass")["bands"][0]["gain"], -2.0)
        self.assertEqual(self.labels(), ["Bass"])

        # second profile, then switch back
        w.state["preamp"] = -6.0
        w.changed()
        self.answers = ["Quiet"]
        w.save_as()
        self.assertEqual(self.labels(), ["Bass", "Quiet"])
        w.profile.set_active_id("Bass")
        self.assertEqual(w.state["profile"], "Bass")
        self.assertEqual(w.state["preamp"], 0.0)
        self.assertEqual(w.preamp.get_value(), 0.0)

        # switching with unsaved changes: Cancel keeps everything
        w.state["bands"][0]["gain"] = 9.0
        w.changed()
        orig_run = pq.Gtk.Dialog.run
        try:
            pq.Gtk.Dialog.run = lambda d: pq.Gtk.ResponseType.CANCEL
            w.profile.set_active_id("Quiet")
            self.assertEqual(w.state["profile"], "Bass")
            self.assertEqual(w.state["bands"][0]["gain"], 9.0)
            self.assertEqual(w.profile.get_active_id(), "Bass")
            # Discard drops the edit and switches
            pq.Gtk.Dialog.run = lambda d: pq.Gtk.ResponseType.REJECT
            w.profile.set_active_id("Quiet")
            self.assertEqual(w.state["profile"], "Quiet")
            self.assertEqual(pq.load_profile("Bass")["bands"][0]["gain"], -2.0)
        finally:
            pq.Gtk.Dialog.run = orig_run

        # replacing an existing name asks; "no" re-asks, cancel aborts
        self.answers = ["Bass", False, None]
        self.assertFalse(w.save_as())
        self.assertEqual(pq.load_profile("Bass")["bands"][0]["gain"], -2.0)

        # delete keeps the curve, leaves no profile active
        curve = pq.profile_of(w.state)
        self.answers = [True]
        w.on_delete_profile()
        self.assertEqual(pq.list_profiles(), ["Bass"])
        self.assertIsNone(w.state["profile"])
        self.assertEqual(pq.profile_of(w.state), curve)

        # B1: the active profile is remembered in state.json
        self.answers = ["Bass", True]
        w.save_as()
        w.flush_save()
        self.assertEqual(pq.load_state()["profile"], "Bass")

    def test_new_profile(self):
        """B10: "New profile…" starts a named profile with the flat curve."""
        w = self.win
        self.assertEqual(self.labels(), [])
        w.state["bands"][0]["gain"] = 5.0
        w.changed()
        orig_run = pq.Gtk.Dialog.run
        try:
            # unsaved changes: Cancel in the Save/Discard prompt changes nothing
            pq.Gtk.Dialog.run = lambda d: pq.Gtk.ResponseType.CANCEL
            w.profile.set_active_id(pq.NEW_PROFILE)
            self.assertEqual(w.state["bands"][0]["gain"], 5.0)
            self.assertEqual(pq.list_profiles(), [])
            self.assertIsNone(w.profile.get_active_id())
            # Discard, then cancel the name: still nothing changes
            pq.Gtk.Dialog.run = lambda d: pq.Gtk.ResponseType.REJECT
            self.answers = [None]
            w.profile.set_active_id(pq.NEW_PROFILE)
            self.assertEqual(w.state["bands"][0]["gain"], 5.0)
            # Discard, then a name: flat curve saved under it
            self.answers = ["Fresh"]
            w.profile.set_active_id(pq.NEW_PROFILE)
        finally:
            pq.Gtk.Dialog.run = orig_run
        self.assertEqual(w.state["profile"], "Fresh")
        self.assertEqual(pq.profile_of(w.state), pq.profile_of(pq.default_state()))
        self.assertEqual(pq.load_profile("Fresh"), pq.profile_of(pq.default_state()))
        self.assertFalse(w.profile_dirty())
        self.assertEqual(self.labels(), ["Fresh"])
        self.assertEqual(w.profile.get_active_id(), "Fresh")


if __name__ == "__main__":
    unittest.main()
