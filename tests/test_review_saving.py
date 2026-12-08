"""Demo item 2: every review decision is on disk at once (crash-safe), confirmed on screen, and counted.
Synthetic workspace only (template drafts, no model)."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from buurtscan_fixtures import has_docx, write_case_folder  # noqa: E402
from app import jobs  # noqa: E402
from app.services import Workspace  # noqa: E402

CASE = "testwijk-teststad"
APP = str(Path(__file__).resolve().parents[1] / "src" / "ui" / "streamlit_app.py")

try:
    from streamlit.testing.v1 import AppTest
except ImportError:  # pragma: no cover
    AppTest = None


def make_workspace() -> tuple[Path, str]:
    root = write_case_folder(Path(tempfile.mkdtemp()) / "data", with_docx=has_docx())
    ws_dir = Path(tempfile.mkdtemp()) / "ws"
    ws = Workspace(ws_dir)
    ws.ingest(str(root))
    job = jobs.start_job(ws, CASE, None, "template", "v3", ["Sporten", "Conclusies"], launch=False)
    jobs.run_job(ws, job["job_id"])
    run_id = ws.report_runs(CASE)[0]["run_id"]
    ws.adopt_report_run(CASE, run_id, "Tester")
    return ws_dir, run_id


class TestSavedAtOnce(unittest.TestCase):
    def setUp(self):
        self.ws_dir, self.run_id = make_workspace()
        self.ws = Workspace(self.ws_dir)

    def test_each_decision_is_on_disk_before_the_next(self):
        s = self.ws.session(CASE, "Sporten")
        cids = sorted(s.states())[:3]
        for n, cid in enumerate(cids, start=1):
            s.reject(cid, actor="Tester")
            self.ws.save_session(s)
            fresh = Workspace(self.ws_dir).session(CASE, "Sporten")          # as after a restart: read from disk
            on_disk = {c for c, st in fresh.states().items() if st.status == "rejected"}
            self.assertEqual(on_disk, set(cids[:n]))
            self.assertEqual(self.ws.saved_events(CASE, "Sporten"), len(s.events))
            self.assertFalse(fresh.verify_chain())
        self.assertEqual(self.ws.review_progress(CASE)["Sporten"][0], 3)

    def test_save_is_flushed_to_disk_and_swapped_in(self):
        s = self.ws.session(CASE, "Sporten")
        s.reject(sorted(s.states())[0], actor="Tester")
        with mock.patch("app.services.os.fsync", wraps=os.fsync) as fsync, \
                mock.patch("app.services.os.replace", wraps=os.replace) as replace:
            self.ws.save_session(s)
        self.assertEqual(fsync.call_count, 1)
        src, dst = replace.call_args[0]
        self.assertEqual(Path(dst), self.ws.session_path(CASE, "Sporten"))
        self.assertTrue(str(src).endswith(".tmp"))
        self.assertFalse(Path(src).exists())

    def test_a_failed_write_keeps_the_previous_file_whole(self):
        path = self.ws.session_path(CASE, "Sporten")
        before = path.read_bytes()
        s = self.ws.session(CASE, "Sporten")
        s.reject(sorted(s.states())[0], actor="Tester")
        with mock.patch("app.services.os.replace", side_effect=OSError("disk gone")):
            with self.assertRaises(OSError):
                self.ws.save_session(s)
        self.assertEqual(path.read_bytes(), before)
        json.loads(path.read_text(encoding="utf-8"))                         # still valid JSON

    def test_progress_and_adopt_detection(self):
        prog = self.ws.review_progress(CASE)
        self.assertEqual(set(prog), {"Sporten", "Conclusies"})
        self.assertTrue(all(done == 0 for done, _ in prog.values()))
        self.assertGreater(prog["Sporten"][1], 0)
        self.assertTrue(self.ws.sessions_from_run(CASE, self.run_id))
        self.assertFalse(self.ws.sessions_from_run(CASE, "no-such-run"))


@unittest.skipIf(AppTest is None, "streamlit not installed")
class TestScreen(unittest.TestCase):
    def setUp(self):
        self.ws_dir, self.run_id = make_workspace()
        (self.ws_dir / "laatste_naam.txt").write_text("Tester", encoding="utf-8")
        os.environ["INNO_WORKSPACE"] = str(self.ws_dir)

    def app(self):
        at = AppTest.from_file(APP, default_timeout=60)
        at.run()
        at.selectbox(key="rev_section").set_value("Sporten").run()
        return at

    def test_a_click_is_saved_toasted_and_counted(self):
        at = self.app()
        ws = Workspace(self.ws_dir)
        total = ws.review_progress(CASE)["Sporten"][1]
        btn = next(b for b in at.button if b.label == "Verwijderen")
        cid = btn.key.split("_", 2)[2]
        btn.click().run()
        self.assertFalse(at.exception, at.exception)
        st_ = Workspace(self.ws_dir).session(CASE, "Sporten").states()[cid]          # on disk, no other step
        self.assertEqual(st_.status, "rejected")
        self.assertTrue(any("opgeslagen" in t.value and cid in t.value for t in at.toast))
        md = "\n".join(m.value for m in at.markdown)
        self.assertIn("🗑️ verwijderd · 💾 opgeslagen", md)
        captions = "\n".join(c.value for c in at.caption)
        self.assertIn(f"**Sporten** 1 van {total}", captions)
        self.assertIn("Conclusies 0 van 0 ✅", captions)

    def test_adopting_again_needs_a_confirmation_once_there_are_decisions(self):
        at = self.app()
        self.assertFalse(at.button(key="adopt_btn").disabled)                     # no decisions yet
        next(b for b in at.button if b.label == "Verwijderen").click().run()
        self.assertTrue(at.button(key="adopt_btn").disabled)
        self.assertTrue(any("1 beslissing" in w.value for w in at.warning))
        at.checkbox(key="adopt_confirm").check().run()
        self.assertFalse(at.button(key="adopt_btn").disabled)


if __name__ == "__main__":
    unittest.main()
