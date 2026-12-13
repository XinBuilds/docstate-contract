# Workspace control（docstate-contract）

## Current step

- Step: 0.2.0 adds `no_test` and `--require-tests`; installed locally for validation.

## Latest domain check

- [checks/latest.md](checks/latest.md) (2026-12-13T22:38:44+0900 pass)

## Workspace check

- [checks/workspace.md](checks/workspace.md) (2026-12-13T13:38:44Z pass)

## Next action

- One thing: add `no_test` to claims without behavior tests, then keep `python3 -m unittest discover -s tests -t .` green.
