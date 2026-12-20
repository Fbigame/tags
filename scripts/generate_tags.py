"""Generate missing tag entries from the installed Hearthstone client."""

import argparse
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import TypeVar

import release_version
from tag_description import REVIEW_REQUIRED


DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "data" / "tags"
DEFAULT_UNITY_VERSION = "6000.3.11f1"
STATIC_TAG_FIELDS = dict.fromkeys((
    "CARD_TAG",
    "CARD_CHANGE",
    "DECK_RULESET_RULE",
    "KEYWORD_TEXT",
    "MODIFIED_LETTUCE_ABILITY_CARD_TAG",
    "MYTHIC_ABILITY_SCALING_CARD_TAG",
    "MYTHIC_EQUIPMENT_SCALING_CARD_TAG",
    "MYTHIC_EQUIPMENT_SCALING_DESTINATION_CARD_TAG",
    "SCALING_TREASURE_CARD_TAG",
    "SUBSET_RULE",
), "m_tagId")
STATIC_TAG_FIELDS["CARD_RACE"] = "m_isRaceTagId"
OPTIONAL_TAG_REFERENCES = {"CARD_RACE", "DECK_RULESET_RULE", "SUBSET_RULE"}
Item = TypeVar("Item")


def track_progress(label: str, items: Sequence[Item]) -> Iterator[Item]:
    stream = sys.stderr
    total = len(items)
    if not stream.isatty():
        print(f"{label} 0/{total}", file=stream, flush=True)
        yield from items
        if total:
            print(f"{label} {total}/{total}", file=stream, flush=True)
        return

    width = 24
    previous = -1
    try:
        for done in range(total + 1):
            filled = width * done // total if total else width
            if filled != previous:
                bar = "#" * filled + "-" * (width - filled)
                print(f"\r{label} [{bar}] {done}/{total}", file=stream,
                      end="\n" if done == total else "", flush=True)
                previous = filled
            if done < total:
                yield items[done]
    finally:
        if previous != width:
            print(file=stream, flush=True)


def find_inputs(install: Path) -> tuple[Path, Path]:
    if install.suffix.lower() == ".app":
        root = install.parent
        mac_app = install
    else:
        root = install
        mac_app = root / "Hearthstone.app"

    layouts = (
        (mac_app / "Contents/Resources/Data/Managed", ("OSX",)),
        (root / "Hearthstone_Data/Managed", ("Win", "Windows", "PC")),
    )
    for managed, platform_dirs in layouts:
        assembly = managed / "Assembly-CSharp.dll"
        if not assembly.is_file():
            continue
        data = root / "Data"
        for platform in platform_dirs:
            bundle = data / platform / "dbf.unity3d"
            if bundle.is_file():
                return assembly, bundle
        bundles = sorted(path for path in data.glob("*/dbf.unity3d") if path.is_file())
        if len(bundles) == 1:
            return assembly, bundles[0]
        if bundles:
            raise ValueError(f"找到多个 dbf.unity3d，无法判断哪个属于该客户端：{bundles}")
        raise FileNotFoundError(f"在 {data} 中找不到 dbf.unity3d")
    raise FileNotFoundError(f"在 {install} 中找不到 Assembly-CSharp.dll")


def default_game_dirs(platform: str, env: Mapping[str, str]) -> list[Path]:
    if platform == "darwin":
        return [Path("/Applications/Hearthstone")]
    if platform == "win32":
        system_drive = Path(f"{env.get('SystemDrive') or 'C:'}/")
        program_files = env.get("ProgramW6432") or env.get("ProgramFiles")
        roots = (
            Path(env["ProgramFiles(x86)"]) if env.get("ProgramFiles(x86)") else system_drive / "Program Files (x86)",
            Path(program_files) if program_files else system_drive / "Program Files",
        )
        return [root / "Hearthstone" for root in dict.fromkeys(roots)]
    return []


