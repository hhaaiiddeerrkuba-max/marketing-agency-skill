#!/usr/bin/env python3
"""ينسخ ملفات المعرفة إلى كل Skill ثم يفحصها. شغّله بعد أي تعديل على المعرفة."""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KB = {p.name[:2]: p for p in (ROOT / "Knowledge_Base").glob("[0-9]*.md")}
NAMED = {
    "conflicting-insights": "Conflicting_Insights.md",
    "frameworks": "Frameworks_Library.md",
    "copywriting-examples": "Copywriting_Examples.md",
    "hooks-library": "Hooks_Library.md",
    "content-strategy": "Content_Strategy.md",
    "psychology-guide": "Marketing_Psychology.md",
    "research-methodology": "Research_Methodology.md",
    "quality-control": "Quality_Control.md",
    "sources": "Source_Analysis/README.md",
}
SECTIONS = ["المهمة", "متى تُستدعى", "المدخلات", "خطوات العمل", "قواعد", "المخرجات", "مثال", "المراجع"]
LINK = re.compile(r"\[([^\]]+)\]\((?!https?:|#)([^)]+)\)")
errors = []

for skill in sorted((ROOT / "Skills").iterdir()):
    md = skill / "SKILL.md"
    text = md.read_text(encoding="utf-8")
    refs = skill / "references"
    refs.mkdir(exist_ok=True)
    wanted = set(re.findall(r"\(references/([^)]+)\)", text))
    for name in wanted:
        stem = name[:-3]
        src = ROOT / NAMED[stem] if stem in NAMED else KB.get(name[:2])
        if src and src.exists() and (stem in NAMED or src.name == name):
            # الروابط الداخلية لا تعمل خارج المشروع، فيبقى نصها فقط
            (refs / name).write_text(LINK.sub(r"\1", src.read_text(encoding="utf-8")), encoding="utf-8")
        elif not (refs / name).exists():
            errors.append(f"{skill.name}: مرجع مفقود {name}")
    for f in refs.iterdir():
        if f.name not in wanted:
            errors.append(f"{skill.name}: ملف غير مذكور {f.name}")
    m = re.match(r"---\nname: (\S+)\ndescription: (.+)\n---\n", text)
    if not m or m[1] != skill.name:
        errors.append(f"{skill.name}: الترويسة غير صحيحة")
    elif len(m[2]) > 1024 or re.search(r"[<>]", m[2]):
        errors.append(f"{skill.name}: الوصف طويل أو فيه رموز ممنوعة")
    if len(text.splitlines()) > 500:
        errors.append(f"{skill.name}: أطول من 500 سطر")
    for s in SECTIONS:
        if not re.search(rf"^## {'(مثال|أمثلة)' if s == 'مثال' else s}", text, re.M):
            errors.append(f"{skill.name}: قسم ناقص {s}")
    print(skill.name, len(text.splitlines()), "سطر،", len(wanted), "مراجع")

for f in ROOT.rglob("*.md"):
    if "Skills" in f.parts:
        continue
    for _, target in LINK.findall(f.read_text(encoding="utf-8")):
        if not (f.parent / target.split("#")[0]).exists():
            errors.append(f"رابط مكسور في {f.relative_to(ROOT)}: {target}")

print("\n".join(errors) if errors else "كل الفحوص نجحت")
sys.exit(bool(errors))
