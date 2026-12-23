"""Check every skill's name, description, links and index entry using only Python's standard library."""
from pathlib import Path
import ast
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
index = (ROOT / "README.md").read_text(encoding="utf-8")
failed = 0
folders = sorted(path for path in (ROOT / "skills").iterdir() if path.is_dir())
for folder in folders:
    issues = []
    entry = folder / "SKILL.md"
    text = entry.read_text(encoding="utf-8") if entry.is_file() else ""
    front = re.match(r"---\n(.*?)\n---\n", text, re.S)
    head = front.group(1) if front else ""
    name = re.search(r"^name: (\S+)$", head, re.M)
    description = re.search(r"^description: (\S.*)$", head, re.M)
    if not name or name.group(1) != folder.name:
        issues.append("name must match the folder")
    if not description or len(description.group(1)) > 1024:
        issues.append("needs a one-line description of at most 1024 characters")
    elif description.group(1)[0] not in "\"'" and re.search(r": | #", description.group(1)):
        issues.append("description needs quotes around ': ' or ' #'")
    if f"(skills/{folder.name}/SKILL.md)" not in index:
        issues.append("missing from the README index")
    for target in re.findall(r"\]\(([^)#\s]+)\)", text):
        if "://" not in target and not (folder / target).exists():
            issues.append(f"broken link {target}")
    for script in folder.rglob("*.py"):
        try:
            ast.parse(script.read_text(encoding="utf-8"))
        except SyntaxError as error:
            issues.append(f"{script.name}: {error}")
    failed += bool(issues)
    print("FAIL" if issues else "ok  ", folder.name, *issues, sep=" | " if issues else " ")
print(f"{len(folders) - failed} of {len(folders)} skills well formed")
sys.exit(bool(failed))
