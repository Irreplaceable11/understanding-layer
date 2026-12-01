"""Locate and maintain per-feature Markdown records. Python 3.9+, standard library."""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata

sys.dont_write_bytecode = True
from records import PREFIX, digest, fingerprint, metadata, render, validate_change, validate_ref


class Conflict(ValueError):
    """The record needs to be read again before applying this change."""


def project_root(requested):
    if requested:
        root = Path(requested).resolve(strict=True)
        if not root.is_dir():
            raise ValueError("--root 需要项目目录")
        return root
    cwd = Path.cwd().resolve(strict=True)
    user_home = Path.home().resolve()
    for ancestor in (cwd, *cwd.parents):
        if ancestor == user_home:
            break
        if ((ancestor / ".git").exists() or (ancestor / ".understanding/features").is_dir()
                or (ancestor / ".agents/skills/understanding-layer").is_dir()
                or (ancestor / ".claude/skills/understanding-layer").is_dir()):
            return ancestor
    return cwd


def contained(root, path):
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"记录路径已指向项目外：{path}")
    return path


def normalized(value):
    return unicodedata.normalize("NFKC", value).strip().casefold()


def find(root, query):
    directory = contained(root, root / ".understanding/features")
    query = normalized(query)
    hits = []
    for path in directory.glob("*.md"):
        data = contained(root, path).read_bytes()
        header = data.decode("utf-8-sig").split("\n", 1)[0].rstrip("\r")
        meta = metadata(header, path.stem)
        keys = [meta["id"], meta["name"], *meta["aliases"], *meta["issues"]]
        keys = [normalized(key) for key in keys]
        if not query or any(query in key for key in keys):
            hits.append((query not in keys, meta["id"], {
                **meta, "path": path.relative_to(root).as_posix(), "version": digest(data)}))
    return [row[2] for row in sorted(hits)]


@contextmanager
def feature_lock(root, feature_id):
    directory = contained(root, root / ".understanding/.locks")
    directory.mkdir(parents=True, exist_ok=True)
    ignore = contained(root, directory / ".gitignore")
    try:
        with ignore.open("x", encoding="ascii") as stream:
            stream.write("*\n")
    except FileExistsError:
        pass
    path = contained(root, directory / (feature_id + ".lock"))
    with path.open("a+b") as stream:
        if os.name == "nt":
            import msvcrt
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(stream, fcntl.LOCK_UN)


def atomic_save(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as stream:
        temp = Path(stream.name)
    try:
        with temp.open("wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def record(root, data):
    change = validate_change(data)
    feature_id = change["feature_id"]
    cid = change["change_id"]
    path = contained(root, root / ".understanding/features" / (feature_id + ".md"))
    relative = path.relative_to(root).as_posix()
    response = {"feature_id": feature_id, "path": relative, "detail": f"{relative}#change-{cid}"}
    with feature_lock(root, feature_id):
        existing = path.read_bytes() if path.exists() else None
        version = digest(existing) if existing is not None else "new"
        previous, text = {}, ""
        if existing is not None:
            text = existing.decode("utf-8-sig").replace("\r\n", "\n")
            previous = metadata(text.split("\n", 1)[0], feature_id)
            pattern = re.escape(f"{PREFIX}change {cid} ") + r"([0-9a-f]{64}) -->$"
            saved = re.search("^" + pattern, text, re.MULTILINE)
            if saved:
                if saved[1] != fingerprint(change):
                    raise Conflict("change_id 已对应不同内容；读取已有详情并核对本次更正")
                return {**response, "status": "unchanged", "version": version}
        if change["expected_version"] != version:
            raise Conflict("功能记录已变化，请重新 find 并合并新状态后再写")
        for item in change["evidence"]:
            if "ref" in item:
                validate_ref(item["ref"], root)
        new_bytes = render(change, previous, text).encode("utf-8")
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_save(path, new_bytes)
        return {**response, "status": "created" if existing is None else "updated",
                "version": digest(new_bytes)}


def main():
    parser = argparse.ArgumentParser(description="查找功能历史，或根据本次证据记录变更")
    parser.add_argument("--root", help="目标项目根目录，默认从工作目录识别")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("find", help="按名称、别名或需求编号查找").add_argument("query", nargs="?", default="")
    writer = commands.add_parser("record", help="从 UTF-8 JSON 文件或标准输入读取变更")
    writer.add_argument("--input", metavar="FILE")
    args = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        root = project_root(args.root)
        if args.command == "find":
            result = find(root, args.query)
        else:
            raw = Path(args.input).read_bytes() if args.input else sys.stdin.buffer.read()
            result = record(root, json.loads(raw.decode("utf-8-sig")))
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 3 if isinstance(error, Conflict) else 2


if __name__ == "__main__":
    raise SystemExit(main())
