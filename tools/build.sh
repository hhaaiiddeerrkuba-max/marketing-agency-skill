#!/bin/sh
# The three skill folders are the source. This refreshes the plugin copy, the download files, and the plugin zip for «Upload plugin».
# The page: change identity/, then python3 tools/build_page.py, then this.
set -e
cd "$(dirname "$0")/.."
find . -name __pycache__ -type d -prune -exec rm -rf {} +
rm -rf plugin/skills dist
mkdir -p plugin/skills dist
for N in haider-marketing-agency haider-character-3d haider-cinema-3d; do
  test -f "$N/SKILL.md"
  cp -R "$N" "plugin/skills/$N"
  rm -f "$N.zip" "$N.skill"
  zip -qr -X "$N.zip" "$N"
  cp "$N.zip" "$N.skill"
done
(cd plugin && zip -qr -X ../dist/marketing-agency-plugin.zip .claude-plugin skills)   # goes to the release page, not into the repository
ls -la ./*.zip dist
