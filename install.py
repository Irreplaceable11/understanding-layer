"""Install Understanding Layer for Codex, either personally or in one project."""

import argparse
from pathlib import Path
import shutil
import sys
import tempfile


NAME = "understanding-layer"
SOURCE = Path(__file__).resolve().parent / "skills" / NAME
FILES = ("SKILL.md", "scripts/feature_record.py", "scripts/records.py", "scripts/runs.py",
         "assets/feature.md", "assets/language.json", "references/record.md", "references/summary.md")
START = "<!-- understanding-layer:begin -->"
END = "<!-- understanding-layer:end -->"
RULE = ("Use understanding-layer to find a feature's history before changing it. When behavior, "
        "acceptance criteria or important trade-offs change, record the change and its evidence, "
        "then link the record in the final reply. Use it for feature history questions, too.")


def copy_package(root, dest):
    if not dest.resolve().is_relative_to(root):
        raise ValueError("The target skill path points outside the installation directory")
    if dest.exists():
        for relative in FILES:
            file = dest / relative
            if (not file.resolve().is_relative_to(root) or not file.is_file()
                    or file.read_bytes() != (SOURCE / relative).read_bytes()):
                raise ValueError(f"The installed skill differs. Review the file first: {file}")
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as staging:
            package = Path(staging) / NAME
            for relative in FILES:
                file = package / relative
                file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(SOURCE / relative, file)
            package.rename(dest)


def install(project, host="codex"):
    root = Path(project).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Choose an existing project directory")
    folder, filename = (".agents", "AGENTS.md") if host == "codex" else (".claude", "CLAUDE.md")
    dest = root / folder / "skills" / NAME
    rules = root / filename
    if not rules.resolve().is_relative_to(root):
        raise ValueError(f"{filename} points outside the project")
    original = rules.read_bytes() if rules.exists() else b""
    content = original.decode("utf-8-sig")
    if (content.count(START), content.count(END)) not in ((0, 0), (1, 1)) or content.find(END) < content.find(START):
        raise ValueError(f"Repair the understanding-layer markers in {filename} before installing")
    copy_package(root, dest)
    if START not in content:
        newline = "\r\n" if b"\r\n" in original else "\n"
        block = newline.join((START, RULE, END, ""))
        with rules.open("ab") as stream:
            if original and not original.endswith(b"\n"):
                stream.write(newline.encode())
            if original:
                stream.write(newline.encode())
            stream.write(block.encode("utf-8"))
    return dest


def main():
    parser = argparse.ArgumentParser(description="Install Understanding Layer for Codex or a single project")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("project", nargs="?", help="Root of an existing project")
    target.add_argument("--user", action="store_true", help="Install for your Codex user across projects")
    parser.add_argument("--host", choices=("codex", "claude"), default="codex", help="Host for a project installation")
    args = parser.parse_args()
    try:
        if args.user:
            if args.host != "codex":
                parser.error("--user requires the codex host")
            root = Path.home().resolve(strict=True)
            dest = root / ".agents/skills" / NAME
            copy_package(root, dest)
        else:
            dest = install(args.project, args.host)
        print(f"Skill ready: {dest}")
        return 0
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
