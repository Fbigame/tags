"""Publish a validated dataset from the main branch using GitHub CLI."""

import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from release_version import VERSION, parse, release_tag

ASSETS = ("tags.json", "dataset.schema.json", "tag.schema.json", "SHA256SUMS")


def gh(*args: str) -> str:
    return subprocess.check_output(["gh", *args], text=True).strip()


def dataset(path: Path, tag: str) -> dict:
    data = json.loads(path.read_bytes())
    if "v" + data["version"] != tag:
        raise ValueError(f"{path} 的数据集版本与 {tag} 不一致")
    return data


def notes(current: dict, previous: dict | None) -> str:
    lines = [
        f"游戏数据 Build {parse(current['version'])[2]}，Schema 版本 {current['schemaVersion']}。",
        f"共 {len(current['tags'])} 条标签。",
    ]
    if previous is None:
        lines.append("首次发布。")
    else:
        old = {tag["id"]: tag for tag in previous["tags"]}
        new = {tag["id"]: tag for tag in current["tags"]}
        changed = sum(old[key] != new[key] for key in old.keys() & new.keys())
        lines.extend([
            f"与 v{previous['version']} 相比",
            f"- 新增 {len(new.keys() - old.keys())} 条",
            f"- 更新 {changed} 条",
            f"- 删除 {len(old.keys() - new.keys())} 条",
        ])
    return "\n\n".join(lines[:2]) + "\n\n" + "\n".join(lines[2:])


def publish(tag: str, sha: str, dist: Path):
    if tag != release_tag(VERSION.read_text(), None) or not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("发行版本或提交 SHA 不匹配")
    current = dataset(dist / "tags.json", tag)
    releases = gh("api", "--paginate", "repos/{owner}/{repo}/releases?per_page=100",
                  "--jq", '.[] | [.tag_name, .draft, .prerelease] | @tsv')
    versions = []
    for line in releases.splitlines():
        name, draft, prerelease = line.split("\t")
        if name == tag:
            if draft == "true" or prerelease == "true":
                raise ValueError(f"{tag} 已有草稿或预发行版，请检查发布状态")
            print(f"{tag} 已发布，跳过")
            return
        if draft == prerelease == "false" and re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", name):
            versions.append(parse(name[1:]))

    refs = gh("api", f"repos/{{owner}}/{{repo}}/git/matching-refs/tags/{tag}", "--jq", ".[].ref")
    if f"refs/tags/{tag}" in refs.splitlines():
        raise ValueError(f"已存在同名 Tag {tag}，请核对其来源")

    previous = None
    if versions:
        last = ".".join(map(str, max(versions)))
        release_tag(current["version"], last)  # Reject stale retries and Build rollbacks.
        with TemporaryDirectory() as temp:
            gh("release", "download", "v" + last, "--pattern", "tags.json", "--dir", temp)
            previous = dataset(Path(temp) / "tags.json", "v" + last)

    summary = notes(current, previous)
    print(summary)
    print(gh("release", "create", tag, "--target", sha, "--title", tag, "--notes", summary,
             *(str(dist / name) for name in ASSETS)))


if __name__ == "__main__":
    publish(sys.argv[1], sys.argv[2], Path("dist"))
