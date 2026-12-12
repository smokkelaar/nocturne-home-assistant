# Nocturne for Home Assistant

> **Questions about this repository?** Join [Server of Smokkelaar](https://discord.gg/XTkCwmTa97) and use `#home-assistant`. Dutch and English are welcome.

**[Testoverzicht](TESTOVERZICHT.md):** wat er op Personal en Test A/B/C staat en wat nog getest moet worden.

[Current main synchronization, source versions and publication metadata](docs/VERSIES.md).

**Nieuwe 1.x-distributie:** alle zes varianten krijgen vooraf gebouwde GHCR-images
voor AMD64 en ARM64. HAOS downloadt de geteste image in plaats van Nocturne lokaal
te compileren. Bestaande slugs, poorten en data blijven behouden. De appstore krijgt
pas nieuwe imageverwijzingen na native tests en anonieme downloadcontrole.
[Overstap, publicatie en versienummering](docs/PREBUILT.md).
[Build one, several or all six channels](docs/BUILDS.md).

This is **smokkelaar's personal development and testing repository**. Its builds are primarily used by smokkelaar to test changes, investigate problems and try ideas before suitable changes are carried over to [nocturne-home-assistant-upstream](https://github.com/smokkelaar/nocturne-home-assistant-upstream).

For the **Stable and Main distribution with prebuilt images**, use [nocturne-home-assistant-upstream](https://github.com/smokkelaar/nocturne-home-assistant-upstream). Test channels and Personal extensions in this repository may contain unfinished or unmerged changes; passing automated checks does not mean those changes have been accepted upstream.

[![Validate](https://github.com/smokkelaar/nocturne-home-assistant/actions/workflows/validate.yml/badge.svg)](https://github.com/smokkelaar/nocturne-home-assistant/actions/workflows/validate.yml)
[![Official release check](https://github.com/smokkelaar/nocturne-home-assistant/actions/workflows/upstream.yml/badge.svg)](https://github.com/smokkelaar/nocturne-home-assistant/actions/workflows/upstream.yml)
[![Latest daily](https://github.com/smokkelaar/nocturne-home-assistant/actions/workflows/latest.yml/badge.svg)](https://github.com/smokkelaar/nocturne-home-assistant/actions/workflows/latest.yml)

Six **experimental, unofficial Home Assistant apps** that each run [Nocturne](https://github.com/nightscout/nocturne), PostgreSQL and an HTTPS gateway in one container. Official runs the newest official release (v0.3.2) and Latest follows the newest published Nightscout `main` again; the release rollout keeps Personal and Test A/B/C on official v0.3.2 until their own source returns. Their private data, tenant configuration, ports, cookie namespaces and HA maintenance tools stay separate. Earlier Personal and Test source remains on [the archive branch](https://github.com/smokkelaar/nocturne-home-assistant/tree/archive/channel-source-pre-v032) for later selective restoration.

This repository is **Nocturne only**. It contains the HA wrapper, its small upstream compatibility patches, tests and contributor documentation; it is not a fork of the entire Nocturne application. Upstream Nocturne remains the source of the API and web interface. [Compare the two channels](docs/CHANNELS.md).

**Not a medical device or a clinically validated deployment.** Start with an empty test instance. Do not depend on it for treatment decisions, alarms or automated dosing. Automated tests use synthetic data; real health-source accuracy, device connections and internet exposure require separate evaluation.

## Install

**Start here: [Visuele Nederlandse installatiehandleiding â€” van repository tot werkend dashboard](docs/INSTALLATIE.md).** Eight numbered steps, diagrams, DNS/certificate setup, passkey registration and a restart checklist. [English installation reference](nocturne_local/DOCS.md).

[![Add repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsmokkelaar%2Fnocturne-home-assistant)

1. Add this repository to the **Home Assistant app store** (formerly add-on store).
2. Choose **Nocturne Official Release** or **Nocturne Latest Release**. Both can be installed; they have separate data. HA downloads prebuilt AMD64 or ARM64 images after native validation.
3. Configure a stable HTTPS hostname and trusted certificate. Official defaults to host port 8448; Latest to 8449.
4. Open its HA web interface for service status, the Nocturne link and the extra gateway access code. Complete Nocturne's own passkey setup in the separate tab. From wrapper 0.1.4 an existing configured instance can [safely opt out of only that extra popup](docs/GATEWAY.md); Nocturne's passkey login stays enabled.

**Personal development channel:** choose **Nocturne Personal Release** as a separate third
installation, default port **8450**. The release rollout moves its published image to official Nocturne v0.3.2 after validation; its prior Personal source and features are retained on the archive branch for later review. Its own database/account and HA maintenance interface remain in place.
Your own Google OAuth client and consent are required; real Google account access remains a user test.
[Personal installation, feature setup and daily updates](docs/PERSONAL.md).

Read the [Official installation reference](nocturne_local/DOCS.md) or [Latest reference](nocturne_latest/DOCS.md) first. Requirements: **Home Assistant OS / Supervisor, AMD64 or ARM64**, enough free storage/memory for the prebuilt app and PostgreSQL, and working local DNS/trusted HTTPS for passkeys. AMD64 and ARM64 are supported; Home Assistant Container/Core without Supervisor is not supported.

**Command-line diagnostics:** all six app channels package a read-only `nocturne-ha` CLI. See [examples and safety boundaries](docs/CLI.md).

**Already using the local `0.1.0-test2` prototype? Do not uninstall it.** A repository installation has a different HA identity and data directory. [Migration is a separate, not-yet-automated operation](docs/MIGRATION.md).

This is an app-store repository, **not a HACS integration**. HA ingress currently provides a protected status/launcher page, not an embedded Nocturne dashboard.

## How updates reach you

From wrapper **0.1.13**, all six variants share an optional HA maintenance terminal,
diagnostics and guided account recovery. Off by default; each app requires its own
maintenance password. New builds check their recovery source contract automatically,
so unrelated source updates remain compatible. Unknown recovery contracts disable
only new owner-recovery codes. [Dutch step-by-step recovery guide](docs/PERSONAL-MAINTENANCE.md).

All six apps use **one shared functional HA-wrapper version** (currently 0.1.13).
Official pairs it with Nocturne 0.2.7; Latest pairs it with a pinned main snapshot.
HA's technical package version adds a delivery counter, e.g. `0.1.5-1`.
Daily upstream updates change that counter, not wrapper functionality.
[Version numbers explained](docs/VERSIES.md).

**Official:** manually started release check â†’ paired image/source pins â†’ full tests â†’ reviewed pull request â†’ manual publication.

**Latest:** daily upstream-`main` check â†’ successful upstream paired-image job â†’ immutable digests â†’ container and previous-Latest upgrade tests â†’ protected pull request checks â†’ automatic merge. A user's HA installation updates automatically only when automatic updates are enabled for **Latest itself**.

After an update is merged, HA's store refresh can offer the new app version. Users may enable HA's app auto-update option; keep it off during experimental use until backup/restore and upgrade behavior have been verified. This repository does not remotely update anyone's HA installation.

Neither Dockerfile contains a floating image reference: even Latest is converted to exact digests and an exact source commit before testing. Official never auto-merges. Latest may auto-merge only changes to its isolated package after protected checks pass. See [update policy and channel boundaries](docs/UPDATES.md).

## Collaborate

- [Contributing and local test commands](CONTRIBUTING.md)
- [Architecture and security boundaries](docs/ARCHITECTURE.md)
- [Official versus Latest: identity, ports, data and updates](docs/CHANNELS.md)
- [Known limitations and test evidence](docs/TESTING.md)
- [Certificate preflight, automatic reload and error codes (Dutch)](docs/CERTIFICATEN.md)
- [Extra gateway popup safely enable/disable (Dutch)](docs/GATEWAY.md)
- [Official/Latest session isolation and one-time re-login after 0.1.5](docs/COOKIES.md)
- [Cold restore and upgrade rehearsal: scope and remaining HA checks (Dutch)](docs/HERSTELPROEF.md)
- [Concrete solutions and priorities for the remaining gaps (Dutch)](docs/OPLOSPLAN.md)
- [Google Health implementation, limits and earlier bridge proposal (Dutch)](docs/GOOGLE_HEALTH.md)
- [Personal fork, separate third installation and update boundaries (Dutch)](docs/PERSONAL.md)
- [Handoff for the next developer or AI](docs/AI_HANDOFF.md)
- [Security reporting](SECURITY.md)
- [Upstream provenance and licensing](UPSTREAM.md)
- [Nederlandse snelstart](docs/NL.md)

Issues and pull requests are welcome. Share sanitized error excerpts only: no passwords, tokens, recovery codes, certificates/private keys, databases or health records.

## License and attribution

The original wrapper code is licensed under **AGPL-3.0-only**; see [LICENSE](LICENSE). Nocturne and third-party dependencies retain their own copyrights and licenses. This project is not affiliated with or endorsed by Nocturne, Nightscout or Home Assistant. See [UPSTREAM.md](UPSTREAM.md) before redistributing container binaries.
