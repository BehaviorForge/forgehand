<img src="docs/forgehand.svg" width="84" alt="ForgeHand hammer">

# ForgeHand

ForgeHand is a local CLI for **iOS, Android and Godot development**. Developers and coding agents can check for tools such as Xcode, ADB and Godot and identify project types without running project code.

Version 0.1.0 provides two offline commands, `doctor` and `inspect`, with optional JSON output. Both use the Python standard library. Build automation, UI capture and store delivery are on the [roadmap](docs/ROADMAP.md).

## Run with Docker

Build from this checkout, then inspect the current directory without installing Python on the host.

```sh
docker build -t forgehand:local .
docker run --rm --network=none --read-only --mount "type=bind,src=$PWD,dst=/work,readonly" forgehand:local inspect --json
```

[Docker usage](docs/DOCKER.md) includes a shell shortcut and notes on host permissions. In Docker, doctor reports container tools.

## Install once on macOS or Linux

With [pipx](https://pipx.pypa.io/) and Python 3.11+ on PATH, run the following from a trusted checkout. On macOS you can install pipx with `brew install pipx`.

```sh
pipx install .
pipx ensurepath
```

Open a new terminal and run `forgehand doctor` from any directory. For an offline install, use a verified wheel in place of the dot. Use one installation method at a time. There is no ForgeHand Homebrew formula yet.

## Try it in a temporary environment

From a trusted checkout on macOS or Linux, create a private environment.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
source .venv/bin/activate
forgehand --version
forgehand doctor
forgehand inspect .
forgehand inspect ../another-project --json
```

On Windows use `.venv\Scripts\python.exe -m pip install .` and `.venv\Scripts\forgehand.exe`. Installing from source may download build tools. For an offline install use a [local wheel](docs/RELEASES.md). No public package is required. Avoid installing an unverified namesake from a registry.

## What it tells you

`doctor` checks for git, godot, xcodebuild, adb, gradle, java and node without starting them. A match means executable discovery succeeded. SDK readiness, signing and tool versions are outside this check. Missing optional tools do not fail the command.

`inspect [directory]` looks for known files for Godot, Python, Swift, Node, Gradle and Maven plus Xcode project and workspace directories. It skips nested entries and child symlinks. It reports suffixes for Xcode to avoid returning project names. It does not read manifests or evaluate project code.

For a directory containing only a Godot project marker, `forgehand inspect --json` prints

```json
{"schema_version": 1, "command": "inspect", "markers": {"project.godot": "godot"}}
```

With `--json` a valid invocation emits one object on stdout. Exit 0 includes an empty result. An unreadable root returns 1 and error code `unreadable_directory`. Usage errors return 2 with argparse diagnostics on stderr. Consumers should check the schema version and ignore unknown fields.

## Project

[Integrations](docs/INTEGRATIONS.md) · [Architecture](docs/ARCHITECTURE.md) · [Milestones](docs/ROADMAP.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Review CI](docs/CI.md) · [Releases](docs/RELEASES.md)

This prototype has no build, credential, upload or mutation commands. Shell completion is planned.

## License

[MIT](LICENSE) © 2026 Igor P and ForgeHand contributors.
