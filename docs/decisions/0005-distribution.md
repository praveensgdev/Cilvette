# 0005 · Private image delivery and recovery

A local image archive and a build-free Compose file allow installation without registry access. Use a platform-specific archive per engine. The registry option accepts an immutable multi-platform digest once the owner approves publication. Release checks run manually, with read-only repository permissions and no publishing step. Only the image, Compose file, operations guide, notices and verification files enter the offline package.

Use one named volume with an explicit override for restore rehearsals. Take a cold backup so SQLite, fonts and future uploaded files describe one point in time. Keep the rollback volume separate. Reject newer SQLite user_version values. The current baseline initializes existing tables transactionally without rewriting documents. Future migrations must validate the old shape, commit an ordered schema change with its version, and exercise failure recovery on copies.

The single app container uses embedded SQLite. The storage module owns schema initialization and SQL for the API. The recovery CLI shares the database filename and supported version with that module and opens the database read-only for checks.

Checksum files detect damage but provide no authenticity or encryption. Sharing an image, distributing source and granting usage rights require separate owner decisions. No GHCR credentials are necessary for local use.
