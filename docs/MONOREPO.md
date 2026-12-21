# Inspect a project in a monorepo

`forgehand inspect` performs a one-level scan of the target directory and never descends into subdirectories. When a repository keeps its apps under subdirectories and has no recognized marker at the root, running `inspect` at the root returns an empty `markers` object.

## Example layout

Consider this synthetic repository with empty marker files:

```text
monorepo/
└── apps/
    ├── game/
    │   └── project.godot
    └── mobile/
        └── settings.gradle.kts
```

## Commands and JSON output

Run `inspect` at the repository root:

```sh
forgehand inspect --json
```

```json
{"schema_version": 1, "command": "inspect", "markers": {}}
```

An empty `markers` object still exits with status `0`. The directory itself was readable and the command succeeded—there are simply no recognized markers at that top level. Exit status `1` (`"error": "unreadable_directory"`) is reserved for paths that do not exist or cannot be read, and exit status `2` is for invalid CLI arguments.

Point `inspect` directly at each app subdirectory to find its markers:

```sh
forgehand inspect ./apps/game --json
```

```json
{"schema_version": 1, "command": "inspect", "markers": {"project.godot": "godot"}}
```

```sh
forgehand inspect ./apps/mobile --json
```

```json
{"schema_version": 1, "command": "inspect", "markers": {"settings.gradle.kts": "gradle"}}
```
