import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import generate_tags as tags


class GenerateTagsTests(unittest.TestCase):
    def test_terminal_progress_completes_after_the_last_item(self):
        stderr = io.StringIO()
        with patch.object(tags.sys, "stderr", stderr), patch.object(stderr, "isatty", return_value=True):
            progress = tags.track_progress("写入标签", [47, 99])
            self.assertEqual(next(progress), 47)
            self.assertIn("0/2", stderr.getvalue())
            self.assertEqual(next(progress), 99)
            self.assertNotIn("2/2", stderr.getvalue())
            with self.assertRaises(StopIteration):
                next(progress)
        self.assertIn("[########################] 2/2", stderr.getvalue())
        self.assertTrue(stderr.getvalue().endswith("\n"))

    def test_redirected_progress_uses_complete_lines(self):
        stderr = io.StringIO()
        with patch.object(tags.sys, "stderr", stderr):
            self.assertEqual(list(tags.track_progress("读取 DBF 对象", [47, 99])), [47, 99])
        self.assertNotIn("\r", stderr.getvalue())
        self.assertEqual(stderr.getvalue().splitlines(), ["读取 DBF 对象 0/2", "读取 DBF 对象 2/2"])

    def test_macos_default_install_directory(self):
        self.assertEqual(tags.default_game_dirs("darwin", {}), [Path("/Applications/Hearthstone")])

    def test_windows_detects_complete_install_in_program_files(self):
        with tempfile.TemporaryDirectory() as temp:
            x86 = Path(temp) / "Program Files (x86)" / "Hearthstone"
            x86.mkdir(parents=True)
            program_files = Path(temp) / "Program Files"
            install = program_files / "Hearthstone"
            assembly = install / "Hearthstone_Data/Managed/Assembly-CSharp.dll"
            bundle = install / "Data/Win/dbf.unity3d"
            for path in (assembly, bundle):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            env = {"ProgramFiles(x86)": str(x86.parent), "ProgramFiles": str(program_files)}
            with patch.object(tags.sys, "platform", "win32"), patch.dict(tags.os.environ, env, clear=True):
                self.assertEqual(tags.select_inputs(None), (assembly.resolve(), bundle.resolve()))
                with self.assertRaisesRegex(FileNotFoundError, "Manual Install"):
                    tags.select_inputs(Path(temp) / "Manual Install")

    def test_missing_defaults_point_to_game_dir_option(self):
        with tempfile.TemporaryDirectory() as temp:
            env = {"ProgramFiles(x86)": temp, "ProgramFiles": temp}
            with patch.object(tags.sys, "platform", "win32"), patch.dict(tags.os.environ, env, clear=True):
                with self.assertRaisesRegex(FileNotFoundError, "--game-dir"):
                    tags.select_inputs(None)

    def test_install_layouts(self):
        for assembly, bundle, app in (
            ("Hearthstone.app/Contents/Resources/Data/Managed/Assembly-CSharp.dll",
             "Data/OSX/dbf.unity3d", "Hearthstone.app"),
            ("Hearthstone_Data/Managed/Assembly-CSharp.dll", "Data/Win/dbf.unity3d", None),
        ):
            with self.subTest(assembly=assembly), tempfile.TemporaryDirectory() as temp:
                root = Path(temp) / "Hearthstone Install"
                for path in (root / assembly, root / bundle):
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.touch()
                self.assertEqual(tags.find_inputs(root), (root / assembly, root / bundle))
                if app:
                    self.assertEqual(tags.find_inputs(root / app), (root / assembly, root / bundle))

    def test_parse_enum_keeps_aliases_by_numeric_id(self):
        source = """public enum GAME_TAG
{
    TAG_NOT_SET = 0,
    ATK = 47,
    ATTACK = 47,
    HEALTH = 45
}
"""
        self.assertEqual(tags.parse_enum(source), {0: ["TAG_NOT_SET"], 47: ["ATK", "ATTACK"], 45: ["HEALTH"]})

    def test_parse_enum_fails_on_unsupported_member(self):
        with self.assertRaises(ValueError):
            tags.parse_enum("public enum GAME_TAG { ATK = 47, MISSING = OTHER + 1 }")

    def test_static_records_use_tag_ids_and_keep_explicit_zero(self):
        self.assertEqual(tags.read_tag_ids("CARD_TAG", {"Records": [
            {"m_tagId": 0, "m_tagValue": 999}, {"m_tagId": 47, "m_tagValue": 17},
            {"m_tagId": 47, "m_tagValue": 3},
        ]}), {0, 47})
        self.assertEqual(tags.read_tag_ids("CARD_RACE", {"Records": [
            {"m_isRaceTagId": 0}, {"m_isRaceTagId": 2524},
        ]}), {2524})
        with self.assertRaises(ValueError):
            tags.read_tag_ids("CARD_TAG", {"Records": [{"m_tagValue": 47}]})

    def test_writes_numeric_filenames_for_union_without_overwriting(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            existing = output / "47.yaml"
            original = b"# Manual entry\r\nid: 47\r\nslug: attack\r\n"
            existing.write_bytes(original)
            enum = {47: ["ATK"], 13: ["TRUE", "ORIGINAL_NAME"]}
            self.assertEqual(tags.generate(output, enum, {47, 99}, complete=True), (2, 1))
            self.assertEqual({p.name for p in output.iterdir()}, {"13.yaml", "47.yaml", "99.yaml"})
            self.assertEqual(existing.read_bytes(), original)
            enum_only = (output / "13.yaml").read_text(encoding="utf-8")
            self.assertIn("enumName: !!str TRUE\n", enum_only)
            self.assertIn("slug: !!str true\n", enum_only)
            self.assertIn("enumName: !!str TRUE\nenumAliases:\n  - ORIGINAL_NAME\n", enum_only)
            self.assertNotIn("# GAME_TAG aliases", enum_only)
            self.assertIn("appearInStaticData: false", enum_only)
            static_only = (output / "99.yaml").read_text(encoding="utf-8")
            self.assertIn("slug: tag-99\n", static_only)
            self.assertIn("type: unknown", static_only)
            self.assertIn("appearInStaticData: true", static_only)
            self.assertNotIn("enumName:", static_only)
            self.assertIn("\ndescription: <REVIEW_REQUIRED>\n\nappearInStaticData: true\n", static_only)
            self.assertEqual(tags.generate(output, enum, {47, 99}, complete=True), (0, 3))

    def test_enum_name_and_hyphenated_slug_are_unquoted(self):
        content = tags.render_tag(47, ["A_B_C"], True)
        self.assertIn("slug: a-b-c\nenumName: A_B_C\n", content)

    def test_numeric_slug_remains_a_string(self):
        content = tags.render_tag(47, ["_123"], True)
        self.assertIn("slug: !!str 123\nenumName: _123\n", content)

    def test_render_tag_writes_structured_aliases_in_declaration_order(self):
        content = tags.render_tag(47, ["ATK", "ATTACK", "TRUE"], True)
        self.assertIn("enumName: ATK\nenumAliases:\n  - ATTACK\n  - !!str TRUE\n\nvalue:\n", content)

    def test_incomplete_static_coverage_leaves_absence_unknown(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            tags.generate(output, {47: ["ATK"]}, set(), complete=False)
            content = (output / "47.yaml").read_text(encoding="utf-8")
            self.assertNotIn("appearInStaticData:", content)
            self.assertTrue(content.endswith("description: <REVIEW_REQUIRED>\n\n"))


if __name__ == "__main__":
    unittest.main()
