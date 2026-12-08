#!/bin/bash
# Publish site/index.html and the SVG drawings it links via Cloudflare Workers.
# Requires CLOUDFLARE_API_TOKEN (and optionally CLOUDFLARE_ACCOUNT_ID) in the environment.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(dirname "$here")"
site="$root/site"

if [ -z "${CLOUDFLARE_API_TOKEN:-}" ]; then
  echo "error: set CLOUDFLARE_API_TOKEN in the environment before deploying" >&2
  exit 1
fi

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
print(f"staged index.html and {len(refs)} drawings")
PY

if [ -z "${CLOUDFLARE_ACCOUNT_ID:-}" ]; then
  export CLOUDFLARE_ACCOUNT_ID="$(curl -sf -m 20 -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
    https://api.cloudflare.com/client/v4/accounts | python3 -c 'import json,sys;print(json.load(sys.stdin)["result"][0]["id"])')"
fi

cd "$here" && npx -y wrangler@4 deploy --config wrangler.jsonc
