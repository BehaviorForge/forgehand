# Architecture

## 0.1 boundary

The console entry point and `python -m forgehand` share `forgehand.cli.main`. argparse selects a local probe. A probe returns plain data. The command renders text or schema-versioned JSON and sets the process exit code. The installed distribution supplies the version. There is no daemon, settings file, plugin loader, network client or persistent state.

`doctor` uses executable lookup. `inspect` visits one directory level and compares entries with a fixed set of markers. Both deliberately give bounded output without paths or arbitrary filenames. An empty marker set means unknown. A Gradle file alone cannot prove Android support. No claim about application architecture follows from a filename.

## Growth path

Extract modules when a second use case needs them. Preserve the existing CLI contract.

1. **Project description.** Read a small versioned JSON file with user-supplied modules, dependencies, commands and documentation pointers. Label observed facts, declarations and unknowns. Keep discovery free of executable hooks. Require explicit permission before reading additional files.
2. **Planning and policy.** Convert a named operation into ordered steps with inputs, outputs, effects and a working directory. Planning never loads project Python. Resolve owner policy outside the repository. Treat project commands as untrusted. See [security boundaries](../SECURITY.md).
3. **Execution.** Use explicit argument vectors, bounded timeouts, cancellation and scoped environments. Give each run a distinct directory. Collect stdout, stderr, exit status, duration, tool versions and relevant crash reports. Emit NDJSON progress events for terminal and HTML views. Keep one final JSON summary for agents. A failed collector must not hide the original error.
4. **Evidence.** A versioned manifest links source revision and dirty inputs, scenario, device, locale, checks and relative artifact paths. Track missing data and manual review separately from success. Redact before storage, enforce retention and confine file access to the run. Never infer freshness from the Git SHA alone.
5. **Adapters.** Introduce Godot, Xcode and Android through narrow interfaces when used. Return original PNGs, video and observed state. Keep decorated outputs separate. Exchange local files with App Screenshot Decorator using its existing `.screenshots.json` format. Require local assets for offline rendering.
6. **Distribution.** Separate building, signing and store mutations. A signed plan describes exact inputs and intended effects. Store references to credentials only. A trusted broker owns sensitive credentials and authentication prompts.

Prefer standard-library Python for the core. Platform SDKs, renderers and other runtimes should be needed only for the operation that uses them. No mandatory model, MCP client, analytics service or hosted runner.