def select_inputs(install: Path | None) -> tuple[Path, Path]:
    if install is not None:
        return find_inputs(install.expanduser().resolve())

    defaults = default_game_dirs(sys.platform, os.environ)
    if not defaults:
        raise FileNotFoundError("请使用 --game-dir 指定炉石传说安装目录")
    for directory in defaults:
        try:
            return find_inputs(directory.resolve())
        except FileNotFoundError:
            continue
    locations = "、".join(map(str, defaults))
    raise FileNotFoundError(f"在默认目录 {locations} 中找不到完整客户端，请使用 --game-dir 指定安装目录")


def parse_enum(source: str) -> dict[int, list[str]]:
    source = re.sub(r"//[^\n]*|/\*.*?\*/", "", source, flags=re.S)
    declaration = re.search(r"\benum\s+GAME_TAG\s*(?::\s*\w+\s*)?\{([^{}]*)\}", source)
    if not declaration or not declaration[1].strip():
        raise ValueError("反编译结果中未找到有效的 GAME_TAG 枚举")

    members = declaration[1].strip().removesuffix(",").split(",")
    names_by_id: dict[int, list[str]] = {}
    ids_by_name: dict[str, int] = {}
    tag_id = -1
    for member in members:
        match = re.fullmatch(
            r"@?([A-Za-z_]\w*)(?:\s*=\s*(0[xX][0-9a-fA-F]+|[0-9]+|@?[A-Za-z_]\w*))?",
            member.strip(),
        )
        if not match:
            raise ValueError(f"无法识别 GAME_TAG 成员 {member.strip()!r}")
        name, value = match.groups()
        if value is None:
            tag_id += 1
        elif value[0].isdigit():
            tag_id = int(value, 16 if value.lower().startswith("0x") else 10)
        elif value.lstrip("@") in ids_by_name:
            tag_id = ids_by_name[value.lstrip("@")]
        else:
            raise ValueError(f"无法解析 GAME_TAG 枚举成员 {name} 的值 {value}")
        ids_by_name[name] = tag_id
        names_by_id.setdefault(tag_id, []).append(name)
    return names_by_id


def decompile_tags(assembly: Path, ilspycmd: str) -> dict[int, list[str]]:
    try:
        result = subprocess.run(
            [ilspycmd, "-t", "GAME_TAG", str(assembly)],
            check=True, capture_output=True, encoding="utf-8",
        )
    except FileNotFoundError as exc:
        raise ValueError("找不到 ilspycmd，请安装并加入 PATH，或传入 --ilspycmd") from exc
    except subprocess.CalledProcessError as exc:
        details = exc.stderr.strip() or exc.stdout.strip()
        raise ValueError(f"ilspycmd 反编译失败（退出码 {exc.returncode}）：{details}") from exc
    return parse_enum(result.stdout)


def read_tag_ids(table: str, tree: dict) -> set[int]:
    field = STATIC_TAG_FIELDS[table]
    records = tree.get("Records")
    if not isinstance(records, list) or (table == "CARD_TAG" and not records):
        raise ValueError(f"{table} 的 Records 为空或格式无效")
    ids = set()
    for index, record in enumerate(records):
        tag_id = record.get(field) if isinstance(record, dict) else None
        if type(tag_id) is not int or tag_id < 0:
            raise ValueError(f"{table}.Records[{index}].{field} 必须为非负整数")
        if tag_id != 0 or table not in OPTIONAL_TAG_REFERENCES:
            ids.add(tag_id)
    return ids


def read_static_tags(bundle: Path, unity_version: str) -> tuple[set[int], set[str]]:
    try:
        import UnityPy
    except ImportError as exc:
        raise ValueError("请按 README 创建 .venv，并安装 scripts/requirements.txt 中的 UnityPy") from exc

    UnityPy.config.FALLBACK_UNITY_VERSION = unity_version
    static_ids = set()
    seen_tables = set()
    try:
        print("正在打开 dbf.unity3d…", file=sys.stderr, flush=True)
        objects = UnityPy.load(str(bundle)).objects
        for obj in track_progress("读取 DBF 对象", objects):
            if obj.type.name != "MonoBehaviour" or not obj.serialized_type.node:
                continue
            name = obj.peek_name()
            if name in STATIC_TAG_FIELDS:
                static_ids.update(read_tag_ids(name, obj.read_typetree()))
                seen_tables.add(name)
    except Exception as exc:
        raise ValueError(f"读取 {bundle} 失败：{exc}") from exc
    if "CARD_TAG" not in seen_tables:
        raise ValueError(f"{bundle} 中没有可读取的 CARD_TAG 表")
    return static_ids, STATIC_TAG_FIELDS.keys() - seen_tables


