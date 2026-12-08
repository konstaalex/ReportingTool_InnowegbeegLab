"""Tab 1 "Kies map…": the picker subprocess (mocked, no window opens) and the folder preview (synthetic folders)."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app import folder_picker as fp  # noqa: E402


def fake_run(stdout=b"", returncode=0, calls=None):
    def run(cmd, **kw):
        if calls is not None:
            calls.append((cmd, kw))
        return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=b"")
    return run


class TestPickFolder(unittest.TestCase):
    def test_chosen_path_is_returned_with_unicode(self):
        calls = []
        r = fp.pick_folder(r"C:\start", runner=fake_run("C:\\Data\\Perspectieven Één\r\n".encode("utf-8"), calls=calls),
                           platform="win32")
        self.assertEqual((r.status, r.path), ("chosen", "C:\\Data\\Perspectieven Één"))
        cmd, kw = calls[0]
        self.assertEqual(cmd[0], "powershell.exe")
        self.assertIn("-STA", cmd)
        self.assertIn("FolderBrowserDialog", cmd[-1])
        self.assertIn("TopMost = $true", cmd[-1])
        self.assertEqual(kw["env"]["INNO_PICK_START"], r"C:\start")      # passed by environment, never quoted in
        self.assertNotIn(r"C:\start", cmd[-1])
        self.assertTrue(kw["capture_output"])
        self.assertEqual(kw["timeout"], fp.TIMEOUT_S)

    def test_cancel_gives_cancelled(self):
        self.assertEqual(fp.pick_folder(runner=fake_run(b""), platform="win32").status, "cancelled")

    def test_failures_give_unavailable_never_raise(self):
        def boom(exc):
            def run(*a, **k):
                raise exc
            return run
        for runner in (boom(FileNotFoundError("powershell")), boom(subprocess.TimeoutExpired("powershell", 1)),
                       boom(PermissionError()), fake_run(b"", returncode=1)):
            self.assertEqual(fp.pick_folder(runner=runner, platform="win32").status, "unavailable")
        self.assertEqual(fp.pick_folder(runner=fake_run(b"C:\\x"), platform="darwin").status, "unavailable")


class TestPreview(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "Perspectieven Testwijk"
        for sub, n in (("Perspectief Expert", 3), ("Perspectief Bewoners", 1), ("Perspectief Data", 2)):
            (self.root / sub).mkdir(parents=True)
            for i in range(n):
                (self.root / sub / f"f{i}.xlsx").write_bytes(b"x")
        (self.root / "Perspectief Data" / "kaarten").mkdir()
        (self.root / "Perspectief Data" / "kaarten" / "k.png").write_bytes(b"x")
        (self.root / "Perspectief Expert" / "~$f0.xlsx").write_bytes(b"x")      # Excel lock file: not counted
        (self.root / "route.pdf").write_bytes(b"x")

    def test_wijkscan_counts_per_perspective(self):
        pv = fp.folder_preview(f'"{self.root}"')                 # quotes from "Copy as path" are accepted
        self.assertTrue(pv.exists and pv.wijkscan)
        self.assertEqual(pv.name, "Perspectieven Testwijk")
        self.assertEqual(dict(pv.groups), {"Perspectief Bewoners": 1, "Perspectief Data": 3, "Perspectief Expert": 3})
        self.assertEqual((pv.loose_files, pv.total), (1, 8))
        text = "\n".join(fp.preview_lines(pv))
        self.assertIn("Wijkscan-map", text)
        self.assertIn("Perspectief Data: 3 bestanden", text)
        self.assertIn("Perspectief Bewoners: 1 bestand\n", text + "\n")

    def test_missing_and_flat_folders(self):
        self.assertFalse(fp.folder_preview(str(self.root / "bestaat-niet")).exists)
        self.assertIn("niet gevonden", fp.preview_lines(fp.folder_preview(str(self.root / "bestaat-niet")))[0])
        pv = fp.folder_preview(str(self.root / "Perspectief Expert"))
        self.assertFalse(pv.wijkscan)
        self.assertEqual((pv.loose_files, pv.groups), (3, []))


try:
    from streamlit.testing.v1 import AppTest
except ImportError:  # pragma: no cover
    AppTest = None

APP = str(Path(__file__).resolve().parents[1] / "src" / "ui" / "streamlit_app.py")


@unittest.skipIf(AppTest is None, "streamlit not installed")
class TestTab1Button(unittest.TestCase):
    def setUp(self):
        self.ws = Path(tempfile.mkdtemp()) / "ws"
        self.data = Path(tempfile.mkdtemp()) / "Perspectieven Testwijk"
        (self.data / "Perspectief Expert").mkdir(parents=True)
        (self.data / "Perspectief Expert" / "a.xlsx").write_bytes(b"x")
        os.environ["INNO_WORKSPACE"] = str(self.ws)
        os.environ.pop("INNO_DATA_DIR", None)

    def run_app(self, result):
        at = AppTest.from_file(APP, default_timeout=60)
        at.run()
        with mock.patch("app.folder_picker.pick_folder", return_value=result):
            next(b for b in at.button if b.label == "Kies map…").click().run()
        self.assertFalse(at.exception, at.exception)
        return at

    def test_chosen_folder_fills_the_box_and_shows_the_preview(self):
        at = self.run_app(fp.PickResult("chosen", str(self.data)))
        self.assertEqual(at.text_input(key="data_folder").value, str(self.data))
        md = "\n".join(m.value for m in at.markdown)
        self.assertIn("Perspectieven Testwijk", md)
        self.assertIn("Perspectief Expert: 1 bestand", md)
        self.assertFalse(next(b for b in at.button if b.label == "Inlezen").disabled)

    def test_unavailable_shows_the_fallback_not_an_error(self):
        at = self.run_app(fp.PickResult("unavailable", reason="test"))
        self.assertTrue(any(fp.FALLBACK in i.value for i in at.info))
        self.assertFalse(at.error)
        self.assertEqual(at.text_input(key="data_folder").value, "")

    def test_cancel_changes_nothing(self):
        at = self.run_app(fp.PickResult("cancelled"))
        self.assertEqual(at.text_input(key="data_folder").value, "")
        self.assertFalse(any(fp.FALLBACK in i.value for i in at.info))


if __name__ == "__main__":
    unittest.main()
