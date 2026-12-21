# Releases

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

1. Review the exact release commit, changelog, version, license and distribution name. Check the MIT license in the wheel and source archive.
2. Build from a clean checkout in a dedicated trusted environment. Inspect wheel contents. Test the wheel on supported platforms, including the minimum Python version. Never reuse PR artifacts.
3. With explicit authorization, tag the tested revision, create a draft [GitHub Release](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases), attach wheel, source archive and SHA256SUMS, and verify downloads before publishing. No publishing token belongs in review CI.
4. Users can pass a trusted wheel URL with a verified `#sha256=...` fragment directly to [pip](https://pip.pypa.io/en/stable/cli/pip_install/). [GitHub Packages](https://docs.github.com/en/packages/learn-github-packages/introduction-to-github-packages) has no native PyPI registry. A Release URL is a file URL, not a pip index.
5. Publish the universal wheel with every stable release. Verify its digest against SHA256SUMS and update the [Homebrew formula](https://github.com/BehaviorForge/homebrew-tap) through a linked PR. Homebrew users get the reviewed version through brew update and brew upgrade.

## Container publication

Publishing a GitHub Release triggers [Release container](../.github/workflows/container.yml). A tag push or a draft alone does not publish an image. Use a reviewed commit on main, a tag vX.Y.Z matching pyproject.toml and an authorized maintainer account. A prerelease suffix such as -rc.1 is allowed. Release automation using the default Actions token may not trigger a second workflow.

Native Linux runners build and smoke-test each architecture. Only the push steps receive registry credentials. Temporary platform tags include the run ID. The publish job creates a combined version tag and updates latest only when the release is the current stable release. Rerun a failed job for the same release after checking logs. Never move a published tag.

On first publication set the GHCR package visibility to public and test anonymous pulls. Package visibility is separate from repository visibility. Inspect the manifest with `docker buildx imagetools inspect ghcr.io/behaviorforge/forgehand:latest`. See [GitHub Container Registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry).
