"""The review screen runs without errors on a synthetic workspace; the expert switch hides the research tabs."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from buurtscan_fixtures import has_docx, write_case_folder  # noqa: E402
from app import jobs  # noqa: E402
from app.services import Workspace  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "src" / "ui" / "streamlit_app.py")
CASE = "testwijk-teststad"

try:
    from streamlit.testing.v1 import AppTest
except ImportError:  # pragma: no cover
    AppTest = None


@unittest.skipIf(AppTest is None, "streamlit not installed")
class TestApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = write_case_folder(Path(tempfile.mkdtemp()) / "data", with_docx=has_docx())
        cls.ws_dir = Path(tempfile.mkdtemp()) / "ws"
        ws = Workspace(cls.ws_dir)
        ws.ingest(str(root))
        job = jobs.start_job(ws, CASE, None, "template", "v3", ["Sporten", "Conclusies"], launch=False)
        jobs.run_job(ws, job["job_id"])

    def app(self, expert=False):
        os.environ["INNO_WORKSPACE"] = str(self.ws_dir)
        at = AppTest.from_file(APP, default_timeout=60)
        at.run()
        if expert:
            at.sidebar.checkbox[0].check().run()
        return at

    def test_normal_flow_has_four_tabs_and_no_errors(self):
        at = self.app()
        self.assertFalse(at.exception, at.exception)
        labels = [t.label for t in at.tabs]                     # top-level and nested tabs, in page order
        top = [x for x in labels if x[:1].isdigit()]
        self.assertEqual(top, ["1 · Data", "2 · Concept maken", "3 · Beoordelen", "4 · Exporteren"])
        self.assertFalse(any(t.label.startswith(("5 ·", "6 ·", "1b ·")) for t in at.tabs))
        self.assertTrue(any("Rapport klaar" in s.value for s in at.success))          # the finished job, tab 2

    def test_expert_mode_shows_research_tabs(self):
        at = self.app(expert=True)
        self.assertFalse(at.exception, at.exception)
        labels = [t.label for t in at.tabs]
        for t in ("1b · Afbeeldingen", "5 · Rapport per model", "6 · Experimenten"):
            self.assertIn(t, labels)

    def test_staged_is_the_default_and_e4_is_offered(self):
        at = self.app()
        radio = next(r for r in at.radio if r.key == "job_pipe")
        self.assertEqual(radio.value, "staged")
        self.assertEqual(radio.options, ["Per perspectief + synthese (aanbevolen)", "Per perspectief + controle",
                                         "Eén opdracht per onderdeel", "Sjabloon zonder taalmodel"])

    def test_a_running_f5_disables_the_model_buttons_but_not_the_template(self):
        import json
        ws = Workspace(self.ws_dir)
        ws.p("laatste_naam.txt").write_text("Tester", encoding="utf-8")
        lock = ws.p(jobs.F5_LOCK)

        def start_button(at):
            return next(b for b in at.button if b.label == "Start volledig rapport")
        try:
            self.assertFalse(start_button(self.app()).disabled)                # no lock: the model may run
            lock.write_text("﻿" + json.dumps({"pid": os.getpid(), "started": "2026-12-03T10:00:00"}),
                            encoding="utf-8")                                  # like PowerShell 5.1, with a BOM
            at = self.app()
            self.assertTrue(start_button(at).disabled)
            self.assertTrue(any(jobs.F5_BUSY in w.value for w in at.warning))
            gen = next(b for b in at.button if b.label == "Concept genereren")
            self.assertTrue(gen.disabled)
            next(r for r in at.radio if r.key == "job_pipe").set_value("template").run()
            self.assertFalse(start_button(at).disabled)                        # the template needs no model

            next(c for c in at.checkbox if c.label == "Expertmodus").check().run()     # tab 1b: images
            analyse = lambda: next(b for b in at.button if b.label == "Afbeeldingen analyseren")  # noqa: E731
            self.assertFalse(analyse().disabled)                               # map measurement: no model
            at.selectbox(key="img_vision_model").set_value("vision_qwen25vl").run()
            self.assertTrue(analyse().disabled)                                # a vision model: blocked
        finally:
            lock.unlink(missing_ok=True)
            ws.p("laatste_naam.txt").unlink(missing_ok=True)

    def test_image_reading_waits_while_the_writing_model_is_loaded(self):
        from unittest import mock
        with mock.patch.object(Workspace, "ollama_loaded", staticmethod(lambda timeout=2.0: ["qwen2.5:7b"])):
            at = self.app(expert=True)
            at.selectbox(key="img_vision_model").set_value("vision_qwen25vl").run()
            analyse = next(b for b in at.button if b.label == "Afbeeldingen analyseren")
            self.assertTrue(analyse.disabled)
            self.assertTrue(any("schrijfmodel is nog geladen" in w.value for w in at.warning))
        with mock.patch.object(Workspace, "ollama_loaded", staticmethod(lambda timeout=2.0: ["qwen2.5vl:7b"])):
            at = self.app(expert=True)
            at.selectbox(key="img_vision_model").set_value("vision_qwen25vl").run()
            self.assertFalse(next(b for b in at.button if b.label == "Afbeeldingen analyseren").disabled)

    def test_only_non_vision_models_count_as_writing_models(self):
        from unittest import mock
        ws = Workspace(self.ws_dir)
        with mock.patch.object(Workspace, "ollama_loaded", staticmethod(lambda timeout=2.0: ["qwen2.5:7b", "qwen2.5vl:7b"])):
            self.assertEqual(ws.writing_models_loaded(), ["qwen2.5:7b"])
        with mock.patch.object(Workspace, "ollama_loaded", staticmethod(lambda timeout=2.0: None)):
            self.assertEqual(ws.writing_models_loaded(), [])


if __name__ == "__main__":
    unittest.main()
