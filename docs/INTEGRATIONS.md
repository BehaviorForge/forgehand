# Integration boundaries

## App Screenshot Decorator

Keep the visual editor, project schema, fonts, presets and rendering tests in its existing repository. Ship a small optional adapter in ForgeHand under milestone 0.8. Users can run the editor independently and install the renderer only when needed. No embedded Node runtime, submodule or duplicate Python layout engine.

A future adapter stages a versioned .screenshots.json template, fresh PNGs and approved local assets in one run directory. It rejects remote or escaping references, validates the project, previews the output plan, invokes a configured local screenshot-studio executable and verifies the resulting files and contact sheet. No automatic package download. Record renderer version, template digest, locale and source frame per output. A missing locale must never silently use another language. Keep raw images untouched. Use synthetic fixtures for compatibility tests in both repositories.

## Mobile dashboard proposal

A self-built companion application belongs in a separate repository if the experiment proceeds. It would have its own mobile SDKs, UI, identities, permissions, signing and release cycle. Start with one read-only view for one app, then evaluate multiple projects and providers. The first research task is to verify which Firebase and analytics data are actually available through supported APIs, with what scopes, cost and freshness.

ForgeHand could later provide an optional provider adapter for project discovery and exporting a small versioned, sanitized report. The mobile app could read that report without invoking ForgeHand or sharing its credentials. Keep account authorization separate from application signing. Never ship service account keys in a mobile binary or repository. Funnel configuration and service provisioning require a separate reviewed write path. This is a proposal without a committed milestone.
