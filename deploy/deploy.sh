#!/bin/bash
# Publish site/index.html, the previous design at classic/ and the SVG drawings they link via Cloudflare Workers.
# Uses CLOUDFLARE_API_TOKEN if set, otherwise falls back to existing local Wrangler OAuth login.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(dirname "$here")"
site="$root/site"

python3 "$site/build_page.py"
rm -rf "$here/dist" && mkdir -p "$here/dist"

python3 - "$site" "$here/dist" <<'PY'
import re, shutil, sys
from pathlib import Path
site, dist = Path(sys.argv[1]), Path(sys.argv[2])
s = (site / "index.html").read_text()
refs = sorted(set(re.findall(r'(?:src|href)="(canvas/[^"#?]+)"', s)))
for r in refs:
    (dist / r).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(site / r, dist / r)
shutil.copy2(site / "index.html", dist / "index.html")
shutil.copy2(site / "favicon.svg", dist / "favicon.svg")
(dist / "classic").mkdir()
shutil.copy2(site / "classic" / "index.html", dist / "classic" / "index.html")
print(f"staged index.html, classic/index.html and {len(refs)} drawings")
PY

if [ -n "${CLOUDFLARE_API_TOKEN:-}" ] && [ -z "${CLOUDFLARE_ACCOUNT_ID:-}" ]; then
  export CLOUDFLARE_ACCOUNT_ID="$(curl -sf -m 20 -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
    https://api.cloudflare.com/client/v4/accounts | python3 -c 'import json,sys;print(json.load(sys.stdin)["result"][0]["id"])')"
fi

cd "$here" && npx -y wrangler@4 deploy --config wrangler.jsonc
