# Changelog

## v0.2.0 — 2026-12-13

- Add optional `no_test` reason for claims without a behavior test.
- Add `check --require-tests`: every claim needs `test` or `no_test`; a missing one is `test-missing`.
- Reject configs that set both `test` and `no_test`.
- Tests: 10.

## v0.1.0 — 2026-12-13

- Initial release: `check` and `list`, cross-root `contracts.toml`, `expect` / `forbid`, optional bound Python test.
