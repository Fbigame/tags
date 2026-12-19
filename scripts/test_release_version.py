import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import release_version as version


class VersionTests(unittest.TestCase):
    def test_active_data_build(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / "Data/config/ab/cd" / ("abcd" * 8)
            config.parent.mkdir(parents=True)
            config.write_bytes(b"build-name = 260747_37.2.2\r\n")
            product = root / ".product.db"
            product.write_bytes(b"37.2.2.260747.258741R\0" + b"abcd" * 8)
            self.assertEqual(version.installed_build(root), 260747)
            config.write_bytes(b"build-name = 260263_37.2.2\n")
            with self.assertRaises(ValueError):
                version.installed_build(root)

    def test_update_build_only(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "VERSION"
            version.update(path, 10)
            self.assertEqual(path.read_text(), "0.1.10\n")
            path.write_text("2.3.10\n")
            version.update(path, 11)
            version.update(path, 11)
            with self.assertRaises(ValueError):
                version.update(path, 9)
            self.assertEqual(path.read_text(), "2.3.11\n")

    def test_release_decisions(self):
        self.assertEqual(version.release_tag("0.1.10", None), "v0.1.10")
        self.assertEqual(version.release_tag("0.1.10\n", "0.1.10"), "")
        self.assertEqual(version.release_tag("0.1.10", "0.1.9"), "v0.1.10")
        self.assertEqual(version.release_tag("0.2.10", "0.1.10"), "v0.2.10")
        for invalid in ("0.1.9", "0.2.9", "0.0.11", "0.1.010", "0.1.10+1", "0.1.10\nx"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                version.release_tag(invalid, "0.1.10")

    @patch("release_version.subprocess.check_output")
    def test_retry_unchanged_version_until_tag_exists(self, git):
        git.return_value = b""
        self.assertEqual(version.candidate_tag("0.1.10\n", "0.1.10"), "v0.1.10")
        git.assert_called_once_with(["git", "tag", "--list", "v0.1.10"])
        git.return_value = b"v0.1.10\n"
        self.assertEqual(version.candidate_tag("0.1.10", "0.1.10"), "")
        with self.assertRaises(ValueError):
            version.candidate_tag("0.1.9", "0.1.10")
