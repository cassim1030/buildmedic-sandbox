# Workflow files for Cassim to paste in GitHub web editor

Codex intentionally did not push these workflow files.

## `.github/workflows/failing-dependency.yml`
```yaml
name: failing-dependency
on: [push, pull_request]
jobs:
  dependency:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python sandbox/dependency_app.py
```

## `.github/workflows/failing-test.yml`
```yaml
name: failing-test
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python -m unittest sandbox/test_test_app.py
```

## `.github/workflows/failing-lint.yml`
```yaml
name: failing-lint
on: [push, pull_request]
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python -m compileall -q . && exit 1
```
