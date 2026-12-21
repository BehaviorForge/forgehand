# Repository artwork

## Sharing a link

The [editable SVG](social-preview.svg) uses the hammer from [the project icon](../forgehand.svg), Avenir Next and Menlo. The [PNG](social-preview.png) is the upload for **Settings → General → Social preview**. Committing an image alone does not change the preview. Export at 1280 × 640, keep it under 1 MB and check the title at thumbnail size. Verify the public repository page's Open Graph image after replacing the upload.

## Terminal demo

The [animated demo](cli.gif) replays output from the installed ForgeHand 0.1.0 CLI on macOS with simulated typing and presentation colors. The [still](cli-static.png) is its opening frame. The root README includes the transcript.

To refresh the output, use a temporary directory with empty markers. Use only a trusted CLI and avoid exposing private project names or paths.

```sh
(
  set -eu
  demo=$(mktemp -d)
  trap 'rm -rf "$demo"' EXIT
  cd "$demo"
  mkdir Example.xcodeproj
  touch build.gradle.kts project.godot
  forgehand doctor
  forgehand inspect
  forgehand inspect --json | jq .markers
)
```

The list of available tools varies by host. Keep the text transcript, static image and animation in sync when replacing the demo.
