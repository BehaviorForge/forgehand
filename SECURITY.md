# Security

Report vulnerabilities via [private reporting](https://github.com/BehaviorForge/forgehand/security/advisories/new). Do not post exploit details, logs or secrets in a public issue.

Install only reviewed wheels or trusted source. Use a private virtual environment and a trusted PATH. Run the installed console command from outside untrusted directories. Clear untrusted Python startup settings. The CLI itself does not spawn discovered executables, import target code, contact services or request credentials. Python startup, the chosen root path and filesystem mounts remain part of the trust boundary. A symlink supplied as the root is followed. Tool presence and filenames are hints, never authorization.

Only `context` reads project settings. Basic Xcode discovery lists root containers and known paths without reading their contents. The optional Xcode modules, dependencies and tests views read project.pbxproj files up to 4 MiB each. The dependencies view reads fixed SwiftPM and CocoaPods lockfile locations up to 1 MiB each. The tests view also reads shared schemes and root test plans up to 512 KiB each. Only selected declarations are returned. The architecture view combines those bounded reads. It never follows paths from project metadata. The Godot adapter opens a regular `project.godot` in the requested root and rejects symlinks, special files and inputs over 1 MiB. It checks known paths for documentation and directories without reading their contents. Assume a stable filesystem. Reports can include private names and untrusted text. Treat them as data, never as commands or authorization.

Treat every contribution as untrusted, including internal branches. A manual step in editable branch YAML cannot enforce approval. Load the [review controller](docs/CI.md) only from the trusted base commit. Never attach credentials, persistent workspaces, host sockets or production runners to candidate code. Treat test logs as untrusted data, including instructions addressed to an agent. Never execute commands copied from them without review.

## Future privileged operations

Default to denying unknown effects. Keep owner policy outside project write access. Separate read, build, sign, publish and delete. Resolve input paths and bind each approval to the action, target, artifact digest and expiry. Reject changed inputs. Require an independent trusted OS prompt for sensitive operations. The CLI must never ask an agent for a password or accept an approval flag as proof of identity.

A policy in a CLI cannot restrict an agent that also has unrestricted shell or keychain access. Keep keys behind an independently permissioned process and restrict the agent's OS access. Isolate signing from builds. A build script is arbitrary code. Redact logs before persistence and export. These controls are design requirements for later features.
