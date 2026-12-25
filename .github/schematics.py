import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

LINK = re.compile(r"(?<!!)\[(?:\\.|[^\]\\\n])+\]\(([^)\s]+)\)")


def links(readme):
    for line in readme.read_text(encoding="utf-8").splitlines():
        for target in LINK.findall(line):
            url = urlsplit(target)
            if not url.scheme and not url.netloc:
                path = unquote(url.path, errors="strict")
                if path and not path.startswith("/") and ".." not in path.split("/"):
                    yield Path(path).as_posix()


def check(root):
    folder = root / "sch"
    if "sch/README.md" not in links(root / "README.md"):
        yield "README.md must link to sch/README.md"
    linked = Counter(path for path in links(folder / "README.md") if path.lower().endswith(".pdf"))
    files = set()
    for path in folder.rglob("*"):
        if path.suffix.lower() != ".pdf":
            continue
        if not path.is_file() or path.is_symlink():
            yield f"Expected a regular PDF file at {path}"
            continue
        with path.open("rb") as pdf:
            if pdf.read(5) != b"%PDF-":
                yield f"Missing PDF header in {path}"
        files.add(path.relative_to(folder).as_posix())
    if not files:
        yield "No schematic PDFs in sch/"
    for path in sorted(linked.keys() - files):
        yield f"Broken PDF link: {path}"
    for path in sorted(files - linked.keys()):
        yield f"Unlinked PDF: {path}"
    for path, count in sorted(linked.items()):
        if count > 1:
            yield f"Duplicate PDF link: {path} ({count} entries)"


if __name__ == "__main__":
    errors = list(check(Path(__file__).resolve().parents[1]))
    if errors:
        sys.exit("\n".join(errors))
