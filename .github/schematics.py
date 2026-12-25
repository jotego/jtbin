import argparse
import difflib
import re
import sys
from pathlib import Path
from urllib.parse import quote

TITLES = {
    **{f"00778{i}": f"Konami 00778{i}" for i in range(8)},
    "007779": "Konami 007779",
    "052535": "Konami 052535",
    "arknoid2": "Arkanoid II – Revenge of Doh",
    "asterix": "Astérix",
    "bowl": "CAPCOM Bowling",
    "cal50": "Caliber 50",
    "cps3": "CP System III",
    "darkadv": "Dark Adventure – Twin 16",
    "dbz": "Dragon Ball Z",
    "dl-010d-103": "Capcom DL-010D-103",
    "dl-020f-108": "Capcom DL-020F-108U",
    "dl-050-115v": "Capcom DL-050-115V",
    "exed": "Exed Exes",
    "exterm": "Extermination",
    "fairyland": "The Fairyland Story",
    "fround": "The Final Round",
    "glfgreat": "Golfing Greats",
    "grad3": "Gradius III",
    "gun_bird_ii": "Gunbird 2",
    "insectx": "Insector X",
    "ktiger": "Kyukyoku Tiger (bootleg)",
    "kunio": "Renegade",
    "megazone": "Mega Zone",
    "mia": "Missing in Action",
    "moomesa": "Wild West C.O.W.-Boys of Moo Mesa",
    "msm5232": "Arduino to MSM5232",
    "paroda": "Parodius Da",
    "parodius": "Parodius Da!",
    "pingpong": "Konami's Ping Pong",
    "prmrsocr": "Premier Soccer",
    "rbike": "Rally Bike",
    "risle": "Rainbow Islands Extra",
    "rollerg": "Rollergames",
    "rumble": "The Speed Rumbler",
    "rungun": "Run and Gun",
    "s18": "SEGA System 18",
    "sarms": "Side Arms",
    "sf": "Street Fighter",
    "simpsons": "The Simpsons",
    "slyspy": "Sly Spy",
    "sound_connector": "Sound board power",
    "ssriders": "Sunset Riders",
    "surprise_attack": "Surprise Attack",
    "tehkanwc": "Tehkan World Cup",
    "tehkanwch": "Tehkan World Cup (bootleg)",
    "tmnt2": "Teenage Mutant Ninja Turtles – Turtles in Time",
    "tnzs": "The New Zealand Story",
    "tsimpsons": "The Simpsons",
    "twin16b": "Twin 16 – Rev B",
    "wwfsstar": "WWF Superstars",
    "xmen": "X-Men (Konami)",
}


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
        title = TITLES.get(path.stem, path.stem.replace("_", " ").capitalize())
        rows.append((title, target))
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
        label = target.replace("|", r"\|").replace("[", r"\[").replace("]", r"\]")
        text.append(f"| {title} | [{label}]({quote(target)}) |")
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
