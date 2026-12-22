# Architecture

## 0.1 boundary

The console entry point and `python -m forgehand` share `forgehand.cli.main`. argparse selects a local probe. A probe returns plain data. The command renders text or schema-versioned JSON and sets the process exit code. The installed distribution supplies the version. There is no daemon, settings file, plugin loader, network client or persistent state.

`doctor` uses executable lookup. `inspect` visits one directory level and compares entries with a fixed set of markers. Both deliberately give bounded output without paths or arbitrary filenames. An empty marker set means unknown. A Gradle file alone cannot prove Android support. No claim about application architecture follows from a filename.

## Adapter selection

`context` preserves Godot schema 1 when a root contains `project.godot`. Otherwise it checks for Xcode containers or dependency markers. Explicit `--platform godot` and `--platform ios` bypass automatic selection. Paths are relative to the selected root. The Xcode adapter uses `engine: "xcode"` and sorted `projects` and `workspaces` arrays. More than 64 containers returns `too_many_projects`. The basic report lists `dependency_files`, `directories` and `docs` without executing or parsing manifests.

### Xcode modules

`--modules` reads each discovered project’s OpenStep `project.pbxproj`. It follows object identifiers inside the file only. The reader limits nesting, targets and configuration counts and skips unsupported projects with a warning. The `modules` object keys target lists by project path. Each target has a name, product type, local `depends_on` names and target-level configurations. Build scripts, signing values, arbitrary settings and external references are excluded. Results are declarations. No build settings are expanded.

### Xcode tests

`--tests` joins test target names from project metadata with a separate inventory of shared schemes under each top-level container’s `xcshareddata/xcschemes`. Scheme references describe declared membership, including skipped tests. Plan references are displayed by basename only. Only root-level test plans supply membership. User schemes, launch arguments, environment variables and referenced paths are ignored. XML with a DTD is rejected. Each metadata file is limited to 512 KiB, each folder to 64 matching files and the report to 128 shared schemes.

### Xcode dependencies

`--dependencies` groups `locked_dependencies` by lockfile. It reads root Podfile.lock entries under PODS and Package.resolved versions 1–3 at the root and under shared workspace SwiftPM metadata, including project.xcworkspace. Each lockfile is limited to 1 MiB and 1,024 entries. A pin without a release version reports null. Empty results cannot establish that the project has no dependencies.

Project metadata supplies `package_products` grouped by project and target and `local_packages` by project (basename only). Product identity is never guessed from a repository URL. Neither Swift nor Ruby manifests are interpreted. No dependency is fetched.

### Xcode architecture map

`--architecture` combines the three readers in one pass. Each key in `architecture` identifies a node with a `type` and outgoing `links`. Each relation lists node keys except `unresolved`, which holds unmatched labels. The map uses metadata, without parsing source imports or assuming an architectural pattern.

- On projects, `contains` lists targets and `references` lists declared local package basenames.
- On targets, `depends_on` lists direct target dependencies within the same project. `uses` lists Swift product references scoped by project. Products and local packages are grouped by name within a project. Lockfiles are summarized separately in `lockfile_counts`.
- Scheme links include `builds`, `tests` and `plan`. A test plan links to its declared targets via `tests`. Explicit project paths must match a discovered container. Without a container, a target name must be unique among the discovered targets. Nested plan references and external paths stay unresolved. No additional paths are opened.

Names are identifiers in this snapshot. They are not stable across renames. External target proxies, implicit build dependencies, excluded tests and workspace membership are not evaluated. A workspace-only root can expose schemes without their targets. For nested projects, select their parent directory explicitly.

## Godot context

`context [directory]` opts into reading one settings file. Schema 1 distinguishes declarations from filesystem observations.

- `engine` is `godot` based on the filename. The reader accepts a small subset of single-line assignments. It does not validate the full Godot format.
- `project_name` and `main_scene` come from `[application]`. The first item in `config/features` supplies `godot_version_hint` when it has the form `major.minor`. The installed version may differ.
- `autoloads` maps identifiers to resource references with the leading singleton flag removed. Scene and autoload references stay as `res://` paths or unresolved `uid://` identifiers. No existence checks or UID cache reads occur.
- Missing or unsupported scalars are `null`. Only printable string values up to 512 characters and autoload identifiers up to 128 characters are supported. Unrecognized autoloads are omitted.
- `directories` and `docs` are relative paths from fixed lists in [the context adapters](../src/forgehand/context/). Missing, inaccessible or symlinked entries are omitted. No directory enumeration or recursive search is needed.

Exit 1 returns the regular JSON envelope with an `error` field. Codes are `project_not_found` (missing file or root), `not_regular_project` (including symlinks), `unreadable_project`, `project_too_large` (over 1 MiB) and `invalid_project_encoding` (expected UTF-8). Partial or empty settings yield a successful report with unknowns.

## Growth path

Extract modules when a second use case needs them. Preserve the existing CLI contract.

1. **Project description.** Read a small versioned JSON file with user-supplied modules, dependencies, commands and documentation pointers. Label observed facts, declarations and unknowns. Keep discovery free of executable hooks. Require explicit permission before reading additional files.
2. **Planning and policy.** Convert a named operation into ordered steps with inputs, outputs, effects and a working directory. Planning never loads project Python. Resolve owner policy outside the repository. Treat project commands as untrusted. See [security boundaries](../SECURITY.md).
3. **Execution.** Use explicit argument vectors, bounded timeouts, cancellation and scoped environments. Give each run a distinct directory. Collect stdout, stderr, exit status, duration, tool versions and relevant crash reports. Emit NDJSON progress events for terminal and HTML views. Keep one final JSON summary for agents. A failed collector must not hide the original error.
4. **Evidence.** A versioned manifest links source revision and dirty inputs, scenario, device, locale, checks and relative artifact paths. Track missing data and manual review separately from success. Redact before storage, enforce retention and confine file access to the run. Never infer freshness from the Git SHA alone.
5. **Adapters.** Introduce Godot, Xcode and Android through narrow interfaces when used. Return original PNGs, video and observed state. Keep decorated outputs separate. Exchange local files with App Screenshot Decorator using its existing `.screenshots.json` format. Require local assets for offline rendering.
6. **Distribution.** Separate building, signing and store mutations. A signed plan describes exact inputs and intended effects. Store references to credentials only. A trusted broker owns sensitive credentials and authentication prompts.

Prefer standard-library Python for the core. Platform SDKs, renderers and other runtimes should be needed only for the operation that uses them. No mandatory model, MCP client, analytics service or hosted runner.
