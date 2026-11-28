"""Theme choices for unmapped survey questions: stored in the work folder, logged, applied on re-ingest.
Synthetic survey with one extra question that config/survey_mapping.toml does not know."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from buurtscan_fixtures import has_docx, write_case_folder  # noqa: E402
from app import overrides  # noqa: E402
from app.services import Workspace  # noqa: E402
from ingestion import config as cfg  # noqa: E402

CASE = "testwijk-teststad"
NEW_Q = "Hoe vaak bezoekt u de bibliotheek in uw buurt?"


def _folder_with_unmapped_question() -> Path:
    import openpyxl
    root = write_case_folder(Path(tempfile.mkdtemp()) / "data", with_duplicate=False, with_docx=has_docx())
    path = next(root.glob("Vragenlijst*.xlsx"))
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    ws["T1"], ws["T2"], ws["U2"] = NEW_Q, "Wekelijks", "Nooit"          # two answer columns, merged header
    ws.merge_cells("T1:U1")
    for row, ans in zip(range(3, 7), ("Wekelijks", "Nooit", "Nooit", None)):
        if ans:
            ws.cell(row=row, column=20 if ans == "Wekelijks" else 21, value=ans)
    ws["T8"], ws["U8"] = 1, 2                                            # column totals in the footer row
    wb.save(path)
    return root


class TestOverrides(unittest.TestCase):
    def setUp(self):
        self.env = os.environ.get("INNO_CONFIG_DIR")

    def tearDown(self):
        if self.env is None:
            os.environ.pop("INNO_CONFIG_DIR", None)
        else:
            os.environ["INNO_CONFIG_DIR"] = self.env
        cfg._load.cache_clear()

    def test_choice_is_stored_logged_and_applied_on_reingest(self):
        data = _folder_with_unmapped_question()
        ws = Workspace(Path(tempfile.mkdtemp()) / "ws")
        ws.ingest(str(data))
        before = overrides.unmapped_questions(ws, CASE)
        self.assertEqual([q["question_key"] for q in before], [NEW_Q], before)
        self.assertNotIn("Bibliotheek", " ".join(e.statement for e in ws.evidence(CASE)["Ontmoeten"].items))

        entry = overrides.propose(ws, NEW_Q, before[0]["item"], "Ontmoeten", "bezoek aan de bibliotheek", "Tester")
        self.assertEqual(entry["status"], "proposed by Tester")
        text = ws.p(overrides.FILE).read_text(encoding="utf-8")
        self.assertIn('status = "proposed by Tester"', text)
        self.assertEqual(Path(os.environ["INNO_CONFIG_DIR"]), ws.p(overrides.EFFECTIVE))
        self.assertFalse((cfg.REPO_ROOT / "config" / overrides.FILE).exists())    # config/ is untouched
        log = overrides.log_entries(ws)
        self.assertEqual([(e["actor"], e["action"], e["theme"]) for e in log], [("Tester", "propose_theme", "Ontmoeten")])
        self.assertEqual(overrides.verify_log(ws), [])

        ws.ingest(str(data))                                     # re-ingest applies the choice
        self.assertEqual(overrides.unmapped_questions(ws, CASE), [])
        ws._packs = {}
        stmts = [e.statement for e in ws.evidence(CASE)["Ontmoeten"].items]
        self.assertTrue(any("bezoek aan de bibliotheek" in s for s in stmts), stmts)

    def test_the_screen_in_tab_1(self):
        try:
            from streamlit.testing.v1 import AppTest
        except ImportError:  # pragma: no cover
            self.skipTest("streamlit not installed")
        import json
        data = _folder_with_unmapped_question()
        ws = Workspace(Path(tempfile.mkdtemp()) / "ws")
        ws.ingest(str(data))
        ws.p("laatste_inlezen.json").write_text(json.dumps({"folder": str(data)}), encoding="utf-8")
        ws.p("laatste_naam.txt").write_text("Tester", encoding="utf-8")
        os.environ["INNO_WORKSPACE"] = str(ws.root)
        app = str(Path(__file__).resolve().parents[1] / "src" / "ui" / "streamlit_app.py")
        at = AppTest.from_file(app, default_timeout=60).run()
        self.assertFalse(at.exception, at.exception)
        self.assertTrue(any("1 vragen uit de bewonersvragenlijst" in w.value for w in at.warning))
        at.selectbox(key="map_theme_0").set_value("Ontmoeten").run()
        at.button(key="map_save_0").click().run()
        self.assertFalse(at.exception, at.exception)
        self.assertEqual(overrides.load(ws)[0]["status"], "proposed by Tester")
        next(b for b in at.button if b.label == "Opnieuw inlezen met deze keuzes").click().run()
        self.assertFalse(at.exception, at.exception)
        self.assertEqual(overrides.unmapped_questions(Workspace(ws.root), CASE), [])
        self.assertFalse(any("vragen uit de bewonersvragenlijst" in w.value for w in at.warning))

    def test_no_overrides_means_config_as_shipped(self):
        ws = Workspace(Path(tempfile.mkdtemp()) / "ws")
        os.environ.pop("INNO_CONFIG_DIR", None)
        self.assertIsNone(overrides.activate(ws))
        self.assertNotIn("INNO_CONFIG_DIR", os.environ)
        self.assertEqual(cfg.config_dir(), cfg.REPO_ROOT / "config")

    def test_an_edited_log_line_is_detected(self):
        ws = Workspace(Path(tempfile.mkdtemp()) / "ws")
        overrides.propose(ws, "Vraag A?", None, "Sporten", "a", "Tester")
        overrides.propose(ws, "Vraag A?", None, "Formeel spelen", "a", "Tester")          # replaced, both logged
        self.assertEqual(len(overrides.load(ws)), 1)
        self.assertEqual(overrides.load(ws)[0]["theme"], "Formeel spelen")
        p = ws.p(*overrides.LOG)
        p.write_text(p.read_text(encoding="utf-8").replace("Sporten", "Ontmoeten"), encoding="utf-8")
        self.assertTrue(overrides.verify_log(ws))

    def test_unknown_theme_or_no_name_is_refused(self):
        ws = Workspace(Path(tempfile.mkdtemp()) / "ws")
        with self.assertRaises(ValueError):
            overrides.propose(ws, "Vraag?", None, "Onzin", "x", "Tester")
        with self.assertRaises(ValueError):
            overrides.propose(ws, "Vraag?", None, "Sporten", "x", " ")


if __name__ == "__main__":
    unittest.main()
