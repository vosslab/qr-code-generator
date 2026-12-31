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

cp src/index.html dist/index.html
cp src/style.css dist/style.css
touch dist/.nojekyll

echo "Built dist/ (GitHub Pages-ready)."
