"""Locate and maintain per-feature Markdown records. Python 3.9+, standard library."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unicodedata

sys.dont_write_bytecode = True
from records import (EXTRA_LABELS, LEGACY_LABELS, PREFIX, digest, file_name, fingerprint, metadata,
                     render, validate_change, validate_languages, validate_ref)
from runs import capture, evidence_from_run


class Conflict(ValueError):
    """The record needs to be read again before applying this change."""


def project_root(requested):
    if requested:
        root = Path(requested).resolve(strict=True)
        if not root.is_dir():
            raise ValueError("--root requires a project directory")
        return root
    cwd = Path.cwd().resolve(strict=True)
    user_home = Path.home().resolve()
    for ancestor in (cwd, *cwd.parents):
        if ancestor == user_home:
            break
        if ((ancestor / ".git").exists() or (ancestor / ".understanding/features").is_dir()
                or (ancestor / ".understanding/language.json").is_file()
                or (ancestor / ".agents/skills/understanding-layer").is_dir()
                or (ancestor / ".claude/skills/understanding-layer").is_dir()):
            return ancestor
    return cwd


def contained(root, path):
    resolved = path.resolve()
    if not resolved.is_relative_to(root):
        # On Windows a directory created during resolve() can produce a verbatim drive
        # prefix for the child only. Verify the actual ancestor before accepting it.
        if os.name == "nt" and resolved.drive.startswith("\\\\?\\"):
            if any(parent.exists() and parent.samefile(root) for parent in resolved.parents):
                return path
        raise ValueError(f"Record path {path} resolves outside {root}: {resolved}")
    return path


def normalized(value):
    return unicodedata.normalize("NFKC", value).strip().casefold()


def file_content(root, name):
    path = contained(root, root / file_name(name))
    try:
        return path.read_bytes().replace(b"\r\n", b"\n")
    except (FileNotFoundError, NotADirectoryError):
        return None


def git_revision(root):
    def git(*args):
        return subprocess.run(["git", *args], cwd=root, capture_output=True)

    try:
        inside = git("rev-parse", "--is-inside-work-tree")
    except FileNotFoundError:
        return None
    if inside.stdout.strip() != b"true":
        return None
    head = git("rev-parse", "--verify", "HEAD")
    revision = head.stdout.decode("ascii").strip()[:7] if head.returncode == 0 else "unborn"
    status = git("status", "--porcelain", "--untracked-files=normal")
    if status.returncode:
        raise ValueError(status.stderr.decode("utf-8", errors="replace"))
    return "git " + revision + ("+dirty" if status.stdout else "")


def compute_revision(root, files, *, file_hashes=None):
    """Optionally retain per-file hashes from the same read for stale detection."""
    revision = git_revision(root)
    if files:
        combined = hashlib.sha256()
        for name in sorted({file_name(v) for v in files}):
            content = file_content(root, name)
            combined.update(name.encode("utf-8") + b"\0")
            if content is None:
                combined.update(b"deleted\0")
            else:
                combined.update(str(len(content)).encode("ascii") + b"\0")
                combined.update(content)
            if file_hashes is not None:
                file_hashes[name] = "deleted" if content is None else digest(content)
        suffix = "files sha256:" + combined.hexdigest()[:12]
        revision = f"{revision} {suffix}" if revision else suffix
    if revision is None:
        raise ValueError("Outside a Git working tree, supply --files to identify the tested revision")
    return revision


def unlisted_changes(root, files):
    """Return optional response fields for Git changes inside this project."""
    try:
        status = subprocess.run(["git", "status", "--porcelain", "-z", "--untracked-files=all", "--", "."],
                                cwd=root, capture_output=True)
    except FileNotFoundError:
        return None
    if status.returncode:
        return None
    if not status.stdout:
        return {}
    # Porcelain v1 reports repository-relative paths even when --root is a subdirectory.
    prefix = subprocess.run(["git", "rev-parse", "--show-prefix"], cwd=root, capture_output=True)
    if prefix.returncode:
        return None
    base = prefix.stdout.rstrip(b"\r\n")
    listed = {file_name(name) for name in files or ()}
    changed = set()
    entries = iter(status.stdout.split(b"\0"))
    for entry in entries:
        if not entry:
            continue
        if b"R" in entry[:2] or b"C" in entry[:2]:
            next(entries)  # The destination comes first, followed by the original path.
        path = entry[3:]
        if path.startswith(base):
            name = os.fsdecode(path[len(base):])
            if not name.startswith(".understanding/") and name not in listed:
                changed.add(name)
    hints = {"unlisted_changed_files": sorted(changed)[:20]} if changed else {}
    if len(changed) > 20:
        hints["more"] = len(changed) - 20
    return hints


def find(root, query, file=None):
    directory = contained(root, root / ".understanding/features")
    query = normalized(query)
    file = file_name(file) if file is not None else None
    hits = []
    for path in directory.glob("*.md"):
        data = contained(root, path).read_bytes()
        header = data.decode("utf-8-sig").split("\n", 1)[0].rstrip("\r")
        meta = metadata(header, path.stem)
        tracked = meta.get("files", {})
        if file is not None and file not in tracked:
            continue
        keys = [meta["id"], meta["name"], *meta["aliases"], *meta["issues"]]
        keys = [normalized(key) for key in keys]
        if not query or any(query in key for key in keys):
            stale = []
            for name, saved in tracked.items():
                if contained(root, root / name).is_dir():
                    stale.append(name)
                    continue
                content = file_content(root, name)
                if saved != ("deleted" if content is None else digest(content)):
                    stale.append(name)
            hits.append((query not in keys, meta["id"], {
                **meta, "stale": sorted(stale), "path": path.relative_to(root).as_posix(), "version": digest(data)}))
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


def run_check(root, args):
    revision = compute_revision(root, args.files)
    receipt = capture(root, args.scenario, args.cmd, args.timeout, revision)
    run_id = receipt["digest"][:12]
    directory = contained(root, root / ".understanding/.runs")
    directory.mkdir(parents=True, exist_ok=True)
    ignore = contained(root, directory / ".gitignore")
    try:
        with ignore.open("x", encoding="ascii") as stream:
            stream.write("*\n")
    except FileExistsError:
        pass
    path = contained(root, directory / (run_id + ".json"))
    atomic_save(path, (json.dumps(receipt, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return {"run_id": run_id, "exit_code": receipt["exit_code"],
            "status": "observed" if receipt["exit_code"] == 0 else "failed",
            "output": receipt["output"], "revision": revision,
            **(unlisted_changes(root, args.files) or {})}


def project_languages(root):
    path = contained(root, root / ".understanding/language.json")
    if path.exists():
        return validate_languages(json.loads(path.read_text(encoding="utf-8-sig")))
    return None


def builtin_glossary(language):
    if language == "zh":
        return {"default": "zh", "languages": {"zh": {**LEGACY_LABELS, **EXTRA_LABELS["zh"]}}}
    if language == "en":
        template = Path(__file__).resolve().parents[1] / "assets/language.json"
        return json.loads(template.read_text(encoding="utf-8"))
    raise ValueError(f"Use language --init to supply project terms for {language}")


def initialize_languages(root, data, *, update=False):
    config = validate_languages(data)
    with feature_lock(root, ".language"):
        saved = project_languages(root)
        if saved is not None:
            if saved == config:
                return saved
            if not update:
                raise Conflict("The project already has a glossary. Run language and use the saved terms.")
            config["languages"] = {**saved["languages"], **config["languages"]}
        path = contained(root, root / ".understanding/language.json")
        atomic_save(path, (json.dumps(config, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return config


def record(root, data):
    change = validate_change(data)
    fact_hash = fingerprint(change)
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
            if previous["language"] and change.get("language", previous["language"]) != previous["language"]:
                raise Conflict(f"Write this record in its saved language: {previous['language']}")
            pattern = re.escape(f"{PREFIX}change {cid} ") + r"([0-9a-f]{64}) -->$"
            saved = re.search("^" + pattern, text, re.MULTILINE)
            if saved:
                if saved[1] != fact_hash:
                    raise Conflict("This change_id already has different facts. Read the existing entry.")
                return {**response, "status": "unchanged", "version": version,
                        **(unlisted_changes(root, change.get("files")) or {})}
        if change["expected_version"] != version:
            raise Conflict("The record changed. Run find again and merge the latest state before retrying.")
        hashes = previous.get("files", {}).copy()
        if change.get("files"):
            change["revision"] = compute_revision(root, change["files"], file_hashes=hashes)
        for index, item in enumerate(change["evidence"]):
            if "run" in item:
                if not change.get("files"):
                    raise ValueError("实测或失败证据需要同时提供 files")
                receipt_path = contained(root, root / ".understanding/.runs" / (item["run"] + ".json"))
                receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
                change["evidence"][index] = evidence_from_run(item, receipt, change["revision"])
            elif "ref" in item:
                validate_ref(item["ref"], root)
        config = project_languages(root)
        first_glossary = config is None
        if first_glossary:
            config = builtin_glossary(previous.get("language") or change.get("language", "zh"))
        language = previous.get("language", config["default"])
        if language is None:  # v1 fixed its headings but never stored the prose language.
            language = change.get("language", "zh")
        elif not previous and change.get("language", language) != language:
            raise Conflict(f"The project's default language is {language}. Check the glossary and retry.")
        terms = config["languages"].get(language)
        if terms is None:
            if language != "zh":
                raise ValueError(f"Supply the missing terms for {language} with language --init FILE --update")
            terms = LEGACY_LABELS
        new_bytes = render(change, previous, text, language, terms, fact_hash, hashes).encode("utf-8")
        if first_glossary:
            tracks_glossary = ".understanding/language.json" in change.get("files", ())
            if tracks_glossary and any("run" in item for item in change["evidence"]):
                raise ValueError("The first write creates the tracked glossary. Use language --init, then repeat run.")
            initialize_languages(root, config)
            if tracks_glossary:
                change["revision"] = compute_revision(root, change["files"], file_hashes=hashes)
                new_bytes = render(change, previous, text, language, terms, fact_hash, hashes).encode("utf-8")
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_save(path, new_bytes)
        return {**response, "status": "created" if existing is None else "updated",
                "version": digest(new_bytes), **(unlisted_changes(root, change.get("files")) or {})}


def record_example():
    return {
        "feature_id": "order-export", "change_id": "export-all-pages", "expected_version": "new",
        "language": "en", "name": "Order export", "goal": "Export all matching orders.",
        "summary": "Include every page in the export", "reason": "Orders on later pages were missing.",
        "current": "The export includes matching orders from every page.", "files": ["src/export.py"],
        "evidence": [{"scenario": "Two pages", "status": "observed", "run": "000000000000"}],
        "behavior": [{"scenario": "Two pages", "before": "Only page one was exported.",
                      "after": "Both pages are exported.", "evidence": "Two pages"}],
        "assumptions": [{"text": "The order list is stable during export.",
                         "risk": "Concurrent inserts can shift page boundaries."}],
    }


def main():
    parser = argparse.ArgumentParser(description="Find feature history and record verified changes")
    parser.add_argument("--root", help="Target project root (otherwise discovered from the working directory)")
    commands = parser.add_subparsers(dest="command", required=True)
    lookup = commands.add_parser("find", help="Search by name, alias, issue ID or tracked file")
    lookup.add_argument("query", nargs="?", default="")
    lookup.add_argument("--file", help="Restrict matches to a tracked project-relative path")
    runner = commands.add_parser("run", help="Execute a shell check and save its evidence")
    runner.add_argument("--scenario", required=True)
    runner.add_argument("--cmd", required=True)
    runner.add_argument("--files", nargs="+")
    runner.add_argument("--timeout", type=float, default=300, metavar="SECONDS")
    glossary = commands.add_parser("language", help="Read the project's saved language and terms")
    glossary.add_argument("--init", metavar="FILE", help="Initialize from UTF-8 JSON (use - for stdin)")
    glossary.add_argument("--update", action="store_true", help="Allow --init to merge and override saved terms")
    writer = commands.add_parser("record", help="Read a change from UTF-8 JSON or stdin")
    source_args = writer.add_mutually_exclusive_group()
    source_args.add_argument("--input", metavar="FILE")
    source_args.add_argument("--example", action="store_true", help="Print a new-feature JSON example")
    args = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        root = project_root(args.root)
        if args.command == "find":
            result = find(root, args.query, args.file)
        elif args.command == "run":
            result = run_check(root, args)
        elif args.command == "language" and args.init is None:
            if args.update:
                raise ValueError("--update requires --init FILE")
            result = project_languages(root)
        elif args.command == "record" and args.example:
            result = record_example()
        else:
            source = args.init if args.command == "language" else args.input
            raw = sys.stdin.buffer.read() if source in (None, "-") else Path(source).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"))
            if args.command == "language":
                result = initialize_languages(root, data, update=args.update)
            else:
                result = record(root, data)
        print(json.dumps(result, ensure_ascii=False, indent=2 if args.command == "record" and args.example else None))
        return 0
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 3 if isinstance(error, Conflict) else 2


if __name__ == "__main__":
    raise SystemExit(main())
