# penczREQ

penczREQ is a self-hosted movie and TV request management companion for
Jellyfin and Plex, with separate public and admin interfaces.

It gives household members a focused place to discover titles through TMDB,
request movies or TV seasons, follow fulfilment, and receive updates. Media
acquisition remains a manual operator decision: penczREQ does not download
content, inspect a media library, or connect to Jellyfin, Plex, Sonarr, or
Radarr APIs.

## Quick Start for TrueNAS SCALE

1. Open a shell on the NAS. Download the [latest published installer](https://github.com/penczol/penczREQ/releases/latest) and verify its checksum before extracting it.

   ```sh
   umask 077
   work=$(mktemp -d) && cd "$work" &&
   repo=https://github.com/penczol/penczREQ &&
   release=$(curl -fsSLo /dev/null -w '%{url_effective}' "$repo/releases/latest") &&
   tag=${release##*/} &&
   base="$repo/releases/download/$tag" &&
   pkg="penczreq-installer-${tag#v}.tar.gz" &&
   curl -fLO "$base/$pkg" && curl -fLO "$base/$pkg.sha256" &&
   sha256sum --check "$pkg.sha256" && tar -xzf "$pkg" &&
   cd "${pkg%.tar.gz}" && cp answers.example.json answers.local.json
   ```

2. Edit `answers.local.json` in that directory. Set the dataset, NAS address, unused ports, base URLs, private Control network and Web Push contact for your installation. Keep credentials out of this file. The [example answers](docs/examples/truenas-fresh.json) use documentation addresses. Preview the generated configuration.

   ```sh
   ./install.sh --dry-run --answers ./answers.local.json --output-dir ./preview
   ```

3. Review the preview, then install from the same directory. The installer pulls the published image, prepares datasets and permissions, and writes separate private environment files.

   ```sh
   sudo ./install.sh --execute --answers ./answers.local.json
   ```

4. Open the private **Control** portal in TrueNAS Apps. Read `bootstrap-credentials.txt` privately from the application dataset, sign in to Control and Public with their respective initial accounts, and change both passwords. In Control, save your TMDB API Read Access Token under **Configuration → TMDB**. Follow the [installer guide](deploy/truenas/INSTALL.md) to remove bootstrap credentials.
5. For later compatible updates, select **Apps → penczREQ → Update** when TrueNAS offers an update. Both services follow `ghcr.io/penczol/penczreq:stable`. For the first move from a local 0.5.2 image, use the [legacy handover procedure](docs/UPDATE.md#automatic-migrations-and-recovery).

<details>
<summary>What to check in the generated Compose YAML</summary>

The installer applies the same runtime settings to Public and Control. This excerpt shows part of the shared block.

```yaml
x-runtime: &runtime
  image: ghcr.io/penczol/penczreq:stable
  restart: unless-stopped
  user: "568:568"
  read_only: true
  init: true
  cap_drop:
    - ALL
  security_opt:
    - no-new-privileges:true
```

The [complete generated YAML](docs/examples/truenas-compose.yaml) also shows the healthchecks, startup order, private env files, host bindings and dataset mounts. Use the installer to provision those prerequisites.

</details>

## Screenshots

### Desktop UI

<table>
  <tr>
    <td width="50%" align="center"><strong>Public home</strong><br><img src="docs/screenshots/public-home.png" alt="Public home" width="712"></td>
    <td width="50%" align="center"><strong>TMDB search</strong><br><img src="docs/screenshots/public-search.png" alt="TMDB search" width="712"></td>
  </tr>
  <tr>
    <td width="50%" align="center"><strong>Administrator workflow</strong><br><img src="docs/screenshots/public-admin-requests.png" alt="Administrator workflow" width="712"></td>
    <td width="50%" align="center"><strong>Control security overview</strong><br><img src="docs/screenshots/control-overview.png" alt="Control security overview" width="712"></td>
  </tr>
  <tr>
    <td width="50%" align="center"><strong>Completed requests</strong><br><img src="docs/screenshots/public-request-details.png" alt="Completed requests" width="712"></td>
    <td width="50%" align="center"><strong>Account and notification preferences</strong><br><img src="docs/screenshots/public-account.png" alt="Account and notification preferences" width="712"></td>
  </tr>
</table>

### Mobile UI

<table>
  <tr>
    <td width="50%" align="center"><strong>Request list</strong><br><img src="docs/screenshots/mobile-public.png" alt="Request list" width="375"></td>
    <td width="50%" align="center"><strong>Notification inbox</strong><br><img src="docs/screenshots/mobile-notifications.png" alt="Notification inbox" width="375"></td>
  </tr>
</table>

## Features

- Movie and TV-season requests backed by TMDB search, metadata, release dates,
  cast information, and posters.
- Request, upcoming, and completed workflows with status controls, sorting,
  filtering, grouped seasons, and server-side pagination.
- Shared participation through likes, including safe withdrawal when other
  users remain interested.
- Separate Public and Control services with independent accounts, sessions,
  cookies, and databases.
- Role-based Public administration plus private account, lockout, recovery,
  configuration, audit-log, and backup management in Control.
- English and Polish interfaces, localized titles, and translated
  notifications.
- Responsive desktop and mobile layouts.
- Installable network-only PWA with optional Web Push notifications.
- Transactionally consistent paired SQLite backups and integrity checks.
- Independent LAN or reverse-proxy modes for Public and Control.

## Designed for self-hosted media servers

penczREQ complements a Jellyfin or Plex setup without taking control of the
media server. Users submit and follow requests; an administrator decides how
and when each title is fulfilled. There is no media-server, downloader, or
automation API integration in version 0.6.2.

The production migration from 0.5.2 RC to 0.6.0 and acceptance checks passed on TrueNAS SCALE 25.10.7. The previous 0.5.2 installer was validated on TrueNAS SCALE 25.10.6.

## Requirements

For the documented production deployment:

- TrueNAS SCALE 25.10.x, with 25.10.7 validated for 0.6.0;
- access to the published GHCR image (or a verified offline image archive);
- a parent ZFS dataset for application, Control, and backup data;
- two available TCP ports, one each for Public and Control;
- a [TMDB API Read Access Token](https://www.themoviedb.org/settings/api);
- private LAN or VPN access to Control;
- HTTPS for reverse-proxy mode, PWA installation, and Web Push outside the
  browser's localhost exception.

For local source development, use Python 3.12. Node.js is required by the full
JavaScript validation checks.

## Local containers for development

From a repository checkout:

```powershell
docker pull ghcr.io/penczol/penczreq:stable
Copy-Item .env.container.example .env.container
.\tools\generate-container-secrets.ps1
```

Copy the three generated values into the private `.env.container` file. Also
set:

- `PENCZREQ_IMAGE=ghcr.io/penczol/penczreq:stable`;
- Public and Control base URLs, bind addresses, ports, and allowed hosts;
- a private `CONTROL_ALLOWED_NETWORKS` allowlist;
- strong temporary `PUBLIC_ADMIN_BOOTSTRAP_PASSWORD` and
  `CONTROL_BOOTSTRAP_PASSWORD` values.

Then start both services:

```powershell
docker compose --env-file .env.container up --detach --no-build
```

With the example port bindings, Public is available at
`http://127.0.0.1:8000` and Control at `http://127.0.0.1:8001`. Sign in to
Control first, change both temporary passwords, and save the TMDB token through
**Configuration → TMDB**.

For a source-level Windows development setup, see the
[English guide](docs/INSTRUKCJA-EN.md) or
[Polish guide](docs/INSTRUKCJA-PL.md).

## Architecture: Public and Control

| Service | Default container port | Responsibility | Exposure |
| --- | ---: | --- | --- |
| Public | `8000` | Requests, search, participation, notifications, and ordinary administration | LAN or an HTTPS reverse proxy |
| Control | `8001` | Accounts, recovery, security settings, encrypted TMDB configuration, backups, integrity, and audit logs | Private LAN/VPN only |

Public mounts only application data. Control additionally mounts its own data
and the backup location so it can create a coherent backup pair. Control is a
private management plane even when HTTPS is provided by a reverse proxy.

## Security model

The container and application configuration implement these boundaries:

- separate Public and Control authentication, session secrets, cookies, and
  databases;
- Control host and private-network allowlists, plus reauthentication for
  sensitive operations;
- non-root runtime UID/GID `568:568`, a read-only root filesystem, dropped
  Linux capabilities, `no-new-privileges`, and bounded temporary storage;
- no Docker socket, TrueNAS API credentials, media datasets, router
  configuration, or reverse-proxy configuration inside either service;
- encrypted storage of the TMDB token and redaction of secrets in settings
  history and audit logs;
- narrow trusted-proxy handling that rejects wildcards and `/0`.

Security depends on deployment choices too. Keep Control private, use unique
high-entropy secrets, restrict host ports, protect persistent datasets, and use
HTTPS whenever traffic leaves a trusted local connection.

## Reverse proxy and HTTPS

Public and Control independently support `lan` and `reverse-proxy` access
modes. Reverse-proxy mode requires an HTTPS base URL and secure cookies. A proxy
must replace forwarded headers from clients rather than append untrusted input.

The TrueNAS deployment resolves the current directly connected private
container gateway at service startup and adds only that gateway's `/32` to the
effective trusted-proxy set. Explicit manual entries remain separate and
additive. Ambiguous or non-private route data fails closed. Control still
requires a private final client address and must never be exposed as a public
Internet management panel.

A neutral reverse-proxy example is available in
[deploy/truenas/Caddyfile.example](deploy/truenas/Caddyfile.example).

## PWA and notifications

Public can be installed as a PWA and can send optional Web Push notifications.
HTTPS is required except on localhost. Authenticated pages, API responses,
posters, and account data are intentionally network-only and are not cached for
offline use.

A new build raises one update notification. Refreshing acknowledges the new build across tabs. A restart of the same build retains its identity. An optional UAT PWA has its own HTTPS origin, app identity, cookies and VAPID keys. Test pushes can be restricted to one paired device and account. See the [UAT configuration](docs/UPDATE.md#mobile-pwa-on-the-permanent-uat).

If a browser does not offer installation or notifications, verify the HTTPS
certificate and site URL first. VPN-based filters, ad blockers, DNS filters,
and other content filters can interfere with browser installability checks;
allowlist the penczREQ site and reload it before testing again.

## Backups and upgrades

Control creates and verifies a transactionally consistent pair of the Public
and Control SQLite databases. Restore both databases from the same backup set
after changes involving accounts, configuration, or security state.

Production follows `:stable`. An optional isolated UAT follows `:uat`. Both use TrueNAS Apps → Update. Control protects the database pair before a new build writes and runs compatible migrations. See the [update, legacy handover and recovery procedure](docs/UPDATE.md).

## Documentation

- [English user and administrator guide](docs/INSTRUKCJA-EN.md)
- [Polska instrukcja użytkownika i administratora](docs/INSTRUKCJA-PL.md)
- [TrueNAS installation guide](deploy/truenas/INSTALL.md)
- [Update and rollback model](docs/UPDATE.md)
- [0.6.2 release notes](docs/RELEASE-NOTES-0.6.2.md)
- [0.6.1 release notes](docs/RELEASE-NOTES-0.6.1.md)
- [0.6.0 release notes](docs/RELEASE-NOTES-0.6.0.md)
- [0.5.2 release notes](docs/RELEASE-NOTES-0.5.2.md)

## Contributing

Keep changes focused, do not commit local environment files or runtime data,
and run the publication and security checks relevant to the change. The full
local regression entry point is:

```powershell
.\security-test.ps1
```

## License

penczREQ is licensed under the GNU Affero General Public License v3.0
(AGPL-3.0-only). See [LICENSE](LICENSE).

## Trademarks and third-party services

penczREQ is an independent project and is not affiliated with, sponsored by, or
endorsed by Jellyfin, Plex, TMDB, or IMDb. Their names and marks belong to their
respective owners.

This product uses the TMDB API but is not endorsed or certified by TMDB.
