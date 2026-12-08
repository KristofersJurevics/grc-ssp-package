"""Offline regression tests for the package's relative-link checker."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_links


class LinkChecks(unittest.TestCase):
    def check(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, text in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            output = io.StringIO()
            with patch.object(check_links, "ROOT", root), contextlib.redirect_stdout(output):
                rc = check_links.main()
            return rc, output.getvalue()

    def test_existing_file_with_missing_fragment_fails(self):
        rc, output = self.check({"README.md": "[control](ssp/SSP.md#ac-6-least-privilege)",
                                 "ssp/SSP.md": "# AC-7 Other control\n"})
        self.assertEqual(rc, 1)
        self.assertIn("ssp/SSP.md#ac-6-least-privilege", output)

    def test_same_file_missing_fragment_fails(self):
        rc, output = self.check({"README.md": "# Overview\n[bad](#missing)\n"})
        self.assertEqual(rc, 1)
        self.assertIn("#missing", output)

    def test_existing_headings_duplicates_and_encoded_fragment(self):
        rc, output = self.check({"README.md": "# Overview\n[self](#overview) [other](sub/page.md#caf%C3%A9-notes)\n"
                                 "[duplicate](sub/page.md#repeat-1) [collision](sub/page.md#repeat-1-1)\n",
                                 "sub/page.md": "# Café: Notes!\n## Repeat\n## Repeat\n## Repeat-1\n"})
        self.assertEqual(rc, 0, output)

    def test_fenced_heading_is_not_an_anchor(self):
        for fence in ("```", "~~~~"):
            with self.subTest(fence=fence):
                rc, output = self.check({"README.md": f"{fence}markdown\n# Not a heading\n{fence}\n[bad](#not-a-heading)\n"})
                self.assertEqual(rc, 1, output)

    def test_inline_markup_and_setext_headings(self):
        rc, output = self.check({"README.md": "# Use `control_id` and **roles**\n"
                                 "[first](#use-control_id-and-roles)\n"
                                 "Second section\n--------------\n[second](#second-section)\n"})
        self.assertEqual(rc, 0, output)

    def test_missing_files_still_fail_and_external_links_are_offline(self):
        rc, output = self.check({"README.md": "[bad](missing.md) [external](https://example.com/#missing)\n"})
        self.assertEqual(rc, 1)
        self.assertIn("1 relative links checked, 1 broken", output)


if __name__ == "__main__":
    unittest.main()
