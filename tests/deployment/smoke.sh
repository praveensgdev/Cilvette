#!/bin/sh
set -eu
image=${1:-cilvette:0.1.0-rc.2}
name="cilvette-test-$(python3 -c 'import uuid;print(uuid.uuid4().hex)')"
cleanup() {
  docker rm -f "$name" >/dev/null 2>&1 || true
  docker volume rm "$name-source" "$name-archive" "$name-copy" >/dev/null 2>&1 || true
}
trap cleanup EXIT
for suffix in source archive copy; do docker volume create "$name-$suffix"; done
probe() {
  docker run --pull never -d --name "$name" --network none --read-only --tmpfs /tmp:size=128m \
    --cap-drop ALL --security-opt no-new-privileges --memory 768m --pids-limit 64 \
    -v "$name-$1:/data" "$image"
  docker exec -i "$name" python - "$2" < tests/deployment/probe.py
  docker stop "$name"
  docker rm "$name"
}
probe source seed
probe source restart
docker run --rm --network none -v "$name-source:/source:ro" -v "$name-archive:/data" \
  -e CILVETTE_DATA=/source "$image" python -m cilvette.recovery backup /data/test.zip
docker run --rm --network none -v "$name-copy:/data" -v "$name-archive:/backup:ro" \
  "$image" python -m cilvette.recovery restore /backup/test.zip
probe copy restored
