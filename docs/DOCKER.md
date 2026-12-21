# Run the CLI in Docker

## Run a published image

Docker is the only host dependency. Pull the latest stable image or pin an exact version such as `0.1.0`. The same image name supports Linux arm64 and amd64.

```sh
docker pull ghcr.io/behaviorforge/forgehand:latest
docker run --rm ghcr.io/behaviorforge/forgehand:latest --version
docker run --rm --network=none --read-only --cap-drop=ALL \
  --mount "type=bind,src=$PWD,dst=/work,readonly" \
  ghcr.io/behaviorforge/forgehand:latest inspect --json
```

Run the pull command again to refresh a cached tag. For the examples below you can also tag the downloaded image locally with `docker tag ghcr.io/behaviorforge/forgehand:latest forgehand:local`.

## Build locally

From a trusted ForgeHand checkout, build once. The initial build downloads a pinned Python image and verifies a pinned setuptools wheel. Rebuild after an update.

```sh
docker build -t forgehand:local .
docker run --rm forgehand:local --version
```

Change into the directory you want to inspect. Use a foreground container to receive stdout, stderr and the exit code in the calling terminal.

```sh
docker run --rm --network=none --read-only --cap-drop=ALL \
  --security-opt=no-new-privileges \
  --mount "type=bind,src=$PWD,dst=/work,readonly" \
  forgehand:local inspect --json
```

For repeated use in Bash or Zsh, define this function in the current shell.

```sh
forgehand_docker() {
  docker run --rm --network=none --read-only --cap-drop=ALL \
    --security-opt=no-new-privileges \
    --mount "type=bind,src=$PWD,dst=/work,readonly" \
    forgehand:local "$@"
}
forgehand_docker inspect
forgehand_docker inspect subdir --json
forgehand_docker doctor
```

- With no arguments the image prints help. `--rm` removes the container after success or failure. The local image stays available for reuse. Detached mode would hide interactive output.
- Only mount directories you intend to expose. The read-only bind mount allows reads, including of sensitive files. Use relative subpaths within /work. On Linux, if the default non-root UID cannot read a private project, add `--user "$(id -u):$(id -g)"` before the image name as a non-root user. Docker Desktop may need access to external drives.
- `doctor` describes the Linux container. Use the native CLI for host tools such as Xcode. No Docker socket or host credentials are needed inside the container.
- The root Dockerfile packages the CLI. The independent ci/Dockerfile builds a sandbox for reviewing contributions.

Maintainers can run `python3 ci/smoke_docker.py forgehand:local` after building to exercise help, argument passing, a mounted project, error codes, isolation and cleanup.

## External disks and Colima

A Docker VM may share your home directory but have no access to the project disk. If the mount fails with “bind source path does not exist”, use the optional POSIX helper from the directory you want to inspect.

```sh
/path/to/forgehand/scripts/inspect-docker --json
```

It creates a temporary directory in your home, mirrors visible top-level filenames as empty files and directory names as empty directories, skips symlinks, mounts only that directory read-only and removes it on exit. Names are visible to the container. This works only for the current filename-based inspect command. It does not expose file contents or change VM settings. For the smoke test on Colima, use `TMPDIR="$HOME" python3 ci/smoke_docker.py` if the system temp directory is outside the VM share.
