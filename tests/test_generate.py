import json
import unittest
from pathlib import Path

from dv8.generate import generate_patch

ROOT = Path(__file__).resolve().parents[1]


class GenerateTests(unittest.TestCase):
    def test_example_profile_emits_patch(self):
        profile = json.loads((ROOT / "examples" / "example-profile.json").read_text(encoding="utf-8"))
        js = generate_patch(profile)
        self.assertIn("__DV8_PATCH__", js)
        self.assertIn("Example GPU", js)
        self.assertIn("PLACEHOLDER_20x20", js)
        self.assertNotIn("__NAV__", js)
        self.assertNotIn("hcaptcha", js.lower())
        self.assertNotIn("riot", js.lower())


if __name__ == "__main__":
    unittest.main()
