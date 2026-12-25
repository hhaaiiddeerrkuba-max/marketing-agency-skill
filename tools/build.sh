#!/bin/sh
# The three skill folders are the source. This refreshes the plugin copy, the download files, and the plugin zip for «Upload plugin».
# The page: change identity/, then python3 tools/build_page.py, then this.
# Same content gives the same zip (fixed dates, sorted names), so nothing is uploaded again for no reason.
set -e
cd "$(dirname "$0")/.."
export TZ=UTC LC_ALL=C

find . -name __pycache__ -type d -prune -exec rm -rf {} +
rm -rf plugin/skills marketing-agency-plugin.zip
mkdir -p plugin/skills
T=$(mktemp -d)
for N in haider-marketing-agency haider-character-3d haider-cinema-3d; do
  test -f "$N/SKILL.md"
  cp -R "$N" "plugin/skills/$N"
  rm -f "$N.zip" "$N.skill"
done
cp -R plugin/. "$T/"
find "$T" -exec touch -d '2026-01-01T00:00:00Z' {} +
ROOT=$PWD
(cd "$T" && find .claude-plugin README.md skills -type f | sort | zip -q -X "$ROOT/marketing-agency-plugin.zip" -@)
for N in haider-marketing-agency haider-character-3d haider-cinema-3d; do
  (cd "$T/skills" && find "$N" -type f | sort | zip -q -X "$ROOT/$N.zip" -@)
  cp "$N.zip" "$N.skill"
done
rm -rf "$T"
ls -la ./*.zip
