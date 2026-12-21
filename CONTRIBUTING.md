# Contributing

Open an issue for the smallest observable improvement. Describe the outcome and verification in the issue. Put `Closes #123` in the PR body with the real issue number. Use one branch and pull request per change, including changes by maintainers. Keep code, comments, commits and discussions in English. Use synthetic fixtures. Never submit credentials, real customer data or unredacted logs.

From a trusted checkout in a fresh virtual environment run

```sh
python -m pip install .
python -I -m unittest discover -s tests -v
forgehand inspect --json
```

Reinstall after source changes. Installation and tests execute code. Review external contributions with [isolated CI](docs/CI.md).

Never push directly to main. Review workflow, packaging, test and dependency changes first. Follow the [review gate](docs/CI.md). Owner contributions from an owner-controlled branch still require a linked PR and a successful isolated check. Other contributors need independent review of the current commit before testing.
