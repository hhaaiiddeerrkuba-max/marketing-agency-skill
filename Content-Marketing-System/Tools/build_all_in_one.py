#!/usr/bin/env python3
"""يبني المهارة الموحدة من المهارات المنفصلة. شغّل sync_references.py قبله."""
import re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT.parent / "content-plugin" / "skills" / "content-marketing-system"
ROLES = {
    "cm-content-strategist": "strategist", "cm-copywriter": "copywriter",
    "cm-viral-researcher": "viral-researcher", "cm-video-scriptwriter": "scriptwriter",
    "cm-marketing-psychologist": "psychologist", "cm-content-critic": "critic",
    "cm-marketing-researcher": "researcher",
}
for d in ("roles", "references"):
    shutil.rmtree(OUT / d, ignore_errors=True)
    (OUT / d).mkdir(parents=True)
for skill in (ROOT / "Skills").iterdir():
    for ref in (skill / "references").glob("*.md"):
        shutil.copy(ref, OUT / "references" / ref.name)
    if skill.name in ROLES:
        body = (skill / "SKILL.md").read_text(encoding="utf-8").split("\n---\n", 1)[1].lstrip()
        body = body.replace("(references/", "(../references/")
        for old, new in ROLES.items():
            body = body.replace(old, new)
        (OUT / "roles" / f"{ROLES[skill.name]}.md").write_text(body, encoding="utf-8")

errors = []
files = list(OUT.rglob("*.md"))
for f in files:
    text = f.read_text(encoding="utf-8")
    for t in re.findall(r"\]\((?!https?:|#)([^)]+)\)", text):
        if not (f.parent / t).exists():
            errors.append(f"رابط مكسور في {f.relative_to(OUT)}: {t}")
    if "cm-" in text:
        errors.append(f"اسم مهارة قديمة في {f.relative_to(OUT)}")
desc = re.search(r"^description: (.+)$", (OUT / "SKILL.md").read_text(encoding="utf-8"), re.M)[1]
if len(desc) > 1024 or re.search("[<>]", desc):
    errors.append("الوصف طويل أو فيه رموز ممنوعة")
print(len(files), "ملف، طول الوصف", len(desc))
print("\n".join(errors) if errors else "كل الفحوص نجحت")
sys.exit(bool(errors))
