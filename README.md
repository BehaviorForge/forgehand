<div align="center">
  <img src="docs/forgehand.svg" width="82" height="82" alt="">
  <h1>ForgeHand</h1>
  <p>Inspect an iOS, Android or Godot project before you run it.</p>
  <p><a href="#install">Install</a> · <a href="#try-it">Try it</a> · <a href="#json-for-scripts-and-agents">JSON output</a> · <a href="https://github.com/BehaviorForge/forgehand/releases/latest">Latest release</a> · <a href="LICENSE">MIT</a></p>
</div>

Just opened an unfamiliar checkout? Run `forgehand inspect` to see which project files are present, then `forgehand doctor` to see which tools your shell can find. Both commands work offline. Neither executes project code or starts the tools it finds.

<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/media/cli-static.png">
    <img src="docs/media/cli.gif" width="820" alt="ForgeHand finds Xcode and Godot on PATH, reports missing adb and Gradle, then lists three project markers as text and JSON.">
  </picture>
</p>

<details>
<summary>Read the demo as text</summary>

This example uses ForgeHand 0.1.0 on macOS and a sample directory containing two empty files and an empty Xcode project directory. Tool availability will vary. The final command uses [jq](https://jqlang.org/) to display just the markers.

```console
$ forgehand doctor
Darwin · Python 3.14.7
git          found
godot        found
xcodebuild   found
adb          missing
gradle       missing
java         found
node         found

$ forgehand inspect
xcode      .xcodeproj
gradle     build.gradle.kts
godot      project.godot

$ forgehand inspect --json | jq .markers
{
  ".xcodeproj": "xcode",
  "build.gradle.kts": "gradle",
  "project.godot": "godot"
}
```

</details>

## Install

Choose one method. Use a native install to check host tools such as Xcode.

### Homebrew · macOS and Linux

```sh
brew tap behaviorforge/tap
brew install behaviorforge/tap/forgehand
```

To upgrade, run `brew update` followed by `brew upgrade behaviorforge/tap/forgehand`. The [tap](https://github.com/BehaviorForge/homebrew-tap) supplies a verified release wheel and Homebrew manages Python.

<details>
<summary>Docker · Linux containers on amd64 and arm64</summary>

```sh
docker run --rm ghcr.io/behaviorforge/forgehand:latest --version
docker run --rm --network=none --read-only \
  --mount "type=bind,src=$PWD,dst=/work,readonly" \
  ghcr.io/behaviorforge/forgehand:latest inspect --json
```

The mount exposes the current directory to the container for reading. Inside Docker, `doctor` reports the container's tools. See [Docker usage](docs/DOCKER.md) for updates, local builds and external drives.

</details>

<details>
<summary>pipx · Python 3.11 or later</summary>

Install a [release wheel](https://github.com/BehaviorForge/forgehand/releases) directly with [pipx](https://pipx.pypa.io/).

```sh
pipx install https://github.com/BehaviorForge/forgehand/releases/download/v0.1.0/forgehand-0.1.0-py3-none-any.whl
pipx ensurepath
```

Open a new terminal to use `forgehand`. For an offline install, use a [verified local wheel](docs/RELEASES.md).

</details>

<details>
<summary>From a trusted checkout · virtual environment</summary>

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/forgehand --version
```

On Windows use `.venv\Scripts\python.exe -m pip install .` and `.venv\Scripts\forgehand.exe`. Installing from source may download build tools. Both CLI commands use only the Python standard library at runtime.

</details>

## Try it

Run these commands from a project directory.

```sh
forgehand --version
forgehand inspect .
forgehand doctor
forgehand inspect . --json
```

| Command | What it checks | What the result means |
| --- | --- | --- |
| `inspect [directory]` | Top-level filenames and Xcode directory suffixes | A marker suggests a project type. For example, a Gradle file alone cannot establish Android support. |
| `doctor` | `git`, `godot`, `xcodebuild`, `adb`, `gradle`, `java` and `node` on PATH | An executable is discoverable. Its version, SDK configuration and signing setup are unchecked. |

If the app lives in a subdirectory, point directly to it with `forgehand inspect ./apps/game`. The scan skips child symlinks and never descends into folders or reads manifest contents.

<details>
<summary>Supported project markers</summary>

| Type | Files or directories |
| --- | --- |
| Xcode | Directories ending in `.xcodeproj` or `.xcworkspace` |
| Gradle | `build.gradle`, `build.gradle.kts`, `settings.gradle`, `settings.gradle.kts` |
| Godot | `project.godot` |
| Swift | `Package.swift` |
| Python | `pyproject.toml` |
| Node | `package.json` |
| Maven | `pom.xml` |

For Xcode the report shows only the suffix, so project names stay out of logs.

</details>

## Xcode context (unreleased)

Run `forgehand context ./ios --json` from a trusted development installation. It lists all top-level Xcode projects and workspaces, SwiftPM and CocoaPods marker files, familiar directories and documentation. Names may be private. Use `inspect` to report suffixes only.

```sh
forgehand context ./ios
forgehand context . --platform ios --json
```

A root with `project.godot` uses Godot by default. Choose `--platform ios` to select the Xcode adapter or `--platform godot` to require Godot. A Swift package or Xcode container alone cannot confirm iOS support.

### Xcode views

- `forgehand context ./ios --modules` lists targets by project with local target dependencies and per-configuration Swift and iOS versions. Only literal target settings are reported. Missing, inherited and computed versions stay unknown.
- `forgehand context ./ios --tests` shows unit and UI test targets, shared schemes and test plan references. It reads test target names from root-level `.xctestplan` files.
- `forgehand context ./ios --dependencies` shows locked SwiftPM and CocoaPods versions, local package names and Swift products linked by target. A product name can differ from a package identity.
- `forgehand context ./ios --architecture` connects declared targets, products, schemes and test plans. It summarizes lockfiles by count. Use `--dependencies` for the individual versions.

Each view selects Xcode and accepts `--json`. A partial report includes `warnings` for unreadable or unsupported metadata. Review the warnings before treating an empty list as evidence.

### Read the map

For example, to find what the app depends on before editing a feature, run `forgehand context ./ios --architecture`. A project with a framework and a shared scheme might show these lines.

```text
Demo.xcodeproj/Demo (application)
  depends_on -> Demo.xcodeproj/Core
Demo.xcodeproj/Core (framework)
Demo.xcodeproj/xcshareddata/xcschemes/CI.xcscheme (scheme)
  builds -> Demo.xcodeproj/Demo
  tests -> Demo.xcodeproj/DemoTests
```

With `--json`, look up `architecture["Demo.xcodeproj/Demo"].links.depends_on`. Keys identify nodes within the report. An `unresolved` entry needs inspection. [Map semantics and limits](docs/ARCHITECTURE.md#xcode-architecture-map).

## Godot context (unreleased)

Where does a game start? Which scripts are loaded globally? From a trusted installation of the development version, point the command at the directory containing `project.godot`.

```sh
forgehand context ./game
forgehand context ./game --json
```

For example, a small game might report the following.

```json
{
  "schema_version": 1,
  "command": "context",
  "engine": "godot",
  "project_name": "Lantern",
  "godot_version_hint": "4.4",
  "main_scene": "res://scenes/start.tscn",
  "autoloads": {"Audio": "res://scripts/audio.gd"},
  "directories": ["scenes", "scripts"],
  "docs": ["README.md", "docs/TESTING.md"]
}
```

Omit the directory to use the current one. The command reads selected declarations from a UTF-8 `project.godot` up to 1 MiB and checks a fixed list of paths. It never follows scene references or reads the listed documents. Review names and resource paths before sharing the report. Use `inspect` for filename-only discovery.

[Fields, limitations and errors](docs/ARCHITECTURE.md#godot-context)

## Shell completion (unreleased)

From a trusted installation of the development version, run the line for your shell in the current terminal. In zsh, initialize completion with `autoload -Uz compinit && compinit` first if needed.

```sh
source <(forgehand completion zsh)   # zsh
source <(forgehand completion bash)  # Bash
```

Try typing `forgehand ins` and pressing Tab, then try `forgehand inspect --j`. The scripts also suggest directories for `inspect` and `context`. Completion runs inside the shell without starting ForgeHand or executing project code. No startup files are modified.

## JSON for scripts and agents

`doctor`, `inspect` and `context` accept `--json`. A directory containing only `project.godot` produces this report with `forgehand inspect --json`.

```json
{"schema_version": 1, "command": "inspect", "markers": {"project.godot": "godot"}}
```

Check the exit code before parsing stdout. For JSON responses, check `schema_version` and ignore unknown fields.

| Exit code | Meaning |
| --- | --- |
| `0` | Success, including empty markers or missing optional tools |
| `1` | `inspect` reports `unreadable_directory`. For `context`, check the [project error code](docs/ARCHITECTURE.md#godot-context). |
| `2` | Invalid arguments. The CLI writes usage information to stderr. |

## Contribute

Start with a [good first issue](https://github.com/BehaviorForge/forgehand/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22) or [describe your workflow](https://github.com/BehaviorForge/forgehand/issues/new/choose). See [Contributing](CONTRIBUTING.md) for local tests and the [review process](docs/CI.md) for pull requests.

Version 0.1.0 focuses on read-only discovery. Build automation, UI capture and store delivery are on the [roadmap](docs/ROADMAP.md).

[Architecture](docs/ARCHITECTURE.md) · [Integrations](docs/INTEGRATIONS.md) · [Security](SECURITY.md) · [Releases](docs/RELEASES.md) · [MIT license](LICENSE)
