"""Read the installed data build and maintain major.minor.build."""

import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

VERSION = Path(__file__).resolve().parents[1] / "VERSION"


def installed_build(root: Path) -> int:
    # Older configs can coexist with the active build after a patch.
    product = (root / ".product.db").read_bytes()
    keys = set(re.findall(rb"[a-f0-9]{32}", product))
    builds = set()
    for key in keys:
        name = key.decode("ascii")
        config = root / "Data/config" / name[:2] / name[2:4] / name
        if not config.is_file():
            continue
        for build, patch in re.findall(
            rb"(?m)^build-name = ([1-9][0-9]*)_([0-9]+\.[0-9]+\.[0-9]+)\r?$",
            config.read_bytes(),
        ):
            if re.search(rb"(?<![0-9.])" + re.escape(patch + b"." + build) + rb"(?![0-9])", product):
                builds.add(int(build))
    if len(builds) != 1:
        raise ValueError("无法从 .product.db 和 Data/config 唯一确认游戏数据 Build")
    return builds.pop()


def parse(text: str) -> tuple[int, int, int]:
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.[1-9][0-9]*", text.strip()):
        raise ValueError("VERSION 应为 major.minor.build，Build 必须是正整数")
    major, minor, build = text.split(".")
    return int(major), int(minor), int(build)


def update(path: Path, build: int):
    major, minor, previous = parse(path.read_text()) if path.exists() else (0, 1, 0)
    if build < previous:
        raise ValueError(f"本机 Build {build} 低于仓库的 {previous}")
    if build == previous:
        return
    with TemporaryDirectory(dir=path.parent) as directory:
        pending = Path(directory) / path.name
        pending.write_text(f"{major}.{minor}.{build}\n", encoding="ascii", newline="\n")
        pending.replace(path)


def release_tag(current: str, previous: str | None) -> str:
    version = parse(current)
    if previous is not None:
        old = parse(previous)
        if version == old:
            return ""
        if version < old or version[2] < old[2]:
            raise ValueError("不能回退发行版本或游戏 Build")
    return "v" + current.strip()


def previous_version(commit: str) -> str | None:
    if not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("无效的提交 SHA")
    if commit == "0" * 40:
        return None
    if not subprocess.check_output(["git", "ls-tree", commit, "--", "VERSION"]):
        return None
    return subprocess.check_output(["git", "show", f"{commit}:VERSION"], text=True)


def candidate_tag(current: str, previous: str | None) -> str:
    changed = release_tag(current, previous)
    if changed:
        return changed
    # A previous push may have deferred this version while descriptions were pending.
    tag = "v" + current.strip()
    if subprocess.check_output(["git", "tag", "--list", tag]):
        return ""
    return tag


if __name__ == "__main__":
    print(candidate_tag(VERSION.read_text(), previous_version(sys.argv[1])))
