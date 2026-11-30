#!/bin/sh
# Renders each page in docs/linkedin/src to a 2x PNG in docs/linkedin/ (headless Chrome).
cd "$(dirname "$0")"
CHROME="/c/Program Files/Google/Chrome/Application/chrome.exe"
for f in ${@:-*.html}; do
  n="${f%.html}"
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=2 \
    --window-size=1080,1350 --virtual-time-budget=3000 \
    --screenshot="$(cygpath -w "$PWD/../$n.png")" "file:///$(cygpath -m "$PWD/$f")" 2>/dev/null
  echo "rendered $n.png"
done
