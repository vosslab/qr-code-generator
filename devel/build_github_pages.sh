#!/usr/bin/env bash
# Run ./devel/build_github_pages.sh to build the TypeScript site for GitHub Pages.
#
# Contract:
#   - Wipes dist/ from scratch.
#   - Use the project's local release checks for type-checking and tests.
#   - Resolves the entry: src/main.ts preferred, src/init.ts legacy fallback.
#     Aborts with an actionable error if neither exists.
#   - Bundles the entry into dist/main.js with esbuild (ESM, es2020,
#     browser, minified, with sourcemap).
#   - Copies src/index.html and src/style.css into dist/.
#   - Writes dist/.nojekyll so GitHub Pages serves files starting with _.
#
# Publish the HTML, CSS and JavaScript module as separate files.

set -euo pipefail
repo_root="$(git rev-parse --show-toplevel)"
cd "$repo_root"

# Resolve entry point.
if [ -f "src/main.ts" ]; then
	ENTRY="src/main.ts"
elif [ -f "src/init.ts" ]; then
	ENTRY="src/init.ts"
	echo "WARNING: using legacy src/init.ts. Rename to src/main.ts." >&2
else
	echo "ERROR: no entry point. Create src/main.ts (preferred) or src/init.ts." >&2
	exit 1
fi

rm -rf dist
mkdir -p dist

./node_modules/.bin/esbuild "$ENTRY" \
	--bundle \
	--format=esm \
	--target=es2020 \
	--platform=browser \
	--minify \
	--sourcemap \
	--outfile=dist/main.js

# A new deployment must load matching UI, worker and Python code.
revision="$(git rev-parse --short HEAD)"
sed "s/main.js\"/main.js?v=$revision\"/; s/style.css\"/style.css?v=$revision\"/" src/index.html > dist/index.html
cp src/style.css dist/style.css
touch dist/.nojekyll

./node_modules/.bin/esbuild src/worker.ts --bundle --format=esm --target=es2020 \
	--platform=browser --minify --outfile=dist/worker.js
cp -R src/fonts src/styles dist/
cp node_modules/zxing-wasm/dist/reader/zxing_reader.wasm dist/
cp node_modules/zxing-wasm/LICENSE dist/zxing-wasm-LICENSE.txt
cp node_modules/pyodide/{pyodide.mjs,pyodide.asm.mjs,pyodide.asm.wasm,pyodide-lock.json,python_stdlib.zip} dist/

# Ship the two wheels locally so QR generation needs no external requests.
read -r version pillow digest < <(node -e '
const {packages} = require("./node_modules/pyodide/pyodide-lock.json");
console.log(require("pyodide/package.json").version,packages.pillow.file_name,packages.pillow.sha256)')
curl -fsSL --retry 2 "https://cdn.jsdelivr.net/pyodide/v$version/full/$pillow" -o "dist/$pillow"
echo "$digest  dist/$pillow" | shasum -a 256 -c -
curl -fsSL --retry 2 https://pypi.org/packages/py3/s/segno/segno-1.6.6-py3-none-any.whl -o dist/segno.whl
echo '28c7d081ed0cf935e0411293a465efd4d500704072cdb039778a2ab8736190c7  dist/segno.whl' | shasum -a 256 -c -
zip -q dist/generator.zip response_code_lib/*.py data/lego_catalog.json src/browser.py
echo "Built dist/ (GitHub Pages-ready)."
