#!/bin/sh
set -eu
# Run in a disposable environment. Build tools must already be installed.
python -m pip wheel --no-build-isolation --no-index --no-deps -w /tmp/wheels .
python -m pip install --no-index --no-deps /tmp/wheels/forgehand-*.whl
forgehand --version
forgehand doctor --json
forgehand inspect --json
python -I -m unittest discover -s tests -v
