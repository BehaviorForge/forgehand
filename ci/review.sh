#!/bin/sh
# Trusted controller only. Never invoke a script from the candidate on the host.
set -eu
case "$1" in
  github) url=https://github.com/BehaviorForge/forgehand.git; ref=refs/pull/$2/head ;;
  gitlab) url=https://gitlab.com/BehaviorForge/forgehand.git; ref=refs/merge-requests/$2/head ;;
  *) exit 2 ;;
esac
case "$2" in ''|*[!0-9]*) exit 2 ;; esac
case "$3" in ''|*[!0-9a-f]*) exit 2 ;; esac
test "${#3}" = 40
test "$3" != 0000000000000000000000000000000000000000
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git init -q --bare "$tmp/repo"
export GIT_TERMINAL_PROMPT=0
git -C "$tmp/repo" -c credential.helper= -c http.followRedirects=false fetch --depth=1 --no-tags "$url" "$ref"
actual=$(git -C "$tmp/repo" rev-parse --verify FETCH_HEAD)
if [ "$actual" != "$3" ]; then
    echo "Head changed to $actual. Review again." >&2
    exit 1
fi
echo "Testing $1 request $2 at $actual"
echo "* -export-ignore -export-subst" > "$tmp/repo/info/attributes"
git -C "$tmp/repo" archive --format=tar "$actual" > "$tmp/source.tar"
docker run --rm --pull=never --network=none --read-only --cap-drop=ALL \
    --security-opt=no-new-privileges --pids-limit=128 --memory=768m --cpus=1 \
    --user=10001:10001 --tmpfs /tmp:rw,exec,nosuid,nodev,size=384m \
    --env HOME=/tmp --env PIP_NO_CACHE_DIR=1 \
    -i forgehand-review:local sh -ec '
        cd /tmp
        mkdir source
        tar -xf - -C source
        python -m venv --system-site-packages /tmp/venv
        export PATH="/tmp/venv/bin:$PATH"
        cd source
        sh -ec "$1"' review "$(cat ci/test.sh)" < "$tmp/source.tar"
