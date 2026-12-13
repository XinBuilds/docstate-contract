# Workspace control（docstate-contract）

## Current step

- Step: 0.2.0 released on GitHub/PyPI; adds `no_test` and `--require-tests`.

## Latest domain check

- [checks/latest.md](checks/latest.md) (2026-12-13T15:27:12Z pass)

## Workspace check

- [checks/workspace.md](checks/workspace.md) (2026-12-13T13:38:44Z pass)

## Next action

- One thing: add `no_test` to claims without behavior tests, then keep `python3 -m unittest discover -s tests -t .` green.
