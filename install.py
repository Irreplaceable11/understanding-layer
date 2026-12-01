"""Install Understanding Layer for Codex, either personally or in one project."""

import argparse
from pathlib import Path
import shutil
import sys
import tempfile


NAME = "understanding-layer"
SOURCE = Path(__file__).resolve().parent / "skills" / NAME
FILES = ("SKILL.md", "scripts/feature_record.py", "scripts/records.py",
         "assets/feature.md", "references/record.md")
START = "<!-- understanding-layer:begin -->"
END = "<!-- understanding-layer:end -->"
RULE = ("修改功能前，用 understanding-layer 查找已有功能记录。用户可见行为、验收边界或重要取舍改变时，"
        "用它记录变化和证据，在完成回复中链接到该功能。用户询问功能来历时也可调用。")


def copy_package(root, dest):
    if not dest.resolve().is_relative_to(root):
        raise ValueError("目标 Skill 路径已链接到安装目录外")
    if dest.exists():
        for relative in FILES:
            file = dest / relative
            if (not file.resolve().is_relative_to(root) or not file.is_file()
                    or file.read_bytes() != (SOURCE / relative).read_bytes()):
                raise ValueError(f"已有 Skill 内容不同，请先核对文件：{file}")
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
        raise ValueError("请选择已有项目目录")
    folder, filename = (".agents", "AGENTS.md") if host == "codex" else (".claude", "CLAUDE.md")
    dest = root / folder / "skills" / NAME
    rules = root / filename
    if not rules.resolve().is_relative_to(root):
        raise ValueError(f"{filename} 已链接到项目外")
    original = rules.read_bytes() if rules.exists() else b""
    content = original.decode("utf-8-sig")
    if (content.count(START), content.count(END)) not in ((0, 0), (1, 1)) or content.find(END) < content.find(START):
        raise ValueError(f"{filename} 的 understanding-layer 标记不完整，请先修复标记")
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
    parser = argparse.ArgumentParser(description="安装 Understanding Layer，默认宿主为 Codex")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("project", nargs="?", help="已有项目的根目录")
    target.add_argument("--user", action="store_true", help="安装到个人 Codex，供各项目调用")
    parser.add_argument("--host", choices=("codex", "claude"), default="codex", help="项目安装的宿主")
    args = parser.parse_args()
    try:
        if args.user:
            if args.host != "codex":
                parser.error("--user 适用于 Codex")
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
