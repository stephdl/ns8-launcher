#!/bin/bash

#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

# Run the unit tests in containers: only podman is needed.
#   tests/unit/run.sh          every side
#   tests/unit/run.sh server   the launcher web server only
#   tests/unit/run.sh 3.11     the module scripts on this Python version (3.11 or 3.13)
#   tests/unit/run.sh ui       the admin UI only

set -e

root=$(cd "$(dirname "$0")/../.." && pwd)
sides=("$@")
if [ ${#sides[@]} -eq 0 ]; then
    # 3.11 on Rocky Linux 9, 3.13 on Debian 13: the versions of the NS8 core
    sides=(server 3.11 3.13 ui)
fi

run_in_python() {
    # Read-only and no bytecode: a __pycache__ would enter a local image build
    podman run --rm --security-opt label=disable --volume "${root}:/src:ro" --workdir /src \
        --env PYTHONDONTWRITEBYTECODE=1 "$1" \
        sh -c "pip install -q --root-user-action=ignore --disable-pip-version-check $2 &&
            exec python -m pytest -q -p no:cacheprovider $3"
}

for side in "${sides[@]}"; do
    case "${side}" in
    server)
        # The image of the Containerfile, so a Renovate update is tested as it is
        image=$(sed -n 's/^FROM //p' "${root}/launcher-app/Containerfile")
        echo "== server on ${image}"
        run_in_python "${image}" "-r launcher-app/requirements.txt -r tests/unit/pythonreq.txt" tests/unit/server
        ;;
    3.11 | 3.13)
        echo "== module scripts on Python ${side}"
        run_in_python "docker.io/library/python:${side}-slim" "-r tests/unit/pythonreq.txt" tests/unit/module
        ;;
    ui)
        # The image that builds the UI, so a Renovate update is tested as it is
        image=$(sed -n 's|.*\(docker\.io/library/node:[^ ]*\).*|\1|p' "${root}/build-images.sh")
        if [ -z "${image}" ]; then
            echo "No Node.js image found in build-images.sh" 1>&2
            exit 1
        fi
        echo "== admin UI on ${image}"
        podman run --rm --security-opt label=disable --volume "${root}:/src:ro" --workdir /src \
            "${image}" node --test tests/unit/ui/
        ;;
    *)
        echo "Unknown side: ${side}" 1>&2
        exit 1
        ;;
    esac
done
