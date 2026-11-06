"""Regression checks using an isolated library. No API credentials required."""
import io
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from streamlit.testing.v1 import AppTest

from backend import config, storage
from backend.edit_engine import EditEngine, synthesize_prompt_with_llm
from backend.search_engine import SearchEngine

ROOT = Path(__file__).resolve().parents[1]


class Workflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        # Point only photo data at the fixture. UI resources use the real app files.
        for folder in ("versions", "originals", "thumbnails"):
            (base / folder).mkdir()
        self.library = storage.StorageManager(base / "metadata.json")
        for mock in (
            patch.multiple(storage, BASE_DIR=base, VERSIONS_DIR=base / "versions",
                           ORIGINALS_DIR=base / "originals", THUMBNAILS_DIR=base / "thumbnails"),
            patch.object(storage, "StorageManager", return_value=self.library),
            patch.object(config, "BASE_DIR", base),
            patch.object(config, "OPENAI_API_KEY", ""),
            patch.object(config, "GEMINI_API_KEY", ""),
        ):
            mock.start()
            self.addCleanup(mock.stop)
        for name in ("assets", "docs"):
            shutil.copytree(ROOT / name, base / name)

    def test_presets_and_search(self):
        sample = Image.new("RGB", (110, 88), (182, 123, 49))
        self.library.add_original_image(sample, "dog.jpg", tags=["golden retriever"])
        self.assertTrue(SearchEngine().search("dogs", self.library.get_all_images()))
        engine = EditEngine()
        for key in config.PRESET_EDITS:
            with self.subTest(preset=key):
                photo, prompt, model = engine.apply_preset(sample, key)
                self.assertEqual(photo.size, sample.size)
                self.assertTrue(prompt and model)

    def test_local_mode_stays_offline(self):
        with patch("requests.post") as post:
            synthesize_prompt_with_llm("warm colors", "a park", provider="local",
                                       openai_key="unused", gemini_key="unused")
            post.assert_not_called()

    def test_custom_endpoint_and_fallback(self):
        endpoint = "https://example.invalid/v1"
        photo = Image.new("RGB", (60, 60))
        with patch("requests.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {
                "choices": [{"message": {"content": '{"engineered_prompt":"soft light"}'}}]
            }
            post.return_value.raise_for_status.side_effect = ValueError("mock generation failure")
            result = EditEngine().apply_custom_instruction(
                photo, "warm light", engine_mode="openai", openai_key="mock", base_url=endpoint,
            )
            self.assertEqual(result["engineered_prompt"], "soft light")
            self.assertEqual(result["edited_image"].size, photo.size)
            self.assertEqual([c.args[0] for c in post.call_args_list],
                             [endpoint + "/chat/completions", endpoint + "/images/generations"])

    def test_gemini_selection(self):
        with patch("requests.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {
                "candidates": [{"content": {"parts": [{"text": '{"engineered_prompt":"sunrise"}'}]}}]
            }
            result = synthesize_prompt_with_llm(
                "warm light", "beach", provider="gemini", gemini_key="mock", openai_key="unused",
            )
            self.assertEqual(result["engineered_prompt"], "sunrise")
            post.assert_called_once()
            self.assertTrue(post.call_args.args[0].startswith("https://generativelanguage.googleapis.com/"))

    def test_import_edit_restore_and_delete(self):
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25)
        at.session_state["dialog"] = ("import", "")
        at.run()
        self.assertFalse(at.exception)
        content = io.BytesIO()
        Image.new("RGB", (120, 90), (80, 160, 120)).save(content, "PNG")
        at.file_uploader[0].upload("dog.png", content.getvalue(), "image/png").run()
        next(b for b in at.button if b.label == "Add to library").click().run()
        self.assertFalse(at.exception)
        record, = self.library.get_all_images()
        photo_id = record["id"]
        self.assertTrue(record["tags"])
        at.session_state["page"] = "Editor"
        at.run()
        self.assertFalse(at.exception)
        at.button(key="look_golden_hour").click().run()
        self.assertFalse(at.exception)
        at.button(key="idea_Neon").click().run()
        self.assertIn("neon", at.text_area[0].value)
        next(b for b in at.button if b.label == "Apply edit").click().run()
        self.assertFalse(at.exception)
        edited = self.library.get_image(photo_id)
        self.assertEqual(len(edited["versions"]), 3)
        self.assertEqual(edited["versions"][2]["parent_version_id"], photo_id + "_v1")
        next(b for b in at.button if b.label == "View history").click().run()
        self.assertFalse(at.exception)
        at.button(key="restore_" + photo_id + "_v0").click().run()
        restored = self.library.get_image(photo_id)
        self.assertEqual(restored["current_version_id"], photo_id + "_v0")
        self.assertEqual(len(restored["versions"]), 3)
        for v in restored["versions"]:
            self.assertTrue(self.library.get_version_image_path(v).exists())
        at.session_state["page"] = "Library"
        at.session_state["dialog"] = ("options", photo_id)
        at.run()
        at.button(key="delete_" + photo_id).click().run()
        self.assertFalse(at.exception)
        self.assertEqual(self.library.get_all_images(), [])
