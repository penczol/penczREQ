# penczREQ 0.6.0

Integration candidate following public release 0.5.2. Production publication requires a separate maintainer decision.

## Public and Control

- TMDB title searches retain upstream relevance order and expose further pages of results.
- A committed change of build produces one update notification, including when two builds share a version. Container restarts and redeployments of the same build preserve the committed identity.
- The PWA coordinates the refresh prompt across tabs and recognizes the refreshed build. Browser and service-worker caches follow the release identity.
- The same image can serve a separately installable UAT PWA with its own manifest identity, marked icons, cookies, sessions and push subscriptions. The test deployment uses separate VAPID keys and restricts Web Push to the paired account and device.
- Request status changes and completions use the real Web Push delivery path with the UAT recipient restriction. The test notification button remains available.

## TrueNAS updates, data and recovery

- Production tracks the approved `stable` channel. The permanent test installation tracks `uat`, published only on explicit request. Both use the native TrueNAS Apps update operation.
- Control coordinates versioned schema migrations for both SQLite databases. It distinguishes fresh, legacy and enrolled installations from ordinary restarts, and gates Public, CLI and background writers. Compatible updates can skip application releases.
- Before new-build mutations on existing databases, Control verifies and retains a paired backup. Its persistent journal supports recovery after interruptions, including interruptions during restore. Recovery stops at the committed boundary to protect subsequent user writes. Pre-update pairs have separate retention.
- **First upgrade from historical 0.5.2:** stop all old writers, verify the paired backup and recursive snapshot, and create the handover marker while stopped. Follow the [update and recovery procedure](UPDATE.md) before starting the new build.
- The installer checks private copies from read-only ZFS snapshots, including committed WAL data. Operator diagnostics keep live databases and their WAL/SHM ownership untouched. The [SQLite guide](DIAGNOSTYKA-SQLITE.md) documents the procedure. [Installation guidance](../deploy/truenas/INSTALL.md) covers dataset ACLs and writable access for the application identity.

## Dependencies and release verification

- Updated the locked Python environment, including aiohttp 3.14.5, multidict 6.9.1, certifi 2026.11.20 and urllib3 2.8.0. Debian security updates are applied during the image build.
- Updated pinned setup-python, setup-node, artifact transfer and SBOM actions. CI checks deterministic installer artifacts, runtime behavior, dependency audit and the container vulnerability policy.
- UAT publication transfers the verified image by checksum and verifies its registry digest. The [image risk register](../security/trivy-image-baseline.json) applies to CI and UAT. Reassess the exceptions before production publication and by 1 December 2026. New, fixable or escalated findings block promotion.
