---
title: "Walk test"
created: 2026-12-14
---
pass
2026-12-13T15:07:16Z · dsw walktest .

## Q1 where

Step: 0.2.0 adds `no_test` and `--require-tests`; installed locally for validation.

## Q2 next

One thing: add `no_test` to claims without behavior tests, then keep `python3 -m unittest discover -s tests -t .` green.

## Q3 last check

workspace: pass | 2026-12-13T13:44:50Z | dsw check . | domain: pass | 2026-12-13T15:05:09Z | python3 -m unittest discover -s tests -t .

