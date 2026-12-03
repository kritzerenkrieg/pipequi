"""Output follows the default device (C1-C4). Run: python3 -m unittest discover -s tests

Uses the same temp config dir as test_profiles, and a fake pw-dump, so nothing touches
the real ~/.config or PipeWire.
"""
import os
import unittest

from test_profiles import pq, wipe

# the real helpers, saved before any test stubs them
REAL = {name: getattr(pq, name) for name in ("pw_dump", "find_node_id", "list_sinks", "default_sink",
                                             "set_default_sink", "push_params", "is_smart")}

SPEAKER = "alsa_output.pci-0000_00_1f.3.analog-stereo"
BUDS = "bluez_output.8F_EC_A6_60_DA_79.1"


def node(node_id, name, media_class="Audio/Sink", **props):
    props.update({"node.name": name, "media.class": media_class, "node.description": name.split(".")[0]})
    return {"id": node_id, "type": "PipeWire:Interface:Node", "info": {"props": props}}


def metadata(configured, current=None):
    entries = [{"key": "default.configured.audio.sink", "value": {"name": configured}},
               {"key": "default.audio.sink", "value": {"name": current or configured}}]
    return {"id": 40, "type": "PipeWire:Interface:Metadata", "props": {"metadata.name": "default"},
            "metadata": entries}


def graph(configured, sinks=(SPEAKER,), smart=True, current=None):
    objs = [node(37, pq.SINK, **({"filter.smart": True} if smart else {})),
            node(38, pq.STREAM, "Stream/Output/Audio")]
    objs += [node(60 + i, name) for i, name in enumerate(sinks)]
    return objs + [metadata(configured, current)]


def restore():
    for name, fn in REAL.items():
        setattr(pq, name, fn)


class Config(unittest.TestCase):
    def setUp(self):
        wipe()
        restore()
        pq.remove_wireplumber()

    def test_smart_filter_without_pinned_device(self):
        """C1: the filter sits in front of the default output instead of naming a device."""
        conf = pq.render_conf(pq.default_state())
        self.assertIn("filter.smart      = true", conf)
        self.assertIn(f'filter.smart.name = "{pq.APP}"', conf)
        self.assertNotIn("target.object", conf)
        self.assertNotIn("target", pq.default_state())

    def test_old_state_target_is_dropped(self):
        """C4: a target from an older state.json is read once for the move, never written back."""
        pq.write_atomic(pq.STATE, '{"target": "%s", "preamp": -2.0}' % BUDS)
        self.assertEqual(pq.old_target(), BUDS)
        state = pq.load_state()
        self.assertNotIn("target", state)
        self.assertNotIn("target", pq.render_conf(state))
        pq.save(state)
        self.assertIsNone(pq.old_target())

    def test_wireplumber_files(self):
        """C2: the script and its config are installed and removed together."""
        self.assertFalse(pq.wireplumber_installed())
        pq.install_wireplumber()
        self.assertTrue(pq.wireplumber_installed())
        with open(pq.WP_CONF) as f:
            conf = f.read()
        self.assertIn(f"name = {os.path.basename(pq.WP_SCRIPT)}", conf)
        self.assertIn("custom.pipequi-bluetooth = required", conf)  # "optional" is never loaded
        self.assertIn('"bluez_output.*"', pq.WP_SCRIPT_TEXT)
        self.assertIn('"default.configured.audio.sink"', pq.WP_SCRIPT_TEXT)
        with open(pq.WP_SCRIPT, "w") as f:
            f.write("-- edited\n")
        self.assertFalse(pq.wireplumber_installed())  # an old or edited copy counts as missing
        pq.remove_wireplumber()
        pq.remove_wireplumber()  # already gone: no error
        self.assertFalse(os.path.exists(pq.WP_CONF) or os.path.exists(pq.WP_SCRIPT))

    def test_real_output(self):
        """C4: with the EQ itself as default, pick the old pick, else the one in use, else any."""
        self.assertEqual(pq.real_output(graph(SPEAKER, (SPEAKER, BUDS))), SPEAKER)
        self.assertEqual(pq.real_output(graph(pq.SINK, (SPEAKER, BUDS)), BUDS), BUDS)
        self.assertEqual(pq.real_output(graph(pq.SINK, (SPEAKER, BUDS)), "gone.device"), SPEAKER)
        self.assertEqual(pq.real_output(graph(pq.SINK, (BUDS,), current=pq.SINK)), BUDS)
        self.assertIsNone(pq.real_output(graph(pq.SINK, ())))

    def test_is_smart(self):
        self.assertTrue(pq.is_smart(graph(SPEAKER)))
        self.assertFalse(pq.is_smart(graph(SPEAKER, smart=False)))
        self.assertFalse(pq.is_smart([]))


