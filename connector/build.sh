#!/bin/sh
# Puts the connector and the code it shares with the website into docs/spending-analyzer.mcpb.
set -e
cd "$(dirname "$0")"
tmp=$(mktemp -d)
node -e '
const fs = require("fs"), m = JSON.parse(fs.readFileSync("manifest.json", "utf8")), { spawnSync } = require("child_process");
const r = spawnSync("node", ["server/index.js"], { input: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/list" }) + "\n" });
m.tools = JSON.parse(r.stdout).result.tools.map(t => ({ name: t.name, description: t.description }));
fs.writeFileSync(process.argv[1], JSON.stringify(m, null, 2));' "$tmp/manifest.json"
mkdir -p "$tmp/server/vendor"
cp server/index.js ../docs/rules.js ../docs/pipeline.js ../docs/plan.js ../docs/book.js ../docs/examples.js "$tmp/server/"
cp ../docs/vendor/* "$tmp/server/vendor/"
cp ../LICENSE README.md "$tmp/"
out="$(cd ../docs && pwd)/spending-analyzer.mcpb"
rm -f "$out"
(cd "$tmp" && zip -qrX "$out" .)
rm -r "$tmp"
ls -la "$out"
