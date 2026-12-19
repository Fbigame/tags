import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import publish_release as release


class PublishTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.dist = Path(directory.name)
        self.tag = "v0.1.100"
        self.sha = "a" * 40
        version = self.dist / "VERSION"
        version.write_text("0.1.100\n")
        current = {"version": "0.1.100", "schemaVersion": 1,
                   "tags": [{"id": 1}, {"id": 2, "slug": "new"}, {"id": 3}]}
        (self.dist / "tags.json").write_text(json.dumps(current))
        self.releases = ""
        self.refs = ""
        self.calls = []
        for name, obj in (("VERSION", version), ("gh", self.fake_gh)):
            mock = patch.object(release, name, obj)
            mock.start()
            self.addCleanup(mock.stop)

    def fake_gh(self, *args):
        self.calls.append(args)
        if args[:2] == ("api", "--paginate"):
            return self.releases
        if args[0] == "api":
            return self.refs
        if args[:2] == ("release", "download"):
            self.assertEqual(args[2], "v0.1.99")
            old = {"version": "0.1.99", "tags": [{"id": 4}, {"id": 1}, {"id": 2, "slug": "old"}]}
            (Path(args[-1]) / "tags.json").write_text(json.dumps(old))
        else:
            self.assertEqual(args[:2], ("release", "create"))
        return ""

    def test_first_release(self):
        release.publish(self.tag, self.sha, self.dist)
        command = self.calls[-1]
        self.assertEqual(command[:5], ("release", "create", self.tag, "--target", self.sha))
        self.assertIn("首次发布", command[command.index("--notes") + 1])
        self.assertEqual([Path(p).name for p in command[-4:]], list(release.ASSETS))

    def test_summary_uses_latest_stable_dataset(self):
        self.releases = ("v0.1.102\ttrue\tfalse\nv0.1.101\tfalse\ttrue\n"
                         "v0.1.99\tfalse\tfalse\nv0.1.9\tfalse\tfalse")
        release.publish(self.tag, self.sha, self.dist)
        command = self.calls[-1]
        for text in ("v0.1.99", "新增 1 条", "更新 1 条", "删除 1 条"):
            self.assertIn(text, command[command.index("--notes") + 1])

    def test_duplicate_and_conflicts_never_upload(self):
        self.releases = "v0.1.100\tfalse\tfalse"
        release.publish(self.tag, self.sha, self.dist)
        for self.releases, self.refs in [
            ("v0.1.100\ttrue\tfalse", ""),
            ("v0.1.101\tfalse\tfalse", ""),
            ("", "refs/tags/v0.1.100"),
        ]:
            with self.assertRaises(ValueError):
                release.publish(self.tag, self.sha, self.dist)
        self.assertTrue(all(call[0] == "api" for call in self.calls))

    def test_wrong_dataset_stops_before_remote_access(self):
        (self.dist / "tags.json").write_text('{"version":"0.1.99"}')
        with self.assertRaises(ValueError):
            release.publish(self.tag, self.sha, self.dist)
        self.assertFalse(self.calls)
