# Milestones

Each row is a proposed GitHub milestone. Split each into independently testable pull requests, with an issue per observable behavior. Later milestones depend on user feedback. No remote milestones or release tags are implied.

| Milestone | Outcome | Acceptance |
|---|---|---|
| 0.1 · Local CLI | Install a wheel, run doctor and inspect, use JSON and help. | Offline installation in a clean venv. Missing tools and empty projects are normal. Review gate tested locally and verified on a host before enabling external contributions. |
| 0.2 · Agent context | Add shell completion, versioned project.json, module map, architecture summary and links to relevant docs. | A fresh agent can identify a supported project's entry points and unknowns without recursive search. Completion executes no project code. |
| 0.3 · Permissions | Define owner-controlled allow, ask and deny rules, path boundaries, dry runs and independent confirmations. | A project cannot relax a denial. Unknown effects fail closed. Changing a reviewed action invalidates approval. Verify OS isolation before introducing privileged operations. |
| 0.4 · Build and test | Start with one local command, then Godot, Xcode and Gradle. Add progress, cancellation, timeouts, logs and failure summaries. | A failing simulator run yields the failing step, relevant sanitized log excerpt, run-local crash report or reason it was unavailable, and a reproduction command. No broad disk access for the agent. |
| 0.5 · Workspace and devices | List and manage simulators, select destinations, route supported build outputs, DerivedData, caches and recordings to an external volume. | Show planned paths, free space and unsupported relocations. Stop if the volume disappears. No implicit symlinks or fallback to filling the system disk. Preview and approve cleanup. |
| 0.6 · UI capture | Godot fixture first, then iOS UI tests and Android instrumentation. Capture raw PNGs and short video by scenario, device and locale. | Verify actual screen and locale with app hooks when available. Mark unverified states. Keep successful cells and retry only failed cells. Distinguish deterministic recording from device performance. |
| 0.7 · Visual review | Offline gallery with a before/after slider, opacity overlay, colored diff, keyboard navigation and a pipeline timeline. | A reviewer can locate regressions, missing frames and logs. Approval of a new baseline is explicit and bound to the reviewed image. |
| 0.8 · Store images | Integrate App Screenshot Decorator as an optional local adapter. Reuse designs, localized captions, frame presets and contact sheets. | Changing a caption rerenders only affected outputs. Raw QA frames remain intact. Missing fonts, remote assets and incomplete locales are reported. |
| 0.9 · Credentials and signing | Reference macOS Keychain items and Android keystores. Separate signing identities from App Store Connect and Google Play API credentials. Guide service account setup with minimal permissions. | An independently authorized operation signs the exact reviewed artifact. Test rejection, expiry and changed inputs. Keys never enter project JSON, agent responses or logs. |
| 0.10 · Store delivery | Read metadata, plan localized edits, categories, screenshots and supported questionnaire fields. Add TestFlight and Play testing tracks one at a time. | Show a diff before any write. Require human answers to declarations. Surface unsupported API fields, partial failures and safe retries. Never promote a test build implicitly. |

## Agent context coverage

Godot reports entry points, autoloads and documentation. Xcode has a basic inventory plus optional views for modules, tests, dependencies and a [declared architecture map](ARCHITECTURE.md#xcode-architecture-map). Neither adapter runs project tools. A versioned user-authored project description and cross-platform module mapping remain open.

## First field trial

Use By Your Map as an opt-in fixture outside this repository. Compare a manual run with an automated one. Capture the market before and after selection in English and Russian at two window sizes. Include one short transition. Deliberately omit a locale, reuse a stale frame and open the wrong screen. Count missed problems, manual steps and the amount of output the agent reads. Recheck on a second project before generalizing.

## Packaging track

Start with local wheels. After a successful review on a clean machine, publish checksummed wheels and source archives only on an explicit release decision. Add a Homebrew tap after a stable download URL exists. Keep packaging separate from running untrusted contributions.

[Integration boundaries](INTEGRATIONS.md) cover the separate screenshot editor and the proposed mobile dashboard.
