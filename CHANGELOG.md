# Changelog

## Unreleased

- .NET / NuGet: check `NuGet` packages in `packages.lock.json` (`Project` references skipped, deduplicated across target frameworks; unlisted 1900 timestamps treated as unknown; SemVer 2 versions looked up too). Thanks @Dhrumil1411 (#10).
- Elixir / Hex: check `hexpm` packages in `mix.lock` (`:git`, `:path`, and private repos or organizations skipped; older lockfiles without the outer checksum or repo work too). Thanks @Dhrumil1411 (#11).
- Dart / Flutter: check `pub.dev` packages in `pubspec.lock` (`sdk`, `path`, `git` and private hosted packages are skipped). Thanks @Dhrumil1411 (#9).
- Pipenv: check PyPI pins in the `default` and `develop` groups of `Pipfile.lock`. Thanks @Golden007-prog (#6).
- Config file: `.too-fresh.toml` or `[tool.too-fresh]` in `pyproject.toml` (found from the current directory up to the git root) can set `days`, `ignore`, `strict` and `jobs`. Flags override it; `--config FILE` picks one explicitly; unknown keys fail with exit 2.
- PHP and Ruby: `composer.lock` (Packagist) and `Gemfile.lock` / `gems.locked` (rubygems.org). Path repos, `dev-` branches, git and private gem sources are skipped. Platform gems are looked up for their platform.
- `--changed-only [REF]` checks only the versions that differ from a git ref (PR base in GitHub Actions, `HEAD` locally). Lockfiles that are new in the diff count as fully changed. The Action takes `changed-only: true`.

## 0.1.0 (2026-11-17)

- First release: npm, pnpm, yarn (v1 and berry), bun, uv, poetry, requirements.txt, Cargo.lock and go.sum against npm, PyPI, crates.io and the Go proxy. `--days`, `--ignore`, `--json`, `--strict`, GitHub Action.
