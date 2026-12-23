#!/bin/sh
# haider-marketing-agency/ is the source. This refreshes the plugin copy and the two download files.
set -e
cd "$(dirname "$0")/.."
N=haider-marketing-agency
rm -rf plugin/skills "$N.zip" "$N.skill"
mkdir -p plugin/skills
cp -R "$N" "plugin/skills/$N"
find . -name __pycache__ -type d -prune -exec rm -rf {} +
zip -qr -X "$N.zip" "$N"
cp "$N.zip" "$N.skill"
