# Cilvette local operations · 0.1.0-rc.2

Use Docker with Linux containers and Compose v2 or newer. Use PowerShell on Windows with Docker Desktop in Linux mode, Terminal on macOS, or a shell on Linux. Choose the image matching the Docker engine architecture (AMD64 or ARM64). Keep installation files in a private, stable directory. Run commands there. No separate language runtimes are required.

## Install

- Source checkout users run `docker compose up -d --build` from the repository root. The initial build requires internet access.
- Offline recipients with permission should verify SHA256SUMS against a trusted copy (`sha256sum -c SHA256SUMS` on Linux, `shasum -a 256 -c SHA256SUMS` on macOS, or compare `Get-FileHash .\image.tar` with its entry on Windows). Run `docker load -i image.tar` beside the packaged compose.yaml. Compare `docker image inspect cilvette:0.1.0-rc.2 --format '{{.Id}}'` with image-id.txt. Run `docker compose up -d`.
- For future private registry delivery use the packaged Compose file and set CILVETTE_IMAGE in .env to the owner-supplied repository and immutable index digest. Authenticate with Docker before the first pull. No registry image has been published.

Check `docker compose ps` for healthy status and 127.0.0.1:8080. Visit http://localhost:8080 and export a synthetic resume. If startup fails, check port conflicts, free space and `docker compose logs --tail 40 app` locally. Keep logs private. Never expose this single-user installation publicly. Anyone with local access to the port can use it. Protect the host and Docker daemon.

## Storage and cold backup

Both Compose files use container `cilvette-app`, network `cilvette-network` and default volume `cilvette-data`. Changing the project name alone does not isolate a second installation. If the previous volume was `cilvette_cilvette-data`, set `CILVETTE_VOLUME=cilvette_cilvette-data` before starting to keep using that library. To reuse a previous library, record its volume name before stopping the old app, then set `CILVETTE_VOLUME` in the new checkout’s .env file to that exact name. Check `docker compose config` before starting. Run only one writer per volume. Ordinary `docker compose down` keeps the volume. Avoid `down -v` and volume pruning. A resume JSON export omits uploaded font files and the library of reusable presets.

Wait for Saved, close editor tabs, and stop every writer. Keep the old Compose file and image alongside the backup. Record the running image ID with `docker compose images` and retain its digest or local image archive. For example, run `docker image save -o old-image.tar cilvette:0.1.0-rc.2` for this build. Use the actual old tag when upgrading.

Create a private backups folder with `mkdir backups` the first time. Ensure container UID 10001 can write there. On a Linux host with standard UID mapping, use a dedicated empty directory with `chmod 700 backups` and `setfacl -m u:10001:rwx backups` where ACLs are supported. Backup files are private to the container UID. On Linux use administrator access to copy them securely if necessary and retain UID 10001 read access for restore. Use a unique archive name each time.

```sh
docker compose stop app
docker compose run --rm --no-deps -v "${PWD}/backups:/backup" app python -m cilvette.recovery backup /backup/before.zip
docker compose start app
```

Require the completed backup message. Keep both before.zip and before.zip.sha256 together on private encrypted storage. The ZIP is unencrypted and includes all resumes, presets, private fonts and database sidecars. A checksum detects accidental damage. Only restore archives from a trusted source. Test recovery before upgrading. For a Phase 4 installation, stop the old service and use the new Compose file and built image against the same volume for the backup command **before** starting the new app. The backup tool opens SQLite read-only.

## Restore and upgrade

1. Stop the app. Keep the original volume intact. In the same directory put `CILVETTE_VOLUME=cilvette-recovery-001` in .env using a **new** volume name. Check `docker compose config` before proceeding. Environment variables set in your shell override .env.
2. With the matching recovery image loaded, run the commands below. Restore verifies the checksum, requires an empty volume, and checks SQLite integrity, foreign keys and private font hashes. On failure leave the original untouched and retry with a fresh volume after resolving the cause.

```sh
docker compose run --rm --no-deps -v "${PWD}/backups:/backup:ro" app python -m cilvette.recovery restore /backup/before.zip
docker compose up -d --wait
```

3. Verify resume count, editability, presets, fonts, preview and PDF export. For an upgrade, stop this recovered copy, load the new package or build the new checkout, retain the selected recovery volume in .env and start with `docker compose up -d --wait`. First database access marks legacy unversioned tables as SQLite version 1 transactionally. Document schema stays at v1. A newer database version fails health checks. Repeat the checks before making new edits.
4. To roll back, stop the candidate, restore the old Compose file and image, and select the original untouched volume. Check the resolved configuration and start the old app. Edits on the copy do not transfer automatically. Preserve both volumes until satisfied.
