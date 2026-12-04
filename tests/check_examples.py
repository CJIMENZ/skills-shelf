"""Check the published examples using only Python's standard library."""
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "skills" / "narrated-storyboard" / "examples"
BRIEF = ROOT / "skills" / "mock-daily-brief" / "examples"


def read(path):
    return path.read_text(encoding="utf-8")


def require(condition, issue):
    if not condition:
        raise ValueError(issue)


def check_entrypoints():
    for skill in ("narrated-storyboard", "mock-daily-brief"):
        entry = ROOT / "skills" / skill / "SKILL.md"
        lines = read(entry).splitlines()
        require(lines[:2] == ["---", "name: " + skill], f"{entry.name}: skill name")
        require(lines[2].startswith("description: ") and lines[3] == "---",
                f"{skill}: expected a single-line description")
    for page in ROOT.rglob("*.md"):
        for target in re.findall(r"\[[^\]\n]+\]\(([^)]+)\)", read(page)):
            if target.startswith("https://"):
                continue
            require((page.parent / target).is_file(), f"{page.name}: missing {target}")


def check_story():
    rows = [line.strip("|").split("|") for line in read(STORY / "storyboard.md").splitlines()
            if re.match(r"^\| \d+ \|", line)]
    require(len(rows) == 4, "The request calls for four panels")
    previous_end = 0
    for expected_panel, row in enumerate(rows, 1):
        number, interval, picture, line, cue = (field.strip() for field in row)
        require(int(number) == expected_panel, "Panel numbers must run in sequence")
        start, end = map(int, interval.split("–"))
        require(start == previous_end and start < end, f"Panel {number}: discontinuity")
        pause = int(re.fullmatch(r"(\d+) seconds of silence at end", cue).group(1))
        require(0 <= pause <= end - start, f"Panel {number}: pause exceeds duration")
        words = 0 if line == "Silence" else len(line.split())
        require(picture and words <= 2 * (end - start - pause),
                f"Panel {number}: check picture and speech budget")
        previous_end = end
    require(previous_end == 24 and pause >= 4, "Check runtime and final hold")


def check_brief():
    request = read(BRIEF / "request.md")
    brief = read(BRIEF / "brief.md")
    selected_text = re.search(r"Select \*\*(.*?)\*\*", request).group(1)
    selected = set(selected_text.split(", "))
    cards = set(re.findall(r"^\| (P\d+) \|", request, re.MULTILINE))
    require(selected < cards, "Expected selected cards and an unselected control")
    require("2031-04-09" in brief and "11:30" in brief and "10:00" not in brief,
            "Check date and corrected time")
    bullets = [line for line in brief.splitlines() if line.startswith("- ")]
    groups = []
    for bullet in bullets:
        citation = re.search(r"\[(P\d+(?:, P\d+)*)\]$", bullet)
        require(citation, f"Missing citation in {bullet}")
        ids = set(citation.group(1).split(", "))
        require(ids <= selected, "Unselected card cited")
        groups.append(ids)
    require({"P1", "P2"} in groups and {"P3", "P4"} in groups and {"P5"} in groups,
            "Keep the correction, discrepancy and proposal traceable")
    require(not re.search(r"roller|tissue|orange", brief, re.IGNORECASE),
            "An unselected card leaked into the brief")


if __name__ == "__main__":
    check_entrypoints()
    check_story()
    check_brief()
    print("Passed: skill entrypoints, local links, storyboard timing and brief evidence.")
