"""校验标签源文件，生成可复现的静态数据集。"""

import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from jsonschema import Draft202012Validator, ValidationError
from referencing import Registry, Resource
from ruamel.yaml import YAML, YAMLError

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/tags"
OUTPUT = ROOT / "dist/tags.json"


def validators():
    tag_path = ROOT / "schema/tag.schema.json"
    dataset_path = ROOT / "schema/dataset.schema.json"
    tag = json.loads(tag_path.read_text(encoding="utf-8"))
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(tag)
    Draft202012Validator.check_schema(dataset)
    # 以本地文件为基准解析相对引用，无需联网。
    dataset["$id"] = dataset_path.as_uri()
    registry = Registry().with_resource(tag_path.as_uri(), Resource.from_contents(tag))
    return Draft202012Validator(tag), Draft202012Validator(dataset, registry=registry)


def validate_order(tag):
    value = tag.get("value", {})
    if "min" in value and "max" in value and value["min"] > value["max"]:
        raise ValueError("value.min 不能大于 value.max")
    members = [item["value"] for item in value.get("members", [])]
    if members != sorted(members):
        raise ValueError("value.members 应按 value 升序排列")
    builds = [item["build"] for item in tag.get("history", [])]
    if builds != sorted(set(builds)):
        raise ValueError("history 应按 build 升序排列，同一 build 的变化需合并")


def build(source: Path, version: str) -> bytes:
    tag_validator, dataset_validator = validators()
    tags = []
    seen = {key: {} for key in ("id", "slug", "enumName")}
    errors = []
    missing = todo = 0
    for path in sorted(source.glob("*.yaml")):
        try:
            tag = YAML(typ="safe", pure=True).load(path.read_text(encoding="utf-8"))
            tag_validator.validate(tag)
            json.dumps(tag, allow_nan=False)
            validate_order(tag)
        except ValidationError as exc:
            errors.append(f"{path} {exc.json_path}: {exc.message}")
            continue
        except (YAMLError, ValueError, TypeError) as exc:
            errors.append(f"{path}: {exc}")
            continue

        if path.name != f"{tag['id']}.yaml":
            errors.append(f"{path}: 文件名与 id {tag['id']} 不一致")
        for key, index in seen.items():
            if key in tag:
                previous = index.setdefault(tag[key], path)
                if previous != path:
                    errors.append(f"{path}: {key} {tag[key]!r} 与 {previous} 重复")

        if "description" not in tag:
            missing += 1
        elif tag["description"] == "<TODO>":
            todo += 1
            del tag["description"]
        tags.append(tag)

    if errors:
        raise ValueError("\n".join(errors))
    if not tags:
        raise ValueError(f"{source}: 未找到标签文件")
    if missing or todo:
        print(f"警告：{missing} 条缺少描述，{todo} 条省略 <TODO> 描述。", file=sys.stderr)

    tags.sort(key=lambda tag: tag["id"])
    dataset = {"schemaVersion": 1, "version": version, "tags": tags}
    dataset_validator.validate(dataset)
    data = json.dumps(dataset, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    print(f"校验通过，共 {len(tags)} 条标签。")
    return (data + "\n").encode("utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只校验，不写入文件")
    parser.add_argument("--version", default="0.1.0-dev", help="数据集版本")
    args = parser.parse_args(argv)
    try:
        data = build(SOURCE, args.version)
        if not args.check:
            OUTPUT.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=OUTPUT.parent) as directory:
                temp = Path(directory) / OUTPUT.name
                temp.write_bytes(data)
                temp.replace(OUTPUT)
            print(f"已生成 {OUTPUT}")
    except (OSError, ValueError, ValidationError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