@unittest.skipUnless(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"), "needs a display")
class Window(unittest.TestCase):
    def setUp(self):
        wipe()
        restore()
        pq.remove_wireplumber()
        self.objs = graph(SPEAKER, (SPEAKER, BUDS))
        self.defaults = []
        pq.pw_dump = lambda: self.objs
        pq.push_params = lambda *a, **k: True
        pq.set_default_sink = self.defaults.append
        self.restarts = []
        pq.Window.restart_then = lambda w, done: self.restarts.append(done)
        self.win = pq.Window()

    def tearDown(self):
        self.win.destroy()
        restore()

    def rows(self):
        return [row[1] for row in self.win.output.get_model()]

    def test_output_shows_what_plays(self):
        """C3: the list is the devices there are, with the default one selected."""
        w = self.win
        self.assertEqual(self.rows(), [SPEAKER, BUDS])
        self.assertEqual(w.output.get_active_id(), SPEAKER)
        # WirePlumber switches to the earbuds: the next check shows it
        self.objs = graph(BUDS, (SPEAKER, BUDS))
        self.assertTrue(w.fill_outputs())  # keeps the 2 s timer going
        self.assertEqual(w.output.get_active_id(), BUDS)
        # earbuds gone, fallen back to the speaker
        self.objs = graph(BUDS, (SPEAKER,), current=SPEAKER)
        w.fill_outputs()
        self.assertEqual(self.rows(), [SPEAKER])
        self.assertEqual(w.output.get_active_id(), SPEAKER)
        self.assertEqual(self.defaults, [])  # following along never sets the default itself

    def test_unchanged_list_is_left_alone(self):
        w = self.win
        model = w.output.get_model()
        first = model.get_iter_first()
        w.fill_outputs()
        self.assertEqual(model.get_path(model.get_iter_first()), model.get_path(first))
        self.assertTrue(model.iter_is_valid(first))  # not rebuilt

    def test_picking_sets_default(self):
        """C3: choosing an output makes it the system default; the EQ follows it (C1)."""
        self.win.output.set_active_id(BUDS)
        self.assertEqual(self.defaults, [BUDS])
        self.win.flush_save()
        self.assertNotIn("target", pq.load_state())

    def test_update_old_setup(self):
        """C4: an older setup asks to update; updating installs the script and leaves the EQ as default."""
        pq.write_atomic(pq.STATE, '{"target": "%s"}' % BUDS)
        self.objs = graph(pq.SINK, (SPEAKER, BUDS), smart=False)
        self.win.destroy()
        self.win = w = pq.Window()
        w.check_node()
        self.assertIn("older version", w.bar_label.get_text())
        self.assertEqual(w.setup_button.get_label(), "Update")
        w.on_setup()
        self.assertTrue(pq.wireplumber_installed())
        self.assertEqual(self.defaults, [BUDS])  # the device it was pinned to
        self.assertEqual(len(self.restarts), 1)
        # after the restart: smart filter, default already moved
        self.objs = graph(BUDS, (SPEAKER, BUDS))
        w.bar_label.set_text("")
        self.restarts[0](True)
        self.assertEqual(w.bar_label.get_text(), "")  # no bar: set up and current
        self.assertEqual(self.defaults, [BUDS])

    def test_set_up_and_remove(self):
        w = self.win
        self.objs = [o for o in graph(SPEAKER) if pq.props_of(o).get("node.name") not in (pq.SINK, pq.STREAM)]
        w.check_node()
        self.assertIn("isn't set up yet", w.bar_label.get_text())
        self.assertEqual(w.setup_button.get_label(), "Set up")
        w.on_setup()
        self.assertTrue(os.path.exists(pq.CONF))
        self.assertTrue(pq.wireplumber_installed())
        self.assertEqual(self.defaults, [])  # the default is already a real device
        orig_run = pq.Gtk.Dialog.run
        try:
            pq.Gtk.Dialog.run = lambda d: pq.Gtk.ResponseType.OK
            w.on_remove()
        finally:
            pq.Gtk.Dialog.run = orig_run
        for path in (pq.CONF, pq.WP_CONF, pq.WP_SCRIPT):
            self.assertFalse(os.path.exists(path), path)


if __name__ == "__main__":
    unittest.main()
