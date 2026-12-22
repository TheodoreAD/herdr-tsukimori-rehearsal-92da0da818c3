# Agent instructions for herdr-tsukimori

Cross-tool instructions for AI coding agents working in this repository. There is no `CLAUDE.md`:
Claude Code reads this file itself, and a `CLAUDE.md` anywhere on the path would switch that off.

## What this is

Mods and a layout for the [Herdr](https://herdr.dev) terminal app, in `config/herdr-app/`: the
`mods/` (plain JavaScript that Herdr's own engine loads, no build step), the `layouts/`, `themes/`,
`shared/` modules and `types/`. `tests/herdr_mods/` holds their unit tests and
`tests/herdr_mods_integration/` the slow tier. `tasks/` is Python: repo-tasks' shared tasks plus the
`herdr` ones. [`docs/herdr.md`](docs/herdr.md) is the page for a person, and `contributing/` holds
the decisions behind the layout.

Before changing a mod, load the `herdr-mods-taudelta` skill (from `agent-skills`) for what Herdr's
engine has and lacks, and how to probe the running app without leaving anything behind.

## The gate

```shell
inv quality.precommit   # fix, then check: ruff, dprint, Biome, tsc --checkJs, basedpyright, every test
```

Run it before every commit, markdown included. **Never call `ruff`, `dprint`, `biome` or `tsc`
directly**: `inv quality.*` bakes in the flags, and the JavaScript tools come from this repo's
lockfile (`inv javascript.install`), never from a global install. CI runs the same gate and the
version rules (`inv semver.verify`) on every pull request.

## Rules that fire while you are editing something else

- **No stretch of script may run longer than about 300 ms without a pause.** Herdr's engine ends one
  at roughly half a second with no error, and a task that set `busy` first then never clears it.
  Parsing or walking anything that grows with a transcript goes through `shared/slices.js`'s
  `eachPiece` and the Host's `pause`. A Node test cannot see this.
- **A mod cannot import outside its own folder**, so `config/herdr-app/shared/` is copied into each
  mod that uses it. Edit the source, run `inv herdr.sync-shared`, and commit the copies with it: a
  copy that differs fails `tests/unit/test_herdr_shared.py`.
- **A file listed in `config/herdr-app/tsconfig.strict.json` never leaves it.** Type new code with
  JSDoc, and add a file once all its parameters are annotated.
- **The golden files** (`tests/herdr_mods/**/golden/*.json`) are written whole by their generators
  and excluded from dprint. Regenerate, never hand-edit.
- **The session panel shows the focused terminal's session**, which may be a private one. Do not
  switch tabs to get a picture, and put nothing seen there into a file, a commit or an issue.
- **No GitHub topics `herdr-mod` or `herdr-layout`, and no listing in a directory, until the owner
  says the repository is ready.** Those are what make Herdr's tooling find and enrol it.

## Branches, pull requests, releases

- **`main` holds releases only.** Every change goes to `develop` through a pull request, squashed. A
  release or a hotfix goes to `main` through a pull request merged with a **merge commit**, and the
  sync of `main` back into `develop` is merged the same way. A squash there leaves `develop` with a
  conflict at the next release.
- **Never push to `main` or `develop`**; the rulesets refuse it. The `guard` check fails any pull
  request into `main` that is not `release/*` or `hotfix/*`.
- Releases are `inv gitflow.release-start`, `release-finish`, `release-finalize`; hotfixes the
  `hotfix-*` ones. `inv protect.status` says whether the rulesets are still as intended.
- The version lives in `pyproject.toml`; repo-tasks writes it to `config/herdr-app/package.json`
  too. `develop` holds `X.Y.0.dev0`. Never edit either by hand.
- The pull request description, the squash commit and the release notes have different readers and
  different lengths; the `pr-scribe` and `release-herald` skills write them, and a description over
  about 500 words is a sign the reasoning belongs in the commits.

## Running the Python half

`inv dev-env.setup` once after cloning, then plain `pytest` and `inv`, not `uv run`.