def yaml_string(value: str) -> str:
    # These plain tokens can resolve to non-string values in YAML 1.1 or 1.2.
    if value[0].isdigit() or value.lower() in {"true", "false", "yes", "no", "on", "off", "y", "n", "null"}:
        return f"!!str {value}"
    return value


def render_tag(tag_id: int, names: list[str], in_static_data: bool | None) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", names[0].lower()).strip("-") if names else ""
    lines = [f"id: {tag_id}", f"slug: {yaml_string(slug or f'tag-{tag_id}')}"]
    if names:
        lines.append(f"enumName: {yaml_string(names[0])}")
    if len(names) > 1:
        lines.append("enumAliases:")
        lines.extend(f"  - {yaml_string(alias)}" for alias in names[1:])
    lines.extend(("", "value:", "  type: unknown", "", f"description: {REVIEW_REQUIRED}", ""))
    if in_static_data is not None:
        lines.append(f"appearInStaticData: {str(in_static_data).lower()}")
    return "\n".join(lines) + "\n"


def generate(
    output: Path, enum: dict[int, list[str]], static_ids: set[int], *, complete: bool
) -> tuple[int, int]:
    output.mkdir(parents=True, exist_ok=True)
    created = skipped = 0
    with tempfile.TemporaryDirectory(dir=output) as staging:
        tag_ids = sorted(enum.keys() | static_ids)
        for tag_id in track_progress("处理标签文件", tag_ids):
            target = output / f"{tag_id}.yaml"
            if os.path.lexists(target):
                skipped += 1
                continue
            observed = tag_id in static_ids
            content = render_tag(tag_id, enum.get(tag_id, []), observed if observed or complete else None)
            pending = Path(staging) / target.name
            pending.write_text(content, encoding="utf-8", newline="\n")
            try:
                # Publish a complete file atomically without replacing any destination.
                if os.name == "nt":
                    pending.rename(target)
                else:
                    os.link(pending, target)
            except FileExistsError:
                skipped += 1
            else:
                created += 1
    return created, skipped


def main() -> int:
    parser = argparse.ArgumentParser(description="从本地炉石传说客户端生成缺失的标签 YAML。")
    parser.add_argument("--game-dir", type=Path, help="炉石传说安装目录或 macOS 的 Hearthstone.app，默认查找系统安装目录")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT, help="输出目录，默认为仓库的 data/tags")
    parser.add_argument("--ilspycmd", default="ilspycmd", help="ilspycmd 可执行文件路径，默认从 PATH 查找")
    parser.add_argument("--unity-version", default=DEFAULT_UNITY_VERSION, help="资源包未记录 Unity 版本时使用的版本")
    args = parser.parse_args()

    try:
        assembly, bundle = select_inputs(args.game_dir)
        output = args.output_dir.expanduser().resolve()
        root = bundle.parents[2]
        build = release_version.installed_build(root) if output == DEFAULT_OUTPUT else None
        print("正在反编译 GAME_TAG…", file=sys.stderr, flush=True)
        enum = decompile_tags(assembly, args.ilspycmd)
        static_ids, missing_tables = read_static_tags(bundle, args.unity_version)
        if missing_tables:
            print(f"静态数据覆盖不全，缺少可读取的表：{', '.join(sorted(missing_tables))}", file=sys.stderr)
        created, skipped = generate(output, enum, static_ids, complete=not missing_tables)
        if build is not None:
            if release_version.installed_build(root) != build:
                raise ValueError("生成期间游戏 Build 已变化，请重新运行")
            release_version.update(release_version.VERSION, build)
            print(f"游戏数据 Build：{build}")
    except (ValueError, OSError) as exc:
        print(f"生成失败：{exc}", file=sys.stderr)
        return 1

    print(f"GAME_TAG：{len(enum)} 个编号，DBF：{len(static_ids)} 个编号。")
    print(f"{output}：新增 {created} 个文件，跳过 {skipped} 个已占用的文件名。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
