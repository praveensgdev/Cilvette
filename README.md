# VitaCraft

Local-first resume builder. Phase 1 provides a Docker-based WeasyPrint CLI for reviewing Classic Professional. The editor awaits approval.

With Docker Compose available, run from the project root.

```sh
mkdir -p output
docker compose build
docker compose run --rm render
docker compose run --rm render python -m unittest discover -s tests -v
docker compose run --rm render python -m vitacraft.extract
docker compose run --rm render python -m vitacraft.verify
```

The mounted output directory must be writable by container UID 10001. The sample command writes nine synthetic PDFs there. To render a custom document, place a copy of [the short example](backend/tests/fixtures/short.json) in output/input.json, edit it and run the following command.

```sh
docker compose run --rm render python -m vitacraft.render /output/input.json /output/resume.pdf
```

Use [testing and rendering verification](docs/testing.md) to compare results. See [requirements](docs/requirements.md), [architecture](docs/architecture.md), [roadmap](docs/roadmap.md), [design system](docs/design-system.md), [template contract](docs/template-spec.md) and [design boards](docs/design/README.md).

All rights reserved for original VitaCraft materials. Reuse and redistribution require permission where applicable. Third-party components retain their licenses.
