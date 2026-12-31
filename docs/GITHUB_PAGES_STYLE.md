# GitHub Pages style

> This file is vendored. Local changes can and will be overwritten by propagation.

## Manager responsibilities

Pair `githubpages` with the site's builder in `REPO_TYPE`. Use `typescript,githubpages`
or `zensical,githubpages`. For a site marked only `githubpages`, add its builder so
propagation supplies the matching seed. Keep the existing site on its chosen builder.

Keep the inactive `deploy-pages.yml` seed at the repository root throughout site work,
including after activation. Assign agents the root seed and local build scripts. Reserve
installation and changes to the active workflow for a human.

A human selects GitHub Actions as the Pages source and manually copies the root seed to
`.github/workflows/deploy-pages.yml`. Keep both files. For an existing installation, compare
the two copies and have the human apply reviewed changes while preserving site-specific build
steps and schedules. Propagation supplies a missing seed and refreshes this guide.

## Separate source and output

Run `./devel/build_github_pages.sh` from the repository root for either site family.
Edit TypeScript sources in `src/` and new MkDocs Material content in `site_docs/`.
Keep repository guidance in `docs/`. Preview and test the same `dist/` directory that
Actions uploads. The build can replace everything in that directory.

For an existing site, keep the configured source directory. When changing the output
directory, update the build, local test server, ignore rules and Pages upload path together.

## Migrate an existing builder

Before propagating to a site with a tracked `build_github_pages.sh` at the root, use
`git mv build_github_pages.sh devel/build_github_pages.sh` to preserve its custom steps.
If both copies exist, reconcile the site-specific steps in `devel/`. Keep the script
executable and resolve paths from the repository root. Update package scripts, preview
and test commands, and the root workflow seed together. Have a human sync the installed
workflow before the next push.

## Keep actions current

Always use the latest stable major tag for every GitHub Action in the workflow.

- Before pushing, check each `uses:` entry against the action's official GitHub Releases
  page. Review changes to inputs and runner requirements locally.
- Advance each tag as soon as the new stable major is available. For example, when GitHub
  publishes [deploy-pages v6 as a stable release](https://github.com/actions/deploy-pages/releases),
  change `actions/deploy-pages@v5` to `actions/deploy-pages@v6`.
- Update the root seed locally. A human applies the same version updates to the installed
  workflow, preserving site-specific steps. Keep version checks and updates local.

## Before every push

**All gates run locally before pushing.** The manager confirms the following work is complete
on the revision being pushed.

- Update dependencies locally, run audits and commit the reviewed versions and lockfiles.
- Run applicable type checks, lint, unit tests, browser tests and font checks locally.
- Build the production site locally with the committed dependencies. Inspect the generated
  entry page, links, fonts and assets at the published base path. Resolve failures locally.
- Apply the browser checks in `docs/WEB_STYLE.md` to the built site. Test keyboard navigation
  and narrow-screen reflow on a representative page. Check that critical images load directly
  from the generated markup and that optional resources leave the page usable while loading.
- Trace the workflow through build scripts, package hooks and generator settings. Keep checks
  such as `tsc --noEmit`, `devel/check_codebase.sh` and strict warning enforcement in local commands.

## Publish automatically from main

Once installed, GitHub Actions automatically updates GitHub Pages on every push to `main`.
Actions only installs the committed dependencies, builds the site, uploads the generated
directory and publishes it. Keep that same scope in every command Actions calls.

For TypeScript, Actions installs with `npm ci --no-audit`. Run `./devel/update_dependencies.sh`,
`./devel/check_codebase.sh`, `./devel/build_github_pages.sh` and
`./devel/run_playwright_tests.sh` locally. Preview the site with `./devel/run_web_server.sh`.
Review `package.json` and `package-lock.json` together. Validate Node changes locally.
Check that `dist/index.html` loads `main.js` as a module and that `dist/.nojekyll` is present.

For MkDocs Material, Actions installs the reviewed dependencies from `pip_requirements.txt`.
Keep site generation in the build script. Use `theme.name: material` in `mkdocs.yml` and
follow `docs/ZENSICAL_STYLE.md` for local validation.
