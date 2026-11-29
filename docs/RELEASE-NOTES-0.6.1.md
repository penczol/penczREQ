# penczREQ 0.6.1

This patch hardens language switching, poster rendering and diagnostic output.

- Public and Control return language-switch requests to one of three application pages: home, sign-in or password change. Language cookies store only `en` or `pl`.
- The request list and TMDB search render translated missing-poster labels as escaped text and preserve their line breaks.
- When TMDB reports a poster error, penczREQ still records the request. The response contains a localized warning without the exception text.
- If the admin CLI rejects a password, it prints a fixed policy hint.

## Updating from 0.6.0

After this version is published to `stable`, select **Apps → penczREQ → Update** on an enrolled TrueNAS installation. The patch uses the same database schema, datasets, secrets and configuration as 0.6.0. Control still verifies a backup of both databases before the new build writes.

Installations moving directly from legacy 0.5.2 must first stop all old writers and complete the documented handover. The startup coordinator applies the required schema steps in order. See the [update and recovery guide](UPDATE.md) in the project documentation.
