"""Offline tests for single-address SSH rule changes."""
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
import unittest
from unittest.mock import patch

loader = SourceFileLoader("panel", str(Path(__file__).with_name("panel")))
panel = module_from_spec(spec_from_loader(loader.name, loader))
loader.exec_module(panel)


class PanelTest(unittest.TestCase):
    def test_partial_outage_and_disagreement(self):
        for replies, expected in [
            ([None, "1.1.1.1", "1.1.1.1", None], ["1.1.1.1"]),
            ([None, "1.1.1.1", "8.8.8.8", None], []),
        ]:
            with patch.object(panel, "discover", dict(zip(panel.SOURCES, replies)).get):
                self.assertEqual(panel.candidates(), expected)

    def test_invalid_ip(self):
        for addr in ["192.168.31.129", "127.0.0.1", "0.0.0.0/0", "bad"]:
            with self.assertRaises(ValueError):
                panel.public_ip(addr)

    def test_current_connection_takes_priority(self):
        with patch.object(panel, "candidates") as find, patch.object(panel, "sync_file") as save:
            panel.authorize("group", "old", lambda _: True)
            find.assert_not_called()
            save.assert_called_once_with("old")

    def test_reconcile(self):
        for working in [False, True]:
            moves = []
            with patch.object(panel, "candidates", return_value=["new"]), \
                 patch.object(panel.time, "sleep"), patch.object(panel, "sync_file") as save, \
                 patch.object(panel, "replace", lambda group, a, b: moves.append((a, b))):
                if working:
                    panel.authorize("group", "old", lambda ip: ip == "new")
                    self.assertEqual(moves, [("old", "new")])
                    save.assert_called_once_with("new")
                else:
                    with self.assertRaises(RuntimeError):
                        panel.authorize("group", "old", lambda _: False)
                    self.assertEqual(moves, [("old", "new"), ("new", "old")])
                    save.assert_not_called()
