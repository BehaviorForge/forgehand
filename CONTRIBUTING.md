# Contributing

Open an issue for the smallest observable improvement. Use one branch and pull request per change, including changes by maintainers. Keep code, comments, commits and discussions in English. Use synthetic fixtures. Never submit credentials, real customer data or unredacted logs.

From a trusted checkout in a fresh virtual environment run

```sh
python -m pip install .
python -I -m unittest discover -s tests -v
forgehand inspect --json
```

Reinstall after source changes. Installation and tests execute code. Review external contributions with [isolated CI](docs/CI.md).

Maintainers should protect main, require pull requests and independent review, dismiss stale approvals, disallow bypass and require review of the most recent push. A second reviewer is needed to enforce independent approval. Review changes to CI, packaging, tests and dependencies first. Record the full tested SHA on the PR. Compare it to the current head before merging. A new push requires fresh approval and testing. This prototype does not report a required status check to GitHub automatically.
