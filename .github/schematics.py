import argparse
import difflib
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote


def pdf_title(path):
    try:
        info = subprocess.run(
            ["pdfinfo", "-enc", "UTF-8", str(path.resolve())],
            capture_output=True, encoding="utf-8", check=True, timeout=30,
            env={**os.environ, "LC_ALL": "C"},
        )
    except FileNotFoundError:
        sys.exit("Install poppler-utils to read schematic titles with pdfinfo")
    except subprocess.CalledProcessError as error:
        raise ValueError(f"Cannot read {path}: {error.stderr.strip()}") from error
    for line in info.stdout.splitlines():
        if line.startswith("Title:"):
            title = " ".join(line.removeprefix("Title:").split())
            if title and title.casefold() != path.name.casefold():
                return title
            break
    return path.stem.replace("_", " ")


def cell(text):
    return re.sub(r"([\\\[\]|\x60*_<>])", r"\\\1", text)


def index(folder):
    rows = []
    for path in folder.rglob("*"):
        if path.suffix.lower() != ".pdf":
            continue
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Expected a regular PDF file at {path}")
        with path.open("rb") as pdf:
            if pdf.read(5) != b"%PDF-":
                raise ValueError(f"Missing PDF header in {path}")
        target = path.relative_to(folder).as_posix()
        rows.append((pdf_title(path), target))
    if not rows:
        raise ValueError(f"No schematic PDFs in {folder}")
    text = [
        "# KiCad Schematics",
        "",
        "These schematics were drawn from original PCBs for maintenance. "
        "The KiCad files are in [JTCORES](https://github.com/jotego/jtcores). "
        "Some of these schematics have been authored by the JT team and others by Skutis.",
        "",
        "| Game or board | Schematic |",
        "|:---|:---|",
    ]
    for title, target in sorted(rows, key=lambda row: (row[0].casefold(), row[1])):
        text.append(f"| {cell(title)} | [{cell(target)}]({quote(target)}) |")
    return "\n".join(text) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true", help="Update sch/README.md")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if not re.search(r"(?<!!)\[[^]\n]+\]\((?:\./)?sch/README\.md\)", (root / "README.md").read_text()):
        sys.exit("README.md must link to sch/README.md")
    readme = root / "sch" / "README.md"
    expected = index(readme.parent)
    if args.write:
        readme.write_text(expected)
    actual = readme.read_text()
    if actual != expected:
        sys.stderr.writelines(difflib.unified_diff(actual.splitlines(True), expected.splitlines(True),
                                                   "sch/README.md", "expected index"))
        sys.exit("Run python3 .github/schematics.py --write and commit sch/README.md")


if __name__ == "__main__":
    main()
