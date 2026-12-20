import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import build_tags
import generate_tags


class BuildTagsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name)
        self.output = self.source / "dist/tags.json"

    def write(self, name, content):
        (self.source / name).write_text(content, encoding="utf-8")

    def run_cli(self, *args):
        stderr = io.StringIO()
        with patch.multiple(build_tags, SOURCE=self.source, OUTPUT=self.output):
            with redirect_stderr(stderr), redirect_stdout(io.StringIO()):
                status = build_tags.main(args)
        return status, stderr.getvalue()

    def test_build_and_check(self):
        self.write("10.yaml", "id: 10\nslug: ten\nappearInStaticData: true\n")
        self.write("2.yaml", "id: 2\nslug: two\ndescription: <TODO>\n")
        self.write("0.yaml", "id: 0\nslug: zero\ndescription: 零\nappearInStaticData: false\n")
        status, warning = self.run_cli("--check")
        self.assertEqual(status, 0)
        self.assertIn("1 条缺少描述，1 条省略", warning)
        self.assertFalse(self.output.parent.exists())
        self.assertEqual(self.run_cli("--version", "1.2.3")[0], 0)
        data = self.output.read_bytes()
        self.assertEqual(json.loads(data), {
            "schemaVersion": 1,
            "version": "1.2.3",
            "tags": [
                {"id": 0, "slug": "zero", "description": "零", "appearInStaticData": False},
                {"id": 2, "slug": "two"},
                {"id": 10, "slug": "ten", "appearInStaticData": True},
            ],
        })
        self.assertEqual(self.run_cli("--version", "1.2.3")[0], 0)
        self.assertEqual(self.output.read_bytes(), data)
        self.write("2.yaml", "id: 2")
        self.assertEqual(self.run_cli()[0], 1)
        self.assertEqual(self.output.read_bytes(), data)

    def test_review_markers_defer_release_until_all_descriptions_are_filled(self):
        report = self.source / "pending.md"
        args = ("--pending-report", str(report))
        generated = generate_tags.render_tag(47, ["ATK"], True)
        self.write("47.yaml", generated)
        self.write("5.yaml", 'id: 5\nslug: five\ndescription: "  "')
        self.write("2.yaml", "id: 2\nslug: two\ndescription: <TODO>")
        self.write("3.yaml", "id: 3\nslug: three")
        status, warning = self.run_cli(*args)
        self.assertEqual(status, 0)
        self.assertIn("暂缓发布", warning)
        self.assertEqual(report.read_text(), "- `data/tags/5.yaml`\n- `data/tags/47.yaml`\n")
        data = json.loads(self.output.read_bytes())
        self.assertTrue(all("description" not in tag for tag in data["tags"]))

        self.write("5.yaml", "id: 5\nslug: five\ndescription: 已确认")
        self.assertEqual(self.run_cli(*args)[0], 0)
        self.assertEqual(report.read_text(), "- `data/tags/47.yaml`\n")
        for unfinished in ("", "暂定攻击力 <REVIEW_REQUIRED>"):
            self.write("47.yaml", generated.replace("<REVIEW_REQUIRED>", unfinished))
            self.assertEqual(self.run_cli(*args)[0], 0)
            self.assertEqual(report.read_text(), "- `data/tags/47.yaml`\n")
            self.assertNotIn("<REVIEW_REQUIRED>", self.output.read_text())
        self.write("47.yaml", generated.replace("<REVIEW_REQUIRED>", "表示攻击力。"))
        self.assertEqual(self.run_cli(*args)[0], 0)
        self.assertEqual(report.read_text(), "")
        ready = json.loads(self.output.read_bytes())
        self.assertEqual(ready["version"], data["version"])
        self.assertEqual(ready["tags"][-1]["description"], "表示攻击力。")

    def test_invalid_entries(self):
        self.assertEqual(self.run_cli()[0], 1)
        for extra, error in [
            ("value: [", "1.yaml"),
            ("slug: duplicate", "duplicate key"),
            ("value: {type: integer, type: boolean}", "duplicate key"),
            ("mode: invalid", "$.mode"),
            ("description: false", "$.description"),
            ("value: {min: 2, max: 1}", "value.min"),
            ("value: {min: .inf}", "1.yaml"),
            ("value: {type: enum, members: [{value: 2, name: A}, {value: 1, name: B}]}", "value.members"),
            ("history: [{build: 1, enumName: A}, {build: 1, enumName: B}]", "history"),
        ]:
            with self.subTest(extra=extra):
                self.write("1.yaml", f"id: 1\nslug: one\n{extra}\n")
                status, message = self.run_cli()
                self.assertEqual(status, 1)
                self.assertIn(error, message)
                self.assertFalse(self.output.exists())

    def test_conflicts_report_both_files(self):
        self.write("1.yaml", "id: 1\nslug: one\nenumName: ONE")
        self.write("2.yaml", "id: 1\nslug: one\nenumName: ONE")
        status, message = self.run_cli()
        self.assertEqual(status, 1)
        for part in ("文件名", "1.yaml", "2.yaml", "id 1", "slug 'one'", "enumName 'ONE'"):
            self.assertIn(part, message)

    def test_dataset_schema(self):
        self.write("1.yaml", "id: 1\nslug: one")
        self.assertEqual(self.run_cli("--check", "--version", "")[0], 1)
        _, validator = build_tags.validators()
        self.assertFalse(validator.is_valid({"schemaVersion": 1, "version": "1", "tags": [{"id": 1}]}))

    def test_value_encoding_defaults_to_integer(self):
        schema = json.loads((build_tags.ROOT / "schema/tag.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(schema["$defs"]["valueEncoding"]["default"], "integer")
        self.write("1.yaml", "id: 1\nslug: one\nvalue:\n  type: boolean\n")
        self.assertEqual(self.run_cli("--check")[0], 0)
        self.write("1.yaml", "id: 1\nslug: one\nvalue:\n  encoding: integer\n  type: boolean\n")
        self.assertEqual(self.run_cli("--check")[0], 0)

    def test_members_only_for_enum(self):
        self.write("1.yaml", "id: 1\nslug: one\nvalue:\n  type: boolean\n  members: [{value: 1, name: A}]\n")
        status, message = self.run_cli("--check")
        self.assertEqual(status, 1)
        self.assertIn("value", message)

    def test_enum_aliases_and_note(self):
        self.write(
            "1.yaml",
            "id: 1\nslug: one\nenumName: ONE\nenumAliases:\n  - OLD_ONE\n"
            "note: 从名称推断，待代码确认。\n",
        )
        self.assertEqual(self.run_cli("--check")[0], 0)
        for extra, error in [
            ("enumName: ONE\nenumAliases: [ONE]", "enumAliases"),
            ("enumAliases: [OLD_ONE]", "enumName"),
            ("enumName: ONE\nenumAliases: [OLD_ONE, OLD_ONE]", "enumAliases"),
            ("note: ''", "$.note"),
            ("note: [text]", "$.note"),
        ]:
            with self.subTest(extra=extra):
                self.write("1.yaml", f"id: 1\nslug: one\n{extra}\n")
                status, message = self.run_cli("--check")
                self.assertEqual(status, 1)
                self.assertIn(error, message)

    def test_enum_names_and_aliases_are_unique_across_entries(self):
        self.write("1.yaml", "id: 1\nslug: one\nenumName: ONE\nenumAliases: [OLD]\n")
        for name in ("enumName: OLD", "enumName: TWO\nenumAliases: [OLD]", "enumName: TWO\nenumAliases: [ONE]"):
            with self.subTest(name=name):
                self.write("2.yaml", f"id: 2\nslug: two\n{name}\n")
                status, message = self.run_cli("--check")
                self.assertEqual(status, 1)
                self.assertIn("重复", message)
