# Local artifacts and future releases

The distribution and executable are both named `forgehand`. Source metadata in pyproject.toml sets the version. An installed version is independent of whether a public release exists.

## Build from a trusted checkout

Use a fresh virtual environment and an empty dist directory for each version.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install build
.venv/bin/python -m build
(cd dist && shasum -a 256 *.whl *.tar.gz > SHA256SUMS)
```

## Install without a registry

Verify the checksum against a trusted copy before installation. A checksum distributed alongside an artifact alone cannot establish authorship.

```sh
(cd dist && shasum -a 256 -c SHA256SUMS)
python3 -m venv .try
.try/bin/python -m pip install --no-index --no-deps dist/forgehand-0.1.0-py3-none-any.whl
.try/bin/forgehand --version
.try/bin/forgehand doctor --json
.try/bin/forgehand inspect .
.try/bin/python -I -m unittest discover -s tests -v
```

## Release checklist

1. Review the exact release commit, changelog, version, license and distribution name. Choose a license before public distribution.
2. Build from a clean checkout in a dedicated trusted environment. Inspect wheel contents. Test the wheel on supported platforms, including the minimum Python version. Never reuse PR artifacts.
3. With explicit authorization, tag the tested revision, create a draft [GitHub Release](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases), attach wheel, source archive and SHA256SUMS, and verify downloads before publishing. No publishing token belongs in review CI.
4. Users can pass a trusted wheel URL with a verified `#sha256=...` fragment directly to [pip](https://pip.pypa.io/en/stable/cli/pip_install/). [GitHub Packages](https://docs.github.com/en/packages/learn-github-packages/introduction-to-github-packages) has no native PyPI registry. A Release URL is a file URL, not a pip index.
5. For a private index consider [GitLab PyPI](https://docs.gitlab.com/user/packages/pypi_repository/). Disable public forwarding, use a single trusted index and keep credentials out of commands and logs. Avoid mixing private and public indexes. A Homebrew tap can pin released artifacts by checksum once the release location is stable.
