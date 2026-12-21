# Inspecting projects in a monorepo

ForgeHand scans **one directory level only**. In a monorepo, run
`forgehand inspect` from each app directory rather than assuming the repository
root describes every project.

## Example layout

This synthetic repository contains a Godot app and an Android/Gradle app:

```text
monorepo/
├── apps/
│   ├── game/
│   │   └── project.godot
│   └── mobile/
│       └── settings.gradle.kts
└── README.md
```

There are no recognized project markers at the monorepo root. The app markers
are in their respective subdirectories.

## Inspect the repository root

From `monorepo/`, run:

```sh
forgehand inspect . --json
```

The actual JSON report is:

```json
{"schema_version": 1, "command": "inspect", "markers": {}}
```

An empty `markers` object is a successful result. ForgeHand found no supported
markers **at this directory level**; it does not mean the repository contains
no projects. The command exits with status `0`.

## Inspect each app

Run the following commands from `monorepo/`:

```sh
forgehand inspect apps/game --json
forgehand inspect apps/mobile --json
```

For the empty marker files in the example tree, the reports are:

**Godot app — `apps/game`:**

```json
{"schema_version": 1, "command": "inspect", "markers": {"project.godot": "godot"}}
```

**Gradle app — `apps/mobile`:**

```json
{"schema_version": 1, "command": "inspect", "markers": {"settings.gradle.kts": "gradle"}}
```

The JSON includes the schema version and command as well as the detected
markers. A Gradle marker identifies a Gradle settings file; it does not by
itself prove that an Android SDK or a working build environment is installed.

## Verify with temporary directories

You can reproduce the example without a game engine, Android SDK, or real
project files. From a trusted checkout with ForgeHand installed, run:

```sh
tmp="$(mktemp -d)"
mkdir -p "$tmp/apps/game" "$tmp/apps/mobile"
touch "$tmp/apps/game/project.godot"
touch "$tmp/apps/mobile/settings.gradle.kts"

forgehand inspect "$tmp" --json
forgehand inspect "$tmp/apps/game" --json
forgehand inspect "$tmp/apps/mobile" --json

rm -rf "$tmp"
```

The first command returns an empty `markers` object; the next two return the
Godot and Gradle markers shown above. The files are intentionally empty:
ForgeHand recognizes their names and does not read or execute their contents.

This example documents the current one-level scan. It does not enable recursive
discovery or change ForgeHand's inspection behavior.
