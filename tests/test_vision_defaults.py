"""The app sends images to a vision model at 896 px with 1 sample (measured on CPU, 2 Dec 2026); src/imaging
keeps its own default, and the smaller size applies only while the app runs an analysis. No model is called."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from app import services  # noqa: E402
from imaging import vision  # noqa: E402


class _Stop(Exception):
    pass


class TestVisionDefaults(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual((services.VISION_MAX_SIDE, services.VISION_SAMPLES), (896, 1))

    def test_image_size_applies_only_inside_the_block(self):
        seen = []
        orig = vision.image_bytes

        def spy(path, max_side=1792, box=None):
            seen.append(max_side)
            raise _Stop
        vision.image_bytes = spy
        try:
            read, describe = vision.read_infographic, vision.describe_map
            with services.vision_image_size(896):
                with self.assertRaises(_Stop):
                    vision.describe_map("x.png", None, "t", "m", [])
                with self.assertRaises(_Stop):
                    vision.read_infographic("x.png", None, "t", samples=1)
            self.assertIs(vision.read_infographic, read)                 # restored
            self.assertIs(vision.describe_map, describe)
            with self.assertRaises(_Stop):
                vision.describe_map("x.png", None, "t", "m", [])            # outside: src/imaging's own default
        finally:
            vision.image_bytes = orig
        self.assertEqual(seen, [896, 896, 1792])


if __name__ == "__main__":
    unittest.main()
